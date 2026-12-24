"""Offline presentation of two L2 experiments on the same document set."""
from collections import Counter
from tools.review_report import cell, table, _feature_section
from pathlib import Path

from parsers.markdown_parser import read_scenario
from workflow.resource_analysis import conflict_report


def _partition(features, expected):
    members = [m for f in features for m in f['members']]
    if (set(members) != set(expected) or len(members) != len(expected)
            or any(not f['members'] or len(f['members']) != len(f['reasons']) for f in features)):
        raise ValueError('集合成员缺失、重复或归属理由不完整')
    return Counter(len(f['members']) for f in features)


def _example(plan):
    report = conflict_report(plan)
    if not report['complete']:
        raise ValueError('预检示例必须为完整批次')
    schedule = report['feature_schedule']
    docs = plan['documents']
    groups = plan.get('group_plans', {})
    units = {}
    for d in docs:
        key = (d.get('sql_plan') or {}).get('group_id', d['document_id'])
        units.setdefault(key, []).append(d)
    rows = []
    codes = {key: f'U{i}' for i, key in enumerate(units, 1)}
    for key, members in units.items():
        sql = groups.get(key, members[0].get('sql_plan')) or {}
        batch = next(n for n, b in enumerate(report['batches'], 1) if key in b['groups'] + b['documents'])
        rows.append([batch, codes[key], '共享' if key in groups else ('独立' if sql else '无需造数'),
                     '、'.join(d['title'] for d in members), sql.get('preflight', {}).get('registered_rows', 0)])
    labels = {d['document_id']: d['title'] for d in docs}
    unit_ids = {d['document_id']: (d.get('sql_plan') or {}).get('group_id', d['document_id']) for d in docs}
    sections = ['<a id="sample"></a>', f'## 独立预检实验 · {len(docs)} 篇文档',
                '> 本节来自另一轮实验，功能集合编号重新从 F1 开始。下列资源冲突及分批仅适用于这批文档。',
                f"共 {sum(len(d['case_ids']) for d in docs)} 条用例，{len(schedule['features'])} 个功能集合，"
                f"{len(units)} 个准备单元。预检登记 {sum(r[-1] for r in rows)} 行，建议分 {len(report['batches'])} 批。",
                '### 造数复用与建议批次',
                table(['批次', '单元', '准备方式', '文档', '预检行数'], sorted(rows))]
    for key, feature in schedule['features'].items():
        positions = [row[1] for row, members in zip(rows, units.values())
                     if any(d['document_id'] in feature['members'] for d in members)]
        if len(positions) > 1:
            sections.append(f"**{key} {cell(feature['name'])}** 的 {len(feature['members'])} 篇文档分布在 "
                            f"{'、'.join(positions)}。可共用前置数据的文档集中准备，其余文档独立准备。")
    sections.extend(_feature_section(schedule, labels, unit_ids, codes))
    return '\n\n'.join(sections)


