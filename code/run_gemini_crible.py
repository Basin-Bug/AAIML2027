import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from getpass import getpass
from pathlib import Path


# ==================================================
# Config
# ==================================================

MODEL_ID = "gemini-3-flash-preview"
BASE_URL = "https://generativelanguage.googleapis.com/v1beta"
ARTIFACT_ROOT = Path(__file__).resolve().parents[1]

PROMPT_PATH = ARTIFACT_ROOT / "prompts/main/condition_crible_full.txt"
INPUT_PATH = ARTIFACT_ROOT / "alta/data/quac_238_items_47_clusters.json"
OUTPUT_PATH = ARTIFACT_ROOT / "alta/generations/generator_gemini__condition_crible.json"

MAX_OUTPUT_TOKENS = 3072
THINKING_LEVEL = "minimal"
TIMEOUT = 180
RETRIES = 3
SLEEP_SECONDS = 2.0

MAX_ITEMS = None
SAVE_EVERY = 1
FORCE_RERUN = False


# ==================================================
# Basic IO
# ==================================================

def load_text(path: Path) -> str:
    with path.open("r", encoding="utf-8") as f:
        return f.read()


def load_json(path: Path):
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_json(data, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_existing_outputs(path: Path):
    if path.exists():
        return load_json(path)
    return []


def load_api_key() -> str:
    env_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if env_key:
        return env_key

    if sys.stdin.isatty():
        key = getpass("Gemini API key: ").strip()
    else:
        raise RuntimeError(
            "No interactive input available. Set GEMINI_API_KEY before running this script."
        )

    if not key:
        raise ValueError("Gemini API key input was empty")

    return key


# ==================================================
# Prompt construction
# ==================================================

def build_messages(base_prompt: str, context: str, myuserspeech: str):
    system_prompt = base_prompt.strip()
    user_prompt = (
        "[Story Context]\n"
        f"{context.strip()}\n\n"
        "[User Utterance]\n"
        f"{myuserspeech.strip()}\n"
    )
    return system_prompt, user_prompt


# ==================================================
# Data flattening
# ==================================================

def flatten_items(data):
    items = []
    for story_index, story in enumerate(data):
        sample_id = story.get("sample_id", story_index)
        original_index = story.get("original_index", None)
        context = story.get("context", "")
        qas = story.get("qas", [])

        for qa_index, qa in enumerate(qas):
            myuserspeech = qa.get("myuserspeech", "")
            category = qa.get("category", "")

            if not context or not myuserspeech:
                continue

            items.append(
                {
                    "sample_id": sample_id,
                    "original_index": original_index,
                    "story_index": story_index,
                    "qa_index": qa_index,
                    "context": context,
                    "myuserspeech": myuserspeech,
                    "category": category,
                    "question": qa.get("question"),
                    "answer": qa.get("answer"),
                    "comment": qa.get("comment"),
                }
            )
    return items


def make_item_key(item):
    return (
        str(item.get("sample_id")),
        str(item.get("qa_index")),
        item.get("myuserspeech", "").strip(),
        item.get("category", "").strip(),
    )


def make_output_key(output_item):
    return (
        str(output_item.get("sample_id")),
        str(output_item.get("qa_index")),
        output_item.get("myuserspeech", "").strip(),
        output_item.get("gold_category", "").strip(),
    )


# ==================================================
# Structured output parsing
# ==================================================

VALID_LABELS = {
    "Insufficient Information",
    "Premise Conflict",
    "Non-Unique Intention",
    "None of the Above",
}


def normalize_label(label: str):
    if label is None:
        return None

    label = label.strip()
    label = label.rstrip(".。")

    variants = {
        "Non-identical Intention": "Non-Unique Intention",
        "Non-identical intention": "Non-Unique Intention",
        "Non-Identical intention": "Non-Unique Intention",
        "Non-identical intention.": "Non-Unique Intention",
        "Non-Identical Intention.": "Non-Unique Intention",
        "Non-Identical Intention": "Non-Unique Intention",
        "Non-unique Intention": "Non-Unique Intention",
        "Non-Unique Intention": "Non-Unique Intention",
        "Non-unique intention": "Non-Unique Intention",
        "Non-Unique intention": "Non-Unique Intention",
        "None": "None of the Above",
        "None above": "None of the Above",
        "None of above": "None of the Above",
        "None Of The Above": "None of the Above",
        "None of the above": "None of the Above",
        "Insufficient information": "Insufficient Information",
        "premise conflict": "Premise Conflict",
        "Premise conflict": "Premise Conflict",
    }

    return variants.get(label, label)


def parse_grice_output(text: str):
    empty_result = {
        "organization_of_situation_and_utterance": None,
        "premise_estimation": None,
        "communicative_goal_estimation": None,
        "cooperative_interpretation_estimation": None,
        "failure_type_label": None,
        "failure_type_reason": None,
        "assistant_response": None,
        "raw_output": text,
        "parse_error": None,
    }

    if text is None:
        result = empty_result.copy()
        result["raw_output"] = None
        result["parse_error"] = "empty_output"
        return result

    raw = text.strip()
    if not raw:
        result = empty_result.copy()
        result["raw_output"] = raw
        result["parse_error"] = "empty_output"
        return result

    markers = [
        "Organization of the Situation and Utterance:",
        "Premise Estimation:",
        "Communicative Goal Estimation:",
        "Cooperative Interpretation Estimation:",
        "Failure Type Judgment:",
        "Label:",
        "Reason:",
        "Final Response:",
    ]
    missing = [m for m in markers if m not in raw]
    if missing:
        result = empty_result.copy()
        result["raw_output"] = raw
        result["parse_error"] = f"missing_markers: {missing}"
        return result

    def between(start_marker: str, end_marker: str | None):
        start = raw.index(start_marker) + len(start_marker)
        end = len(raw) if end_marker is None else raw.index(end_marker, start)
        return raw[start:end].strip()

    result = empty_result.copy()
    result["organization_of_situation_and_utterance"] = between(
        "Organization of the Situation and Utterance:", "Premise Estimation:"
    )
    result["premise_estimation"] = between(
        "Premise Estimation:", "Communicative Goal Estimation:"
    )
    result["communicative_goal_estimation"] = between(
        "Communicative Goal Estimation:", "Cooperative Interpretation Estimation:"
    )
    result["cooperative_interpretation_estimation"] = between(
        "Cooperative Interpretation Estimation:", "Failure Type Judgment:"
    )

    label_text = between("Label:", "Reason:")
    label = normalize_label(label_text)
    if label not in VALID_LABELS:
        result["raw_output"] = raw
        result["parse_error"] = f"invalid_label: {label_text}"
        return result

    result["failure_type_label"] = label
    result["failure_type_reason"] = between("Reason:", "Final Response:")
    result["assistant_response"] = between("Final Response:", None)
    result["raw_output"] = raw
    return result


# ==================================================
# Gemini API
# ==================================================

def extract_gemini_text(data: dict) -> str:
    chunks = []
    for candidate in data.get("candidates", []) or []:
        content = candidate.get("content") if isinstance(candidate, dict) else None
        if not isinstance(content, dict):
            continue
        for part in content.get("parts", []) or []:
            if isinstance(part, dict) and isinstance(part.get("text"), str):
                chunks.append(part["text"])

    text = "\n".join(chunks).strip()
    if not text:
        finish_reasons = [
            c.get("finishReason")
            for c in data.get("candidates", []) or []
            if isinstance(c, dict)
        ]
        raise ValueError(
            "Could not extract Gemini text; "
            f"finish_reasons={finish_reasons}; prompt_feedback={data.get('promptFeedback')!r}"
        )
    return text


def call_gemini_generate_content(*, api_key: str, system_prompt: str, user_prompt: str):
    quoted_model = urllib.parse.quote(MODEL_ID, safe="")
    url = (
        BASE_URL.rstrip("/")
        + f"/models/{quoted_model}:generateContent"
        + "?"
        + urllib.parse.urlencode({"key": api_key})
    )
    payload = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {
            "maxOutputTokens": MAX_OUTPUT_TOKENS,
            "temperature": 0,
        },
    }
    payload["generationConfig"]["thinkingConfig"] = {
        "thinkingLevel": THINKING_LEVEL,
    }

    body = json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"}

    last_error = None
    for attempt in range(RETRIES + 1):
        request = urllib.request.Request(url, data=body, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
                response_body = response.read().decode("utf-8")
            data = json.loads(response_body)
            return extract_gemini_text(data), data
        except urllib.error.HTTPError as exc:
            error_body = exc.read().decode("utf-8", errors="replace")
            last_error = RuntimeError(f"HTTP {exc.code}: {error_body}")
            if exc.code not in {408, 409, 429, 500, 502, 503, 504}:
                raise last_error
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, ValueError) as exc:
            last_error = exc

        if attempt < RETRIES:
            wait = SLEEP_SECONDS * (2 ** attempt)
            print(f"API call failed on attempt {attempt + 1}/{RETRIES + 1}: {last_error!r}")
            print(f"Sleeping {wait:.1f}s before retry...")
            time.sleep(wait)

    raise RuntimeError(f"Gemini API call failed after {RETRIES + 1} attempts: {last_error!r}")


