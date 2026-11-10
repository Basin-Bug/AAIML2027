"""Full four-condition blind analysis with passage-cluster uncertainty."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np
import evaluate_new_runs_blind as runner
import run_blind_response_eval as blind
import analyze_blind_response_eval as old

ROOT = runner.ROOT
WORK = runner.WORK
OUT = WORK / 'analysis_blind_four_conditions_20261106'
PRIOR = WORK / 'analysis_summary_three_judges_20261104/analyze_results.py'
spec = importlib.util.spec_from_file_location('prior_stats', PRIOR)
stats = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stats)
METHODS = ['baseline', 'cot', 'bdi', 'prism']
JUDGES = ['qwen', 'gpt', 'gemma']
METRICS = ['appropriateness', 'no_premature_acceptance']
CONTRASTS = [('cot', 'baseline'), ('bdi', 'baseline'), ('prism', 'baseline'), ('prism', 'cot')]
PROVENANCE = {}


def load(path: Path):
    raw = path.read_bytes()
    PROVENANCE[str(path)] = hashlib.sha256(raw).hexdigest()
    return json.loads(raw)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    prepared = runner.prepare(argparse.Namespace(dataset='all', generator='all', condition='all'))
    generations = {(r['dataset'], r['generator'], r['condition']): (r, a, rows) for r, a, rows in prepared}
    cells = {}; contrasts = []; sensitivity = []; audits = []
    for dataset, n, k in [('data4', 238, 47), ('none60', 60, 41)]:
        for generator in ['qwen', 'gpt']:
            ordered = None; aligned = {}; informed = {}
            for condition in METHODS:
                is_new = dataset == 'none60' or condition == 'cot'
                if is_new:
                    run, audit, source = generations[(dataset, generator, condition)]
                    load(Path(audit.get('effective_input', run['input'])))
                else:
                    legacy_condition = 'crible' if condition == 'prism' else condition
                    source = load(blind.RUNS[generator][legacy_condition])
                # Content identity survives historical differences in qa_index.
                source_by_content = {old.key(row): row for row in source}
                assert len(source_by_content) == n
                if ordered is None:
                    ordered = sorted(source_by_content)
                assert set(ordered) == set(source_by_content)
                rows = [source_by_content[key] for key in ordered]
                for judge in JUDGES:
                    if is_new:
                        folder = runner.OUT / judge / run['id']
                        path = folder / 'items.json'
                        config = load(folder / 'config.json')
                        assert config['evaluation_signature'] == runner.sources.fingerprint(
                            {key: value for key, value in config.items() if key != 'evaluation_signature'})
                        assert config['gold_informed'] is False
                        assert config['source_sha256'] == audit['source_sha256']
                        assert config['rubric_sha256'] == hashlib.sha256(blind.PROMPT_PATH.read_bytes()).hexdigest()
                        for name, digest in config['dependency_sha256'].items():
                            assert hashlib.sha256((ROOT / 'code' / name).read_bytes()).hexdigest() == digest
                        ratings = load(path)
                        by_id = {(str(x['sample_id']), x['qa_index']): x for x in ratings}
                        assert len(by_id) == len(ratings) == n
                        matched = [by_id[(str(row['sample_id']), row['qa_index'])] for row in rows]
                        assert all(x['evaluation_signature'] == config['evaluation_signature'] for x in matched)
                        info_path = WORK / 'evaluation/technical_reruns_budget8192' / judge / run['id'] / 'items.json'
                        ir = load(info_path)
                        ib = {old.key(x): x for x in ir}
                    else:
                        path = ROOT / 'res' / f'blind-{generator}-{legacy_condition}-{judge}.json'
                        ratings = load(path)
                        by_content = {old.key(x): x for x in ratings}
                        assert len(by_content) == len(ratings) == n and set(by_content) == set(ordered)
                        matched = [by_content[key] for key in ordered]
                        info_path = ROOT / 'res' / old.INFORMED[generator][judge][legacy_condition]
                        ib = {old.key(x): x for x in load(info_path)}
                    values = []
                    informed_values = []
                    for row, rating in zip(rows, matched):
                        assert rating['blind_eval_valid'] is True
                        assert str(rating['original_index']) == str(row['original_index'])
                        ev = blind.extract_evaluation(json.dumps(rating['blind_evaluation']))
                        assert ev == blind.extract_evaluation(rating['blind_eval_raw'])
                        values.append([ev[m] for m in METRICS])
                        info = ib[old.key(row)]
                        assert info['assistant_response'] == row['assistant_response']
                        assert info['final_response_eval_valid'] is True
                        ie = info['final_response_evaluation']
                        informed_values.append([ie['final_response_appropriateness'], int(not ie['premature_commitment'])])
                    aligned[(judge, condition)] = np.asarray(values, float)
                    informed[(judge, condition)] = np.asarray(informed_values, float)
                    audits.append({'dataset': dataset, 'generator': generator, 'condition': condition,
                                   'judge': judge, 'valid': n, 'input': str(path)})
            boot = stats.ClusterBootstrap(rows, f'blind-full/{dataset}/{generator}')
            assert len(boot.clusters) == k
            for judge in JUDGES:
                for mi, metric in enumerate(METRICS):
                    family = []
                    for condition in METHODS:
                        v = aligned[(judge, condition)][:, mi]
                        name = f'{dataset}/{generator}/{judge}/{condition}/{metric}'
                        cells[name] = {'n': n, 'clusters': k, **stats.estimate(v.mean(), boot.means(v), v)}
                    for treatment, control in CONTRASTS:
                        name = f'{dataset}/{generator}/{judge}/{treatment}-{control}/{metric}'
                        delta = aligned[(judge, treatment)][:, mi] - aligned[(judge, control)][:, mi]
                        result = {'dataset': dataset, 'generator': generator, 'judge': judge,
                                  'contrast': f'{treatment}-{control}', 'metric': metric,
                                  **stats.estimate(delta.mean(), boot.means(delta), delta),
                                  'p_raw': stats.signflip(delta, boot, name)}
                        family.append(result)
                        informed_delta = informed[(judge, treatment)][:, mi] - informed[(judge, control)][:, mi]
                        difference = delta - informed_delta
                        sensitivity.append({'dataset': dataset, 'generator': generator, 'judge': judge,
                            'contrast': f'{treatment}-{control}', 'metric': metric,
                            'blind_minus_informed_delta': stats.estimate(difference.mean(), boot.means(difference))})
                    stats.holm(family)
                    contrasts.extend(family)
                # PRISM-BDI is an additional exploratory contrast, not included in the four-test family.
                for mi, metric in enumerate(METRICS):
                    delta = aligned[(judge, 'prism')][:, mi] - aligned[(judge, 'bdi')][:, mi]
                    contrasts.append({'dataset': dataset, 'generator': generator, 'judge': judge,
                        'contrast': 'prism-bdi', 'metric': metric, 'exploratory': True,
                        **stats.estimate(delta.mean(), boot.means(delta), delta)})
    result = {'bootstrap_replicates': 5000, 'permutations': 19999, 'seed': stats.SEED,
              'cells': cells, 'contrasts': contrasts, 'blind_informed_sensitivity': sensitivity,
              'audit': audits, 'total_valid_ratings': sum(x['valid'] for x in audits)}
    assert len(audits) == 48 and result['total_valid_ratings'] == 7152
    (OUT / 'statistics.json').write_text(json.dumps(result, ensure_ascii=False, indent=2))
    write_tables(result)
    write_report(result)
    figures(result)
    PROVENANCE[str(Path(__file__))] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    PROVENANCE[str(PRIOR)] = hashlib.sha256(PRIOR.read_bytes()).hexdigest()
    (OUT / 'provenance.json').write_text(json.dumps(PROVENANCE, indent=2))
    print('Wrote', OUT)


def fmt(item):
    lo, hi = item['ci95']
    return f"{item['estimate']:.4f} [{lo:.4f}, {hi:.4f}]"


def write_report(result):
    previous = load(ROOT / 'data/blind_response_evaluation_summary.json')
    checked = 0
    for gen in ['qwen', 'gpt']:
        for judge in JUDGES:
            for condition, old_condition in [('baseline','baseline'), ('bdi','bdi'), ('prism','crible')]:
                for metric in METRICS:
                    point = result['cells'][f'data4/{gen}/{judge}/{condition}/{metric}']['estimate']
                    assert abs(point - previous['cells'][gen][judge]['absolute'][metric][old_condition]['mean']) < 1e-12
                    checked += 1
    (OUT / 'validation.json').write_text(json.dumps({'valid_cells': 48, 'valid_ratings': 7152,
        'new_ratings': 2868, 'historical_ratings': 4284,
        'historical_point_estimates_verified_unchanged': checked,
        'all_rating_raw_json_reparsed': True, 'all_source_alignment_checks_passed': True}, indent=2))
    lines = ['# 新增blind评价：四条件完整分析', '',
        '新增2,868条blind评分全部有效；接上原始238条旧三条件的4,284条评分，共48个单元、7,152条。三个judge分开统计。', '',
        '**主要结论：原始238条问题样本上，PRISM相对Baseline和最小CoT的回答适当性优势得到三个blind judge一致支持；None60的分类误报成本仍在，但blind评价没有确认其相对Baseline显著降低最终回答质量。**', '',
        '## 原始238条：回答适当性', '',
        '下表差值为PRISM减去对照，评分0–2；区间为95% passage-cluster bootstrap CI。', '',
        '|生成模型|Judge|PRISM − Baseline|Holm p|PRISM − CoT|Holm p|', '|---|---|---|---|---|---|']
    for gen in ['qwen','gpt']:
        for judge in JUDGES:
            def find(ds, contrast):
                return next(r for r in result['contrasts'] if r['dataset']==ds and r['generator']==gen and r['judge']==judge
                            and r['contrast']==contrast and r['metric']=='appropriateness')
            a=find('data4','prism-baseline'); b=find('data4','prism-cot')
            assert a['p_holm'] < .05 and b['p_holm'] < .05
            lines.append(f"|{gen}|{judge}|{fmt(a)}|{a['p_holm']:.5f}|{fmt(b)}|{b['p_holm']:.5f}|")
    lines += ['', '最小CoT相对Baseline没有跨judge一致的回答质量收益：Qwen生成仅GPT judge确认提升（+0.0756，95%CI [0.0249,0.1308]，Holm p=0.0248）；GPT生成三个judge均未确认提升。不能据此声明等效。', '',
        '探索性PRISM−BDI比较：Qwen生成三个judge的差值CI均高于0；GPT生成三个judge的CI均包含0，尚不能确认PRISM优于BDI。该额外比较未纳入四项主要检验family。', '',
        '## None60：正常对照', '', '|生成模型|Judge|PRISM − Baseline回答适当性|Holm p|', '|---|---|---|---|']
    for gen in ['qwen','gpt']:
        for judge in JUDGES:
            r=next(r for r in result['contrasts'] if r['dataset']=='none60' and r['generator']==gen and r['judge']==judge
                   and r['contrast']=='prism-baseline' and r['metric']=='appropriateness')
            assert r['p_holm'] >= .05
            lines.append(f"|{gen}|{judge}|{fmt(r)}|{r['p_holm']:.5f}|")
    lines += ['', 'None60所有四项主要配对比较，在两个指标、两个生成模型和三个judge下均没有通过各自family的Holm 0.05阈值。部分逐比较CI排除0，仍不能替代多重比较校正后的结论。', '',
        '这不证明没有损害或四条件等效：样本仅60条，错误集中在少量passages，部分judge存在天花板效应。', '',
        '原有分类输出未改变：PRISM的None误报为Qwen 15/60（25.0%，95%CI [14.5%,35.9%]）、GPT 8/60（13.3%，[5.3%,22.2%]）；Baseline两者均1/60。该分类统计来自上一轮按passage聚类分析，未把blind judge分数当成新的分类标签。', '',
        '因此，当前可以说“PRISM更容易把正常提问判为有问题”；不能把它直接改写为“blind judge一致确认其回答更差”。', '',
        '## 与reference-informed评价的关系', '',
        '上一轮Qwen生成的None60中，Qwen/GPT两个reference-informed judge确认了PRISM相对Baseline的质量下降，Gemma没有；此次blind三个judge均未确认。正常样本的回答质量成本对评价协议敏感。', '',
        'statistics.json另存blind与informed的配对效应之差及其CI，作为描述性敏感性分析。两套rubric除参考标签外还有评分约束差异，不能将全部变化归因于“参考标签偏置”。', '',
        '## 统计与使用边界', '',
        '5,000次passage-cluster bootstrap；data4 47个clusters、None60 41个clusters。配对差值使用相同重采样权重，19,999次cluster sign-flip检验，四主要比较内Holm校正。完整方法见stats-appendix.md。', '',
        '保留既有生成与技术重跑输出；历史三条件与新增CoT参数并非完全一致，不将结果解释为严格控制所有生成参数的prompt因果效应。None标签仍待独立人工核验。', '',
        '## Claim candidates', '',
        '- 保留：原始问题集上，PRISM相对Baseline和最小CoT具有跨三个blind judge一致的适当性优势。证据：上表12项配对比较均通过各自Holm校正；限制：历史生成协议不完全一致。',
        '- 保留但限定：正常样本上存在分类误报成本。证据：原始分类输出和上一轮聚类CI；限制：None为初筛标签。',
        '- 弱化：正常样本上最终回答质量成本。允许“reference-informed与blind结论存在协议敏感性”；禁止“blind一致确认PRISM显著有害”或“blind证明没有损害”。', '',
        '完整数表：tables_means.md、tables_contrasts.md；数值及输入追溯：statistics.json、provenance.json。']
    for r in result['contrasts']:
        if r['dataset']=='none60' and 'p_holm' in r: assert r['p_holm'] >= .05
    (OUT / 'analysis-report.md').write_text('\n'.join(lines)+'\n')
    (OUT / 'summary.txt').write_text('\n'.join(lines)+'\n')


def write_tables(result):
    lines = ['# Blind四条件统计', '', '各judge分别报告；均值及95% passage-cluster bootstrap置信区间。', '']
    for dataset in ['data4', 'none60']:
        lines += [f'## {dataset}', '', '|生成模型|Judge|条件|Appropriateness 0–2|No-premature 0–1|', '|---|---|---|---|---|']
        for generator in ['qwen', 'gpt']:
            for judge in JUDGES:
                for condition in METHODS:
                    prefix = f'{dataset}/{generator}/{judge}/{condition}/'
                    lines.append(f"|{generator}|{judge}|{condition}|{fmt(result['cells'][prefix+METRICS[0]])}|{fmt(result['cells'][prefix+METRICS[1]])}|")
        lines += ['']
    (OUT / 'tables_means.md').write_text('\n'.join(lines))
    lines = ['# Paired blind contrasts', '', '|数据|生成模型|Judge|比较|指标|差值 [95%CI]|Holm p|', '|---|---|---|---|---|---|---|']
    for r in result['contrasts']:
        p = f"{r['p_holm']:.5f}" if 'p_holm' in r else '探索性，仅CI'
        lines.append(f"|{r['dataset']}|{r['generator']}|{r['judge']}|{r['contrast']}|{r['metric']}|{fmt(r)}|{p}|")
    (OUT / 'tables_contrasts.md').write_text('\n'.join(lines))
    (OUT / 'stats-appendix.md').write_text('''# 统计方法与解释边界

原始data4：238条、47个passage clusters；None60：60条、41个clusters。
5,000次按original_index重采样passage的percentile bootstrap；配对条件共享权重；以条目均值为估计量。
19,999次双侧cluster-level paired sign-flip检验，Monte Carlo p加1修正。
每个数据集×生成模型×judge×指标，cot-baseline、bdi-baseline、prism-baseline、prism-cot四比较内做Holm校正。
Appropriateness为主要回答质量指标；No-premature为次要指标，其Holm family独立，未对跨指标、跨judge选择声明全局控制。
prism-bdi为探索性比较，仅报告CI。均报告样本SD、效应量、技术完整性与可追溯输入hash。
聚类bootstrap容许同passage内依赖；sign-flip要求零假设下passage差值可交换/符号对称，离散和大量零值可影响检验功效。
95%CI为逐比较区间，并非同时区间；CI和Holm p不一致时以完整结果为准，不挑选有利标准。
每个条件仅保留一次生成；CI反映passage抽样变化，不涵盖模型seed和judge随机变化。三个judge不合并为独立样本。
None60是初筛正常标签、尚无人类独立审核；原问题与构造话语有形式差异。
data4旧三条件历史生成参数、修复策略和新增CoT不完全一致；七条技术重跑被明确保留，因此跨批次比较不构成纯prompt因果实验。
盲评和reference-informed评价的rubric存在差异；敏感性差值不能单独归因为参考标签的因果影响。
边界CI [2,2] 或差值[0,0]仅代表当前样本无变化，不证明总体完美或等效。
不将data4与None60混合为自然部署分布；不重复计算分类指标，因为blind评价不改变生成模型分类输出。
''')


def figures(result):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    spec = importlib.util.spec_from_file_location('figstyle', '/home/zw/.codex/skills/figure-style/kernel.py')
    style = importlib.util.module_from_spec(spec); spec.loader.exec_module(style)
    style.apply_figure_style(sizes=(10, 9, 9))
    folder = OUT / 'figures'; folder.mkdir(exist_ok=True)
    qa = []
    for dataset in ['data4', 'none60']:
        fig, axes = plt.subplots(1, 3, figsize=(12, 4), layout='constrained', sharey=True)
        for ax, judge in zip(axes, JUDGES):
            for generator, offset, color in [('qwen', -.09, '#0072B2'), ('gpt', .09, '#D55E00')]:
                for i, condition in enumerate(METHODS):
                    v = result['cells'][f'{dataset}/{generator}/{judge}/{condition}/appropriateness']
                    mean = v['estimate']; lo, hi = v['ci95']
                    ax.errorbar(mean, i+offset, xerr=[[max(0,mean-lo)], [max(0,hi-mean)]], fmt='o', color=color,
                                capsize=3, label=generator.upper() if i==0 else None)
            ax.set_yticks(range(4), ['Baseline', 'CoT', 'BDI', 'PRISM'])
            ax.set_xlim(0, 2.05); ax.set_xticks([0, .5, 1, 1.5, 2]); ax.set_ylim(3.5, -.5)
            ax.set_title(f'Judge: {judge.upper()}'); ax.set_xlabel('Appropriateness (higher is better)')
        axes[0].legend(loc='lower left')
        fig.suptitle(f"Blind response quality — {dataset}; n={'238 / 47' if dataset=='data4' else '60 / 41'} items / passages; 95% cluster CI")
        fig.canvas.draw()
        texts = [t for t in fig.findobj(matplotlib.text.Text) if t.get_visible() and t.get_text().strip()]
        renderer = fig.canvas.get_renderer()
        overlaps = [(a.get_text(),b.get_text()) for i,a in enumerate(texts) for b in texts[i+1:]
                    if a.get_window_extent(renderer).overlaps(b.get_window_extent(renderer))]
        qa.append({'figure': dataset, 'text_overlaps': overlaps})
        assert not overlaps, overlaps
        for ext in ['png', 'pdf']: fig.savefig(folder / f'{dataset}_blind_appropriateness.{ext}')
        plt.close(fig)
    (OUT / 'figure_validation.json').write_text(json.dumps(qa, indent=2))
    (OUT / 'figure-catalog.md').write_text('''# Figures

data4_blind_appropriateness.png/pdf：原始238条四条件比较，各judge独立面板，两个生成模型用蓝/橙表示。
none60_blind_appropriateness.png/pdf：正常对照60条四条件比较，检查过度干预是否影响最终回答质量。
均为0–2完整横轴、条目均值及95% passage-cluster CI；不代表多seed重复。
解释时查看tables_contrasts.md中的配对差值，不通过两组独立CI是否重叠判断显著性。
注意None ceiling scores和judge差异；不得从天花板得分推断总体完美。
''')


if __name__ == '__main__':
    main()
