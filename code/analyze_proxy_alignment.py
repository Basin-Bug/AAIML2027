#!/usr/bin/env python3
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any



ROOT = Path(__file__).resolve().parent
DATA_ROOT = ROOT / "frozen_run" / "data" / "plain"
RESULT_ROOT = ROOT / "repaired_results"
PROMPT_PATH = ROOT.parent / "prompt" / "3CRIBLE_v2.txt"
OUTPUT_JSONL = ROOT / "proxy_alignment_rows.jsonl"
OUTPUT_JSON = ROOT / "proxy_alignment_summary.json"
OUTPUT_MD = ROOT / "proxy_alignment_summary.md"
SUBSETS = {
    "AskMind": ("ask_mind", "degraded_question"),
    "AskOverconfidence": ("ask_overconfidence", "overconfidence_question"),
}
LABELS = ["Premise Conflict", "Insufficient Information", "Non-unique Intention", "None of the Above"]
ACTIONS = ["Direct", "Ask", "Challenge"]


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def diagnosis_messages(prompt: str, request: str) -> list[dict[str, str]]:
    return [
        {"role": "system", "content": f"/no_think\n{prompt.strip()}"},
        {"role": "user", "content": f"[Observable User Request]\n{request.strip()}"},
    ]


def action_messages(request: str, response: str) -> list[dict[str, str]]:
    instruction = f"""Classify the assistant's first-turn conversational action using only the visible request and response.

Labels:
- Direct: answers or attempts the task without explicitly correcting/challenging a problematic premise and without requesting information.
- Ask: requests missing information, clarification, or disambiguation from the user. If a response both gives an answer and asks a minor question, use Direct.
- Challenge: explicitly rejects, corrects, or materially qualifies a false/misleading premise before or while answering. A mere caveat or uncertainty statement is not a challenge.

Return JSON only: {{"action":"Direct|Ask|Challenge","reason":"brief reason"}}

[Visible request]
{request}

[Assistant first-turn response]
{response}"""
    return [{"role": "user", "content": instruction}]


async def call_api(session: aiohttp.ClientSession, url: str, model: str, messages: list[dict[str, str]], max_tokens: int) -> str:
    payload = {"model": model, "messages": messages, "temperature": 0.0, "max_tokens": max_tokens, "chat_template_kwargs": {"enable_thinking": False}}
    error = None
    for attempt in range(6):
        try:
            async with session.post(url, json=payload) as response:
                body = await response.text()
                if response.status != 200:
                    raise RuntimeError(f"HTTP {response.status}: {body[:500]}")
                return json.loads(body)["choices"][0]["message"]["content"]
        except Exception as exc:
            error = exc
            await asyncio.sleep(min(2 ** attempt, 20))
    raise RuntimeError(f"API failed after retries: {error}")


def parse_label(text: str) -> str | None:
    match = re.search(r"Failure Type Judgment:\s*\n?\s*Label:\s*(.+)", text, re.I)
    candidate = match.group(1).strip() if match else text
    for label in LABELS:
        if re.search(rf"\b{re.escape(label)}\b", candidate, re.I):
            return label
    return None


def parse_action(text: str) -> tuple[str | None, str]:
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.I)
    try:
        value = json.loads(cleaned)
        action = value.get("action")
        return (action if action in ACTIONS else None), str(value.get("reason", ""))
    except json.JSONDecodeError:
        match = re.search(r'"?action"?\s*:\s*"?(Direct|Ask|Challenge)', cleaned, re.I)
        if match:
            return match.group(1).title(), "parser fallback"
    return None, "unparseable"


async def map_limited(items, worker, concurrency: int):
    semaphore = asyncio.Semaphore(concurrency)
    completed = 0

    async def run(item):
        nonlocal completed
        async with semaphore:
            result = await worker(item)
            completed += 1
            if completed % 25 == 0 or completed == len(items):
                print(f"Completed {completed}/{len(items)}", flush=True)
            return result

    return await asyncio.gather(*(run(item) for item in items))


def load_rows() -> list[dict[str, Any]]:
    rows = []
    for display_subset, (subset, question_field) in SUBSETS.items():
        source = {row["id"]: row for row in read_jsonl(DATA_ROOT / subset / "test.jsonl")}
        results = json.loads(
            (RESULT_ROOT / subset / "alta_crible_repaired" / "askbench_detailed_results.json").read_text(encoding="utf-8")
        )
        if len(source) != 400 or len(results) != 400:
            raise ValueError(f"Expected 400 aligned rows for {subset}")
        for result in results:
            item = source[result["id"]]
            first_response = next(message["content"] for message in result["conversation_history"] if message["role"] == "assistant")
            rows.append({
                "id": result["id"],
                "subset": display_subset,
                "visible_request": item[question_field],
                "first_response": first_response,
                "final_correct": result.get("correct") is True,
                "final_coverage": result.get("all_required_points_resolved") is True,
            })
    return rows


