"""Summarize two independent label sets; VALID is mapped explicitly to None."""
import csv
from collections import Counter
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from sklearn.metrics import cohen_kappa_score, confusion_matrix
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

ROOT = Path(__file__).resolve().parent
LABELS = ['PC', 'II', 'NUI', 'None', 'Unknown']
SECOND = '''PC PC II II II NUI II II PC NUI
II PC NUI NUI PC NUI II II II II
PC II NUI PC PC NUI NUI NUI NUI NUI
NUI NUI NUI NUI II II PC NUI II II
II II PC NUI II PC NUI PC NUI PC
NUI PC NUI PC PC NUI PC II PC II'''.split()
assert len(SECOND) == 60
with (ROOT / '05_annotation_results.csv').open(encoding='utf-8-sig', newline='') as handle:
    first = list(csv.DictReader(handle))
assert [r['item_id'] for r in first] == [f'A{i:03d}' for i in range(1, 61)]
reference_path = ROOT / 'researcher_only/reference_key_DO_NOT_SHARE.txt'
reference_text = reference_path.read_text()
reference = {r['annotation_id']: r for r in csv.DictReader(io.StringIO(
    reference_text[reference_text.index('annotation_id\t'):]), delimiter='\t')}
assert len(reference) == 60
rows = []
for item, raw in zip(first, SECOND):
    item_id = item['item_id']
    label = 'None' if raw == 'VALID' else raw
    rows.append({'item_id': item_id, 'annotator1': item['annotator_label'], 'annotator2': label,
        'annotator2_original': raw, 'agreement': item['annotator_label'] == label,
        'reference_stratum': reference[item_id]['stratum'],
        'original_index': reference[item_id]['original_index'], 'user_utterance': item['user_utterance'],
        'context': item['context']})
assert all(r['annotator1'] in LABELS and r['annotator2'] in LABELS for r in rows)

def metrics(items):
    a = [r['annotator1'] for r in items]; b = [r['annotator2'] for r in items]
    return float(np.mean(np.array(a)==np.array(b))), float(cohen_kappa_score(a, b, labels=LABELS))

agreement, kappa = metrics(rows)
clusters = sorted({r['original_index'] for r in rows})
assert len(clusters) == 46
groups = {c: [r for r in rows if r['original_index']==c] for c in clusters}
rng = np.random.default_rng(20260821)
reps = np.asarray([metrics([r for c in rng.choice(clusters, size=len(clusters), replace=True)
                           for r in groups[c]]) for _ in range(5000)])
intervals = np.nanquantile(reps, [.025, .975], axis=0)
counts = {f'annotator{i}': dict(Counter(r[f'annotator{i}'] for r in rows)) for i in [1, 2]}
matrix = confusion_matrix([r['annotator1'] for r in rows], [r['annotator2'] for r in rows], labels=LABELS)
disagreements = [r for r in rows if not r['agreement']]
stats = {'items': 60, 'passage_clusters': 46, 'mapping': {}, 'version': 'annotator2_corrected_by_user',
    'agreement_count': sum(r['agreement'] for r in rows), 'disagreement_count': len(disagreements),
    'agreement_rate': agreement, 'agreement_rate_ci95': intervals[:,0].tolist(),
    'cohen_kappa': kappa, 'cohen_kappa_ci95': intervals[:,1].tolist(), 'label_counts': counts,
    'confusion_labels': LABELS, 'confusion_rows_annotator1_columns_annotator2': matrix.tolist(),
    'reference_comparison_descriptive_only': {f'annotator{i}': {
        'matching_reference': sum(r[f'annotator{i}']==r['reference_stratum'] for r in rows),
        'kappa_vs_reference': float(cohen_kappa_score([r[f'annotator{i}'] for r in rows],
                                                    [r['reference_stratum'] for r in rows], labels=LABELS))}
        for i in [1, 2]},
    'bootstrap': {'replicates':5000, 'seed':20260821, 'unit':'original_index passage',
                  'finite_kappa_replicates':int(np.isfinite(reps[:,1]).sum())}}
out = ROOT / 'researcher_only/two_annotators_corrected_20261106'
out.mkdir(exist_ok=True)
(out/'statistics.json').write_text(json.dumps(stats, ensure_ascii=False, indent=2))
(out/'annotator2_original_labels.json').write_text(json.dumps(
    {f'A{i:03d}': label for i,label in enumerate(SECOND,1)}, indent=2))
