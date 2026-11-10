"""Verify release integrity and paired 298-item payloads without inference."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_text())


def main():
    manifest = read(ROOT / 'MANIFEST.json')
    recorded = {row['path']: row for row in manifest['files']}
    assert len(recorded) == len(manifest['files'])
    actual = {p.relative_to(ROOT).as_posix() for p in ROOT.rglob('*') if p.is_file()
              and p.name not in {'.git', 'MANIFEST.json', 'FILE_INDEX.csv'}
              and '__pycache__' not in p.parts}
    assert actual == set(recorded), ('Manifest coverage mismatch', actual ^ set(recorded))
    credential_patterns = [rb'sk-[A-Za-z0-9_-]{24,}', rb'AIza[A-Za-z0-9_-]{30,}']
    for path, entry in recorded.items():
        raw = (ROOT/path).read_bytes()
        assert len(raw) == entry['size_bytes'], path
        assert hashlib.sha256(raw).hexdigest() == entry['sha256'], path
        if Path(path).suffix in {'.txt', '.md', '.json', '.jsonl', '.py', '.ini', '.csv'}:
            assert not any(re.search(pattern, raw) for pattern in credential_patterns), f'Possible credential: {path}'
    dataset = read(ROOT/'main/data/quac_298_items_80_clusters.json')
    by_id = {r['release_item_id']:r for r in dataset}
    assert len(dataset) == len(by_id) == 298
    assert Counter(r['release_dataset'] for r in dataset) == {'data4':238,'none60':60}
    assert len({str(r['original_index']) for r in dataset}) == 80
    ratings = 0
    missing_responses = 0
    retained_scores_with_missing_response = 0
    for generator in ['qwen','gpt']:
        for condition in ['baseline','cot','bdi','crible']:
            generation = read(ROOT/f'main/generations/generator_{generator}__condition_{condition}.json')
            generated = {r['release_item_id']:r for r in generation}
            assert len(generation) == len(generated) == 298 and set(generated) == set(by_id)
            for item_id,row in generated.items():
                assert all(row[field] == by_id[item_id][field] for field in ['context','myuserspeech','question'])
                available = bool(str(row.get('assistant_response') or '').strip())
                assert row['release_response_available'] == available
                if not available:
                    assert generator=='qwen' and condition in ['baseline','bdi'] and row['release_dataset']=='data4'
                    missing_responses += 1
            for protocol in ['informed','blind']:
                for judge in ['qwen','gpt','gemma']:
                    path=ROOT/f'main/judgments/{protocol}/generator_{generator}__condition_{condition}__judge_{judge}.json'
                    judged=read(path)
                    assert len(judged)==298 and {r['release_item_id'] for r in judged} == set(by_id)
                    for row in judged:
                        assert row['blind_eval_valid' if protocol=='blind' else 'final_response_eval_valid'] is True
                        assert row['release_response_available'] == generated[row['release_item_id']]['release_response_available']
                        retained_scores_with_missing_response += not row['release_response_available']
                        if protocol=='informed':
                            assert row['assistant_response']==generated[row['release_item_id']]['assistant_response']
                        else:
                            assert row['blind_evaluation']['appropriateness'] in [0,1,2]
                            assert row['blind_evaluation']['no_premature_acceptance'] in [0,1]
                    ratings += len(judged)
    assert ratings == 14304
    assert missing_responses == 10 and retained_scores_with_missing_response == 60
    assert len(read(ROOT/'main/generations/generator_gemini__condition_crible.json'))==238
    paired = read(ROOT/'appendix/annotation/paired_labels_60.json')
    assert len(paired)==60 and sum(r['annotator1']==r['annotator2'] for r in paired)==32
    assert Counter(r['annotator2'] for r in paired)=={'PC':18,'II':20,'NUI':22}
    assert not (ROOT/'alta').exists()
    assert len(list((ROOT/'main/judgments/informed').glob('*.json')))==24
    assert len(list((ROOT/'main/judgments/blind').glob('*.json')))==24
    print(f'PASS: {len(recorded)} payload hashes; 298 items / 80 passages; '
          '8 paired generation files + Gemini238; 48 judgment files / 14304 serialized ratings '
          '(all saved scores retained, including 60 with historically missing parsed responses); '
          'latest 60 paired human labels; no detected API tokens.')


if __name__=='__main__':
    main()