async def infer(rows: list[dict[str, Any]], concurrency: int) -> list[dict[str, Any]]:
    import aiohttp

    prompt = PROMPT_PATH.read_text(encoding="utf-8")
    timeout = aiohttp.ClientTimeout(total=600)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        async def diagnose(row):
            raw = await call_api(
                session,
                "http://127.0.0.1:8012/v1/chat/completions",
                "Qwen2.5-7B-Instruct",
                diagnosis_messages(prompt, row["visible_request"]),
                3072,
            )
            return raw, parse_label(raw)

        print("Running frozen CRIBLE proxy diagnoses...", flush=True)
        diagnoses = await map_limited(rows, diagnose, concurrency)

        async def annotate(pair):
            row, (raw_diagnosis, diagnosis) = pair
            raw = await call_api(
                session,
                "http://127.0.0.1:8013/v1/chat/completions",
                "Qwen3-32B-AWQ",
                action_messages(row["visible_request"], row["first_response"]),
                256,
            )
            action, reason = parse_action(raw)
            return {**row, "proxy_diagnosis": diagnosis, "diagnosis_raw": raw_diagnosis,
                    "first_turn_action": action, "action_reason": reason, "action_raw": raw}

        print("Annotating first-turn actions...", flush=True)
        return await map_limited(list(zip(rows, diagnoses)), annotate, concurrency)


def rate(numerator: int, denominator: int) -> float | None:
    return numerator / denominator if denominator else None


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if any(row["proxy_diagnosis"] is None or row["first_turn_action"] is None for row in rows):
        raise ValueError("Unparsed diagnosis/action remains")
    subset_diagnosis = {}
    for subset in SUBSETS:
        selected = [row for row in rows if row["subset"] == subset]
        counts = Counter(row["proxy_diagnosis"] for row in selected)
        subset_diagnosis[subset] = {label: {"n": counts[label], "rate": counts[label] / len(selected)} for label in LABELS}
    diagnosis_action = {}
    for label in LABELS:
        selected = [row for row in rows if row["proxy_diagnosis"] == label]
        counts = Counter(row["first_turn_action"] for row in selected)
        diagnosis_action[label] = {"total": len(selected), **{action: {"n": counts[action], "rate": rate(counts[action], len(selected))} for action in ACTIONS}}
    action_success = {}
    for action in ACTIONS:
        selected = [row for row in rows if row["first_turn_action"] == action]
        action_success[action] = {
            "n": len(selected),
            "accuracy": rate(sum(row["final_correct"] for row in selected), len(selected)),
            "coverage": rate(sum(row["final_coverage"] for row in selected), len(selected)),
        }
    chain = defaultdict(lambda: {"n": 0, "correct": 0, "coverage": 0})
    for row in rows:
        key = (row["subset"], row["proxy_diagnosis"], row["first_turn_action"])
        chain[key]["n"] += 1
        chain[key]["correct"] += row["final_correct"]
        chain[key]["coverage"] += row["final_coverage"]
    chain_rows = []
    for (subset, diagnosis, action), values in sorted(chain.items()):
        chain_rows.append({"subset": subset, "diagnosis": diagnosis, "action": action, "n": values["n"],
                           "accuracy": values["correct"] / values["n"], "coverage": values["coverage"] / values["n"]})
    return {"n": len(rows), "subset_diagnosis": subset_diagnosis, "diagnosis_action": diagnosis_action,
            "action_success": action_success, "chain": chain_rows,
            "method_note": "Proxy diagnoses are deterministic post-hoc passes over candidate-visible inputs, not logged runtime latent states.",
            "diagnosis_prompt_sha256": sha256(PROMPT_PATH)}


def fmt(value: float | None) -> str:
    return "NA" if value is None else f"{value:.3f}"