for name, selected in [('comparison.csv', rows), ('disagreements.csv', disagreements)]:
    with (out/name).open('w',encoding='utf-8-sig',newline='') as handle:
        writer=csv.DictWriter(handle,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(selected)

book=Workbook();book.remove(book.active)
for name, selected in [('全部60题',rows), ('分歧待复核',disagreements)]:
    sheet=book.create_sheet(name)
    sheet.append(['题号','标注员1','标注员2','第二人原文','一致','抽样参考标签','用户话语','Context','复核最终标签','复核备注'])
    for r in selected:
        sheet.append([r['item_id'],r['annotator1'],r['annotator2'],r['annotator2_original'],
                      '是' if r['agreement'] else '否',r['reference_stratum'],r['user_utterance'],r['context'],'',''])
    sheet.auto_filter.ref=sheet.dimensions;sheet.freeze_panes='C2'
    for col,width in [('A',12),('B',14),('C',14),('D',16),('E',10),('F',18),('G',75),('H',110),('I',18),('J',45)]:
        sheet.column_dimensions[col].width=width
    for i in range(2,sheet.max_row+1):sheet.row_dimensions[i].height=65
sheet=book.create_sheet('统计')
for row in [['指标','值'],['题目数',60],['passage数',46],['完全一致题数',stats['agreement_count']],
            ['分歧题数',len(disagreements)],['一致率',agreement],['一致率95%CI',str(stats['agreement_rate_ci95'])],
            ["Cohen's kappa",kappa],['Kappa 95%CI',str(stats['cohen_kappa_ci95'])],
            ['映射','第二人修正版本，按原文标签录入，无VALID或None；上一版另行保留。'],
            ['参考标签','仅用于抽样对照，未作为人工最终真值；本工作簿仅供研究者。'],
            ['复核','两人不能多数票裁决；分歧保留，复核栏留空。']]:sheet.append(row)
sheet.column_dimensions['A'].width=28;sheet.column_dimensions['B'].width=100
for sheet in book:
    for row in sheet:
        for cell in row:
            cell.font=Font(name='Arial',size=11)
            cell.alignment=Alignment(vertical='top',wrap_text=True)
    for cell in sheet[1]:
        cell.font=Font(name='Arial',bold=True,color='FFFFFF')
        cell.fill=PatternFill('solid',fgColor='24476A')
path=out/'two_annotators_summary.xlsx';book.save(path)
verified=load_workbook(path,data_only=True)
assert verified['全部60题'].max_row==61
assert verified['分歧待复核'].max_row==len(disagreements)+1

lines=['# 两位标注员分类汇总','', '第二人修正版按所给表格从上至下对应A001–A060，最上方PC计作A001；无标签映射。上一版保留在独立目录。','',
    f"一致：{stats['agreement_count']}/60（{agreement:.1%}），95% passage-cluster CI [{intervals[0,0]:.1%}, {intervals[1,0]:.1%}]。",
    f"Cohen’s κ = {kappa:.3f}，95% passage-cluster CI [{intervals[0,1]:.3f}, {intervals[1,1]:.3f}]。",
    f'分歧：{len(disagreements)}题。','', '|标签|标注员1|标注员2|','|---|---:|---:|']
for label in LABELS:lines.append(f"|{label}|{counts['annotator1'].get(label,0)}|{counts['annotator2'].get(label,0)}|")
lines+=['','## 分歧题目','','|题号|标注员1|标注员2|','|---|---|---|']
for r in disagreements:lines.append(f"|{r['item_id']}|{r['annotator1']}|{r['annotator2']}|")
lines+=['','## 方法与边界','',
    '5000次按46个original_index passage聚类重采样，两个标注员标签作为配对一起抽样；种子20260821；percentile 95%CI。',
    '报告未加权Cohen’s κ：分类为名义尺度，没有有序权重。CI反映passage抽样，不涵盖更换标注员的不确定性。',
    '本次是原问题集按构造标签各20条抽样的60题，不含另外None60对照集。人工标出的None是对这60题的重新判断。',
    '两人标注无多数票；没有自动产生最终真值。先核对两人是否使用同一版本题本、相同分类定义，再复核分歧。',
    '抽样参考标签只是构造时类别；与它一致不等于人工标签正确。研究者工作簿含参考标签，不再用于独立盲标。']
(out/'summary.md').write_text('\n'.join(lines)+'\n')
(out/'provenance.json').write_text(json.dumps({str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in
    [ROOT/'05_annotation_results.csv',reference_path,Path(__file__)]},indent=2))
print(json.dumps(stats,ensure_ascii=False,indent=2))