def render_experiment(manifest, clusters, baseline, example=None):
    docs = [d for d in manifest['documents'] if 'target_conditions' in d]
    by_id = {d['scenario_id']: d for d in docs}
    if not docs or len(by_id) != len(docs):
        raise ValueError('对照实验需要非空、唯一的场景编码')
    old, new = baseline['plan']['features'], clusters['features']
    before = _partition(old, [d['document_id'] for d in docs])
    after = _partition(new, by_id)
    previous = {m: f['name'] for f in old for m in f['members']}
    total = len(docs)
    omitted = [d for d in manifest['documents'] if 'target_conditions' not in d]
    cases = sum(len(d['case_ids']) for d in docs)
    stats = clusters['stats']
    ids = {d['scenario_id']: i for i, d in enumerate(docs, 1)}
    cards, changes, checks_by_doc, overview = [], [], [], []
    cross_count = 0
    for i, f in enumerate(new, 1):
        members = [by_id[m] for m in f['members']]
        cross = len({Path(d['source_path']).parent for d in members}) > 1
        cross_count += cross
        title = f"F{i}　{f['name']}"
        if len(members) > 1:
            changes.append([title, '、'.join(dict.fromkeys(previous[d['document_id']] for d in members)),
                            len(members), '跨目录' if cross else '同目录'])
        content = []
        for d, reason in zip(members, f['reasons']):
            path = Path(d['source_path'])
            source = read_scenario(path)
            if source.source_hash != d['source_hash'] or len(source.cases) != len(d['case_ids']):
                raise ValueError('原文已变化，请核对实验输入 ' + path.name)
            checks = [[n, c.name, c.expected[:80]] for n,c in enumerate(source.cases, 1)]
            content.append([ids[d['scenario_id']], d['scenario_id'], d['title'], len(checks),
                            previous[d['document_id']], reason])
            checks_by_doc.extend([f"### F{i} · {cell(d['title'])}", cell(path.parent.name + '/' + path.name),
                                  table(['序号', '用例名', '预期结果摘录'], checks)])
        overview.append([title, len(members), sum(len(d['case_ids']) for d in members),
                         '、'.join(d['title'] for d in members)])
        cards.extend([f'### {cell(title)}', table(['输入序号', '功能点编码', '标题', '用例', '上轮主题', '本轮归属理由'], content)])
    values = []
    for label, features, sizes in [('联合规划', old, before), ('独立聚类', new, after)]:
        values.append([label, len(features), sizes[1], len(features)-sizes[1],
                       f"{total-sizes[1]} / {total}（{(total-sizes[1])/total:.1%}）"])
    sizes = sorted(set(before) | set(after))
    nav = ['[聚类方法](#method)', '[集合清单](#catalog)', '[归属依据](#reasons)', '[用例摘录](#checks)']
    if example:
        nav.insert(2, '[造数与冲突矩阵](#sample)')
    sections = ['# 测试文档预处理实验报告',
                ' · '.join(nav), '## 批次总览',
                f"原始 {len(manifest['documents'])} 篇，复用初评通过的 **{total} 篇、{cases} 条用例**。"
                f"同一批文档从 {len(old)} 个集合归纳为 **{len(new)} 个业务功能集合**，"
                f"其中 {cross_count} 个跨目录。{total} 篇均有唯一主归属，无遗漏或重复。",
                table(['方案', '集合数', '单篇集合', '多篇集合', '多篇集合覆盖率'], values),
                f"多篇集合的文档覆盖率提高了 **{(before[1]-after[1])*100/total:.1f} 个百分点**。"
                '覆盖率按归入多篇集合的文档数除以参试文档数计算，无法直接衡量分类准确率、造数复用率或并行加速比。',
                table(['每个集合的篇数', *sizes], [['上轮集合数', *[before[n] for n in sizes]],
                                                  ['本轮集合数', *[after[n] for n in sizes]]]),
                '> 本轮只验证业务聚类。尚未在该批次执行共享造数、依赖分析、SQL 预检或浏览器测试。',
                '<a id="method"></a>', '## 从功能点到业务集合',
                table(['层级', '判断依据', '示例'], [
                    ['L1 具体操作', '文档的功能点编码标识测试场景', '按标签过滤、按成员过滤'],
                    ['L2 业务功能集合', '核心业务对象和单一业务主题', '看板卡片过滤'],
                    ['L3 页面或模块', '功能所在的上层范围', '看板模块']]),
                '### 实验步骤',
                '1. **复用初评。** 逐篇核对原文哈希和用例数量，保留已完成目标条件分析的文档。\n'
                '2. **精简输入。** 只发送输入序号、文档标题、用例名和每条预期前 80 字。剔除数据库路径、共享状态和造数需求。\n'
                '3. **建立主题目录。** 开启思考模式，通读全批，按业务对象和用户目标命名主题。不同页面入口、权限或配置项可以归入同一主题。\n'
                '4. **确定唯一归属。** 对照验收目标，把同一主题下的操作归在一起。逐一检查单篇能否合并，复核多篇是否只是同页。没有强制集合数量。\n'
                '5. **校验结果。** 程序检查序号范围、重复、遗漏和理由对应关系。以下逐篇列出模型归属理由，供人工核验。',
                *[f"排除文档 `{d['scenario_id']}`。{cell(d.get('error', '未通过初评'))}" for d in omitted],
                '### 模型调用记录',
                table(['方案', '模型', '任务', '思考', '请求数', '输入 tokens', '耗时'], [
                    ['上轮', baseline['stats'][0]['model'], '联合规划', '关闭', len(baseline['stats']),
                     sum(row['usage']['prompt_tokens'] for row in baseline['stats']), str(baseline['seconds']) + ' 秒'],
                    ['本轮', stats['model'], '仅业务聚类', '开启', 1, stats['usage']['prompt_tokens'], str(stats['seconds']) + ' 秒']]),
                '上轮含校验修订。' + cell(baseline['plan'].get('warning', '')),
                '本轮同时改变了任务拆分、输入、提示词和思考模式，无法单独归因。两轮任务范围不同，耗时不能直接用于比较全流程效率。',
                '### 功能集合如何进入后续调度',
                '业务集合用于分类和汇报。程序从整批文档提取公共路径，模型核对账号独立性、状态与权限，允许跨集合共享造数。'
                '仅当后序文档必须使用前序实际结果时才建立依赖。SQL 预检后按资源声明计算冲突，最终以共享组或独立文档为单位申请锁。',
                '<a id="catalog"></a>', '## 功能集合与成员清单',
                table(['编号与集合', '篇数', '用例数', '成员文档'], overview),
                '### 多篇集合如何形成',
                '例如，按成员过滤的验收目标是筛选卡片，成员只是条件。查看看板成员的验收目标是确认成员名单，因此分开归类。',
                table(['本轮集合', '上轮主题（去重）', '篇数', '目录关系'], changes),
                '### 人工复核重点',
                '单篇集合需要检查同一子对象是否仍按操作拆分，例如子任务到期日和可见性。多篇集合需要核对名称能否覆盖全部入口，例如彩色文本和用户提及也涉及评论。下表保留模型原始归属。']
    if example:
        sections.append(_example(example))
    sections.extend(['<a id="reasons"></a>', '## 逐篇功能点归属与验收依据', *cards,
                     '<a id="checks"></a>', '## 附录 · 聚类输入的用例与预期摘录', *checks_by_doc])
    return '\n\n'.join(sections) + '\n'