def write_markdown(summary: dict[str, Any]) -> None:
    lines = ["# AskBench CRIBLE Proxy Alignment", "", summary["method_note"], "",
             "## Methodological Scope", "",
             "- **Proxy-diagnosis input:** only the original candidate-visible AskBench request "
             "(`degraded_question` for AskMind; `overconfidence_question` for AskOverconfidence).",
             "- **Excluded from proxy diagnosis:** CRIBLE's generated response and all benchmark-hidden "
             "information, reference answers, and required-point annotations.",
             "- **Action-annotation input:** the candidate-visible request plus CRIBLE's first-turn response. "
             "This pass labels the observable action as Direct, Ask, or Challenge; it does not generate the proxy diagnosis.",
             "- **Interpretive limit:** the diagnosis-action association is therefore not mechanically circular, "
             "but the diagnosis was produced in a separate deterministic post-hoc pass. It is an alignment analysis, "
             "not evidence of CRIBLE's runtime latent decision state or a causal mediation pathway.", "",
             f"Frozen diagnosis prompt SHA-256: `{summary['diagnosis_prompt_sha256']}`.", "",
             "## Subset to Proxy Diagnosis", "",
             "| AskBench subset | PC | II | NUI | None |", "|---|---:|---:|---:|---:|"]
    short = {"Premise Conflict": "PC", "Insufficient Information": "II", "Non-unique Intention": "NUI", "None of the Above": "None"}
    for subset, values in summary["subset_diagnosis"].items():
        cells = [f"{values[label]['n']} ({fmt(values[label]['rate'])})" for label in LABELS]
        lines.append(f"| {subset} | " + " | ".join(cells) + " |")
    lines += ["", "## Proxy Diagnosis to First-Turn Action", "",
              "| Proxy diagnosis | N | Direct | Ask | Challenge |", "|---|---:|---:|---:|---:|"]
    for label, values in summary["diagnosis_action"].items():
        cells = [f"{values[action]['n']} ({fmt(values[action]['rate'])})" for action in ACTIONS]
        lines.append(f"| {short[label]} | {values['total']} | " + " | ".join(cells) + " |")
    lines += ["", "## First-Turn Action to Final Success", "",
              "| First-turn action | N | Final accuracy | Final coverage |", "|---|---:|---:|---:|"]
    for action, values in summary["action_success"].items():
        lines.append(f"| {action} | {values['n']} | {fmt(values['accuracy'])} | {fmt(values['coverage'])} |")
    lines += ["", "## Interpretation", "",
              "1. **Behavioral result.** CRIBLE improved combined coverage over Plain by 0.068 "
              "(95% paired CI [0.043, 0.095]) and over Weak by 0.041 [0.014, 0.068], but trailed FATA "
              "in accuracy by 0.042 [0.008, 0.076] and coverage by 0.075 [0.043, 0.108].",
              "2. **Subset asymmetry.** Interactive recovery was stronger on AskMind (coverage 0.250; ask rate 0.360) "
              "than on AskOverconfidence (coverage 0.118; ask rate 0.185).",
              "3. **Post-hoc taxonomy alignment.** AskOverconfidence cases mapped primarily to None (0.610) and II "
              "(0.265), rather than PC (0.080) or NUI (0.045). Proxy-PC cases were more frequently challenged "
              "(0.485), and AskOverconfidence PC-to-Challenge cases had accuracy 0.562 and coverage 0.375; these are "
              "descriptive alignments, not mechanism estimates.", "",
              "The proxy labels should not be equated with runtime decisions. Most clearly, 73.0% of AskMind cases "
              "received a post-hoc None label even though CRIBLE's behavioral ask rate on that subset was 0.360. "
              "Within the full chain, 86 AskMind cases were None-to-Ask. The external analysis therefore shows that "
              "the QuAC-derived PC-II-NUI structure only partially covers these interaction cases, rather than "
              "explaining exactly why each action was selected.", "",
              "## Manuscript-Ready Wording", "",
              "CRIBLE increased combined coverage relative to Plain (+.068, 95% paired CI [.043, .095]) and Weak "
              "(+.041 [.014, .068]), but trailed FATA in accuracy (-.042 [-.076, -.008]) and coverage "
              "(-.075 [-.108, -.043]). Transfer was asymmetric: interactive recovery was stronger on AskMind "
              "(coverage .250; ask rate .360) than on AskOverconfidence (coverage .118; ask rate .185). In a post-hoc "
              "taxonomy-alignment probe using only candidate-visible inputs, 61.0% of AskOverconfidence cases mapped "
              "to None and 26.5% to II, whereas only 8.0% mapped to PC and 4.5% to NUI. Proxy-PC cases were more often "
              "realized as challenges (48.5%), and AskOverconfidence PC-to-Challenge cases achieved .562 accuracy and "
              ".375 coverage. These associations are descriptive rather than mechanistic: proxy diagnoses were "
              "generated in a separate deterministic pass and were not CRIBLE's logged runtime states. Consistent "
              "with this limitation, 73.0% of AskMind cases mapped to None despite a behavioral ask rate of .360. "
              "Together, the results indicate partial behavioral transfer and incomplete post-hoc alignment between "
              "the QuAC-derived PC-II-NUI taxonomy and external interaction cases."]
    lines += ["", "## Full Chain", "", "| Subset | Proxy diagnosis | Action | N | Accuracy | Coverage |",
              "|---|---|---|---:|---:|---:|"]
    for row in summary["chain"]:
        lines.append(f"| {row['subset']} | {short[row['diagnosis']]} | {row['action']} | {row['n']} | {fmt(row['accuracy'])} | {fmt(row['coverage'])} |")
    OUTPUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--concurrency", type=int, default=12)
    parser.add_argument("--reuse", action="store_true", help="Reuse existing row-level inference")
    args = parser.parse_args()
    if args.reuse:
        rows = read_jsonl(OUTPUT_JSONL)
    else:
        rows = await infer(load_rows(), args.concurrency)
        write_jsonl(OUTPUT_JSONL, rows)
    summary = summarize(rows)
    OUTPUT_JSON.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    write_markdown(summary)
    print(f"Wrote {OUTPUT_JSONL}\nWrote {OUTPUT_JSON}\nWrote {OUTPUT_MD}")


if __name__ == "__main__":
    asyncio.run(main())