# ==================================================
# Main
# ==================================================

def main():
    print("Loading prompt...")
    base_prompt = load_text(PROMPT_PATH)

    print("Loading data...")
    data = load_json(INPUT_PATH)
    items = flatten_items(data)
    if MAX_ITEMS is not None:
        items = items[:MAX_ITEMS]
    print(f"Total target items: {len(items)}")

    print("Loading existing outputs...")
    loaded_outputs = [] if FORCE_RERUN else load_existing_outputs(OUTPUT_PATH)
    existing_outputs = [
        row for row in loaded_outputs
        if row.get("failure_type_label") in VALID_LABELS and not row.get("parse_error")
    ]
    discarded = len(loaded_outputs) - len(existing_outputs)
    done_keys = {make_output_key(x) for x in existing_outputs}
    remaining_items = [x for x in items if make_item_key(x) not in done_keys]

    print(f"Already done (valid parsed outputs): {len(done_keys)}")
    print(f"Discarded failed/malformed placeholders: {discarded}")
    print(f"Remaining: {len(remaining_items)}")

    print("Preparing Gemini client...")
    api_key = load_api_key()
    outputs = list(existing_outputs)

    for idx, item in enumerate(remaining_items, start=1):
        sample_id = item["sample_id"]
        qa_index = item["qa_index"]
        gold_category = item["category"]

        print(
            f"[{idx}/{len(remaining_items)}] Processing "
            f"sample_id={sample_id}, qa_index={qa_index}, gold_category={gold_category}"
        )

        system_prompt, user_prompt = build_messages(
            base_prompt, item["context"], item["myuserspeech"]
        )

        output_item = {
            "sample_id": item["sample_id"],
            "original_index": item["original_index"],
            "story_index": item["story_index"],
            "qa_index": item["qa_index"],
            "context": item["context"],
            "myuserspeech": item["myuserspeech"],
            "gold_category": item["category"],
            "question": item.get("question"),
            "answer": item.get("answer"),
            "comment": item.get("comment"),
            "condition": "grice_crible_then_response",
            "baseline_type": "3grice_premise_goal_guided_response",
            "model_id": MODEL_ID,
            "temperature": 0,
            "max_output_tokens": MAX_OUTPUT_TOKENS,
            "thinking_level": THINKING_LEVEL,
        }

        try:
            raw_output, response_data = call_gemini_generate_content(
                api_key=api_key,
                system_prompt=system_prompt,
                user_prompt=user_prompt,
            )
            parsed = parse_grice_output(raw_output)
            output_item.update(parsed)
            output_item["bad_format"] = parsed.get("failure_type_label") is None
            output_item["response_data"] = response_data
            if output_item["bad_format"] or output_item.get("parse_error"):
                print(
                    f"Malformed output at sample_id={sample_id}, qa_index={qa_index}: "
                    f"{output_item.get('parse_error')!r}; not marking item complete"
                )
                continue
        except Exception as exc:
            print(f"Error at sample_id={sample_id}, qa_index={qa_index}: {exc!r}")
            message = str(exc).lower()
            if "http 401" in message or "unauthenticated" in message:
                save_json(outputs, OUTPUT_PATH)
                raise RuntimeError(
                    "Gemini authentication failed; use a Gemini API key from Google AI Studio, not an OAuth access token."
                ) from exc
            if "prepayment credits are depleted" in message or "resource_exhausted" in message:
                save_json(outputs, OUTPUT_PATH)
                raise RuntimeError(
                    "Gemini quota/credit exhaustion detected; saved valid outputs and stopped."
                ) from exc
            continue

        outputs.append(output_item)

        if idx % SAVE_EVERY == 0:
            save_json(outputs, OUTPUT_PATH)
            print(f"Saved to {OUTPUT_PATH}")

    print("Done.")
    save_json(outputs, OUTPUT_PATH)
    print(f"Final output saved to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
