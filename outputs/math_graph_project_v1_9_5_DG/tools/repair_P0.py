"""Build the P0 candidate from the immutable MT authority and V1.8.1 audit."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from uuid import uuid5, NAMESPACE_URL

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT.parent / 'math_graph_project_v1_8_MT'
AUDIT = ROOT.parent / 'audit_v1_8_1'
OUT = ROOT / 'audit_v182_P0'
BASE_SHA = '6ef3eaca686f5e20c12ac7468a28dc6ba50f3712d5d2853863cdb59a1bc2a991'
VERSION = '1.8.2-P0'
DATE = '2026-11-04'


def read(path):
    return json.loads(path.read_bytes())


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(json.dumps(value, ensure_ascii=False, indent=2).encode('utf8') + b'\n')


def digest(value):
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def uid(name):
    return 'mg:' + str(uuid5(NAMESPACE_URL, 'mathgraph/V182-P0/' + name))


def baseline():
    raw = (OLD/'data/math_knowledge_graph.json').read_bytes()
    if sha256(raw).hexdigest() != BASE_SHA:
        raise SystemExit('Frozen MT authority checksum mismatch. No candidate written.')
    return json.loads(raw)


DET_STEPS = [
    '以列为指标定义 det A = Σ_{σ∈S_n} sgn(σ)∏_{j=1}^n a_{σ(j),j}，n=0 用空积1。每一乘积对各列恰有一个因子，分配律给逐列线性。',
    '若第p、q列相同，把σ与σ∘(p q)配对。乘积相同而符号相反，故和为0，即使2不是单位也成立。交换两列一般使行列式乘−1，由同一置换重编号可见。',
    '单位矩阵仅恒等置换给1。任何归一化交替多线性函数展开各列的标准基坐标，重复基列项为零，其余按置换符号乘1，所以唯一。转置用σ↦σ⁻¹和交换律，故行版本也成立。',
]
CB_STEPS = [
    '若r=0，两边均为1，由唯一的空子集给出。r>0时，令x_i为X第i列，第j个乘积列是Σ_i x_i y_{ij}。环行列式的列多线性给出对所有(i₁,…,iᵣ)的展开，每项为 det(x_{i₁},…,x_{iᵣ})∏_j y_{iⱼ,j}。',
    '环行列式的交替性消去重复索引。若r>m，全部索引组均重复或没有索引组，所以结果为0。',
    '固定剩余索引集S={s₁<⋯<sᵣ}。写iⱼ=s_{π(j)}，由环行列式的列置换符号律抽出det X[:,S]，余下Σ_π sgn(π)∏_j y_{s_{π(j)},j}，恰为det Y[S,:]的Leibniz展开。按S求和即得公式。',
]
SUB_STEPS = [
    '子结构的定义只涉及常量、函数封闭及关系解释的限制。同构的定义要求双射、保持常量和函数，并双向保持关系。',
    '对项归纳，子结构包含与同构都保持项值。再从原子式开始按布尔联结词归纳，关系限制或双向保持及等号给无量词公式的双向保真。',
    '对同构 h，存在量词的正向把证人 b 送到 h(b)，反向由满射取目标证人的原像。对扩充赋值用归纳假设。全称量词可用 ¬∃¬ 或双向搬运任意元素，故全部一阶公式保真。',
    '普通子结构没有证人满射这一步。例如加法群2ℤ⊆ℤ，参数2的∃x(x+x=2)在ℤ真、在2ℤ假。',
]
EMBED_STEP = '取初等嵌入定义中的空参数元组，即对每个L句子σ都有M⊨σ当且仅当N⊨σ，由句子判据得M≡N。'
SKOLEM_STEPS = [
    '在ZFC中良序化M，固定默认元素。每个存在公式及其有限参数元组对应选最早证人或默认值的Skolem函数。',
    '从A与一个默认元素出发，加入所有常量，按ω步对原函数与Skolem函数封闭。令λ=max(|A|,|L|,ℵ₀)，有限字符串的公式数≤max(|L|,ℵ₀)，有限元组数及可数并均至多λ。',
    '并集含常量且对原函数封闭，取关系限制给子结构。任一有限参数元组落在同一有限阶段，存在式的证人落在下一阶段，由Tarski–Vaught得N≺M。',
    '若给定κ≥max(|A|,|L|,ℵ₀)且κ≤|M|，选M中κ元子集B，令C=A∪B，则|C|=κ。以C启动同一闭包得κ≤|N|≤κ。无指定A时取A=∅。',
]
UP_STEPS = [
    '给M的初等图加入κ个两两不同的新常量。有限部分由M的无限性满足，由任意集合大小签名的紧致性得模型K，其L约化含M的初等副本i[M]及κ个互异见证。',
    '在K的L约化中令A=i[M]∪{κ个见证}，则|A|=κ且κ≥max(|L|,ℵ₀)、κ≤|K|。应用指定A的精确向下版本取A⊆N≺K且|N|=κ。i[M]≺K与N≺K共同给i[M]≺N。沿同构把副本搬回M。',
    '理论版先在任一无限T模型中选可数无限种子，用向下上界版保留该种子并取得大小至多max(|L|,ℵ₀)的无限初等子模型，再用结构版扩张到κ。',
]
EQ_STEPS = [
    '固定非空X、同一实域或复域，取有界函数的空间ℓ∞(X)。对级数仅比较其部分和s_N与给定和s均在此空间时的收敛。',
    '若s_N一致趋于s，对给定ε>0用ε/2的一致界，再取上确界，得‖s_N−s‖∞≤ε/2<ε。',
    '若‖s_N−s‖∞→0，则每个x处的误差均≤该范数，直接得一致收敛。',
]


def repair(old):
    d = deepcopy(old)
    nodes = {n['display_id']: n for n in d['nodes']}
    edges = {e['id']: e for e in d['relations']}
    risks = {r['id']: r for r in read(AUDIT/'high_risks.json')}
    reviews = []
    touched = {}

    def review(risk, ids, reason, kind='node', suffix=''):
        record = dict(id='P0-'+risk+suffix, entity_ids=ids, entity_kind=kind, status='mathematically_reviewed',
                      reasoning=reason, date=DATE, source_ids=risks[risk]['reference_ids'], formal_verified=False)
        if kind == 'node':
            record['name'] = risk+' '+risks[risk]['title']
        else:
            record['name'] = risk+' '+risks[risk]['title']
            record['outcome'] = 'versioned_relation_review'
        reviews.append(record)
        return record

    def revise(alias, risk, **changes):
        n = nodes[alias]
        current = n.get('revision', 1)
        snapshot = {k: deepcopy(n[k]) for k in ('name','statement','hypotheses','proofs','math_blocks') if k in n}
        n.setdefault('statement_history', []).append(dict(version=old['dataset_version'], revision=current, **snapshot))
        n.update(changes, revision=current+1)
        touched[n['id']] = risk
        return n

    def edge(risk, **changes):
        e = edges[risks[risk]['edge_ids'][0]]
        e.update(changes)
        touched[e['id']] = risk
        return e

    def rewrite_proof(alias, risk, steps, **changes):
        p = deepcopy(nodes[alias]['proofs'][0])
        p['text'] = '\n'.join(steps)
        return revise(alias, risk, proofs=[p], **changes)

    hessian = revise('K-AE6FC2DD13','R01', name='Hessian 二阶判别与奇异半定情形',
        statement='设实值函数f在ℝⁿ的开邻域内为C²，a为驻点。Hessian正定给严格局部极小，负定给严格局部极大，不定给鞍点。若半正定但非正定或半负定但非负定，标准二阶判别一般不足。术语上半正定包含正定，半负定包含负定。',
        hypotheses=['f实值、开邻域C²，Df(a)=0，Hessian在a点取值'],
        math_blocks=[dict(latex=r'\nabla^2(x^4+y^2)(0,0)=\nabla^2(-x^4+y^2)(0,0)=\operatorname{diag}(0,2)',display=True)],
        proofs=[dict(origin='P0',route_id='P0:hessian',level='written_route_not_formal',formal_verified=False,
                     text='Taylor余项为o(‖h‖²)。正负定时单位球紧致给统一严格符号界，不定时沿两个异号方向取点。x⁴+y²在原点严格极小，−x⁴+y²沿两轴异号，两者Hessian同为diag(0,2)。取负给半负定版本。x²+y²的Hessian为2I，属于半正定且二阶即可断定极小。')])
    review('R01',[hessian['id']],hessian['proofs'][0]['text'])
    mle = edge('R02',type='concept_prerequisite',strict_eligible=False,proof_id=None,
        reason='备选模型核验线索。目标直接假设相同的I，所选证明使用score CLT、中值展开和Slutsky。', verification_status='manually_reviewed')
    review('R02',[mle['id']],mle['reason'],'relation')

    old_det = nodes['K-4BF9BC9473']; cb = nodes['GT-CAUCHYBINET']
    det = dict(id=uid('ring-det'),display_id='P0-RING-DET',name='交换含幺环上的Leibniz行列式',aliases=[],
        source_records=[dict(source_id='src:V182:P0',original_key='P0-RING-DET')],
        kinds=['引理'], domains=cb['domains'],catalog_memberships=['GT:G'],origin='extension',extension_batch='V182-P0',
        statement='对任意交换含幺环R和n≥0，Leibniz公式定义R上的n阶行列式。它是归一化的交替列多线性函数且唯一，列置换按符号作用。转置保持行列式。空行列式为1。',
        hypotheses=['R交换含幺，n为非负整数；不要求整环或可逆的2'], statement_status='source_supported_statement',
        proofs=[dict(origin='P0',route_id='P0:ring-det',text='\n'.join(DET_STEPS),level='written_route_not_formal',formal_verified=False)],
        notes=['参见本批交换环证明专题。'],review_status='mathematically_reviewed',issue_ids=[],references=['p0:ring-det'],
        revision=1,prerequisites=[],downstream=[cb['id']],dependency_completeness='partial',proof_completeness='sketch_only',formal_verified=False,
        math_blocks=[dict(latex=r'\det A=\sum_{\sigma\in S_n}\operatorname{sgn}(\sigma)\prod_{j=1}^n a_{\sigma(j),j}',display=True)])
    nodes[det['display_id']]=det
    d['nodes'].append(det)
    d['registry']['alias_bindings'][det['display_id']]=det['id']
    rewrite_proof('GT-CAUCHYBINET','R03',CB_STEPS)
    revise('GT-CAUCHYBINET-P','R03',statement='\n'.join(CB_STEPS))
    field = edge('R03',type='structural_correspondence',strict_eligible=False,proof_id=None,
        reason='域版行列式与环版共享Leibniz公式。在系数环为域时相容，环版证明调用P0-RING-DET。', verification_status='manually_reviewed')
    ring = dict(id=uid('ring-det-cb'),source=det['id'],target=cb['id'],type='logical_dependency',strict_eligible=True,formal_verified=False,
        verification_status='proof_route_checked',reason='矩形乘积的列展开、重复列消去和排列符号重组均使用交换含幺环的行列式性质。',
        conditions=cb['hypotheses'],proof_id=nodes['GT-CAUCHYBINET-P']['id'],origin='extension',extension_batch='V182-P0',
        references=['p0:ring-det','v17gt:mtt'],cross_domain=False,cross_module=False)
    d['relations'].append(ring)
    review('R03',[field['id'],ring['id']],ring['reason'],'relation')
    review('R03',[det['id'],cb['id'],nodes['GT-CAUCHYBINET-P']['id'],nodes['GT-MATRIXTREE']['id']],
           '矩阵树在ℤ上使用环版公式。圈给列的带符号和为零，可直接用列线性和交替性消去。树的关联子式沿非根叶展开给±1。','node','-proof')

    emb = rewrite_proof('MT-EMBEDDING','R14', [EMBED_STEP,nodes['MT-EMBEDDING']['proofs'][0]['text']])
    r14 = edge('R14',type='structural_correspondence',strict_eligible=False, verification_status='manually_reviewed',
        reason='初等嵌入的保真条件限制到空参数元组，给出源节点描述的句子判据。现存方向只用于比较概念。')
    review('R14',[r14['id']],EMBED_STEP,'relation')
    review('R14',[emb['id']],EMBED_STEP,suffix='-proof')
    sub = rewrite_proof('MT-SUBSTRUCTURE','R15',SUB_STEPS)
    r15 = edge('R15',type='logical_dependency',reason='仅绑定同构保真的量词归纳步。用存在量词满足条件和同构满射双向搬运证人。')
    review('R15',[r15['id']],r15['reason'],'relation')
    review('R15',[sub['id']],SUB_STEPS[2],suffix='-proof')
    skolem = rewrite_proof('MT-SKOLEM','R16',SKOLEM_STEPS,
        statement='A. 指定A⊆M。有A⊆N≺M且|N|≤max(|A|,|L|,ℵ₀)。若max(|A|,|L|,ℵ₀)≤κ≤|M|，可同时保留A并取得|N|=κ。\nB. 无指定种子。若max(|L|,ℵ₀)≤κ≤|M|，有N≺M且|N|=κ。',
        hypotheses=['ZFC元理论；L为有限元符号的集合大小一阶签名，M非空','A版指定A⊆M，精确版另需|A|≤κ'])
    upward = rewrite_proof('MT-UPWARD','R16',UP_STEPS)
    review('R16',[skolem['id'],upward['id']],SKOLEM_STEPS[-1]+' '+UP_STEPS[1])
    review('R16',[e['id'] for e in edges.values() if e['strict_eligible'] and e['target'] in (skolem['id'],upward['id'])],
           '向下闭包先控制种子和语言大小。向上截取的种子含原模型副本及κ个互异见证，恰有κ个元素。','relation','-edges')

    convergence = nodes['K-4C1452C0C8']; historic_name = convergence['name']
    convergence = revise(convergence['display_id'],'R04',name='实数列收敛与发散的互斥分类',
        aliases=[*convergence['aliases'],dict(names=[historic_name],historical=True)])
    review('R04',[convergence['id']],'旧标题作可搜索别名，正文的实数收敛约定保留。')
    eq = edge('R05',equivalence_context='P0-uniform-sup')
    context = dict(id='P0-uniform-sup',name='同一有界函数空间内的一致收敛与上确界范数',members=[eq['source'],eq['target']],
                   conditions=[EQ_STEPS[0]],directions=EQ_STEPS[1:],display_only=True,formal_verified=False)
    d['equivalence_contexts'].append(context)
    review('R05',[eq['id']],' '.join(EQ_STEPS),'relation')
    review('R09',risks['R09']['edge_ids'],'Foundation仅在选A作哨兵的既有路线使用。取不同标签构成A×{0}及哨兵(∅,1)可绕开该步。结论背景和此路线的调用分别登记。','relation')
    review('R10',risks['R10']['node_ids'],'外部Con(ZFC)条件保留。可数传递模型的存在是更强假设，L与forcing两方向仍仅登记相对一致性文献。')
    review('R12',risks['R12']['edge_ids'],'旧proof_id经proof_of反查目标，见证据解析测试。','relation')
    review('R13',risks['R13']['node_ids'],'四色定理继续登记外部证明。Hall有限图形回归仅验证表示层。')

    d['sources'].append(dict(id='src:V182:P0',title='P0交换环行列式和Cauchy–Binet书面推导',type='source_supported_extension',date=DATE))
    d['references'].append(dict(id='p0:ring-det',title='Keith Conrad, Exterior powers',url='https://kconrad.math.uconn.edu/blurbs/linmultialg/extmod.pdf',
        locator='§2 交替性与反对称性，§6 交换环行列式；本批另给直接Leibniz证明',accessed=DATE))
    d['audit_v182_P0'] = dict(status='awaiting_independent_acceptance',date=DATE,baseline_sha256=BASE_SHA,records=reviews,theory_reviews=[context])
    d['dataset_version'], d['updated_at'] = VERSION, DATE
    index = {n['id']: dict(incoming=[],outgoing=[]) for n in d['nodes']}
    for e in d['relations']:
        index[e['source']]['outgoing'].append(e['id'])
        index[e['target']]['incoming'].append(e['id'])
    d['relation_index'] = index
    # Only directly revised targets receive refreshed local caches. The live relation index serves all queries.
    for alias in ('ST-MLENORMAL','GT-CAUCHYBINET','MT-EMBEDDING'):
        n=nodes[alias]
        n['prerequisites']=[e['source'] for e in d['relations'] if e['target']==n['id'] and e['strict_eligible']]
        touched.setdefault(n['id'],'R02')
    stats = d['statistics']
    stats.update(total_nodes=len(d['nodes']), relations=len(d['relations']), strict_relations=sum(e['strict_eligible'] for e in d['relations']),
        by_relation=dict(Counter(e['type'] for e in d['relations'])),by_node_kind=dict(Counter(k for n in d['nodes'] for k in n['kinds'])),
        latex_nodes=sum(bool(n.get('math_blocks')) for n in d['nodes']),latex_blocks=sum(len(n.get('math_blocks',[])) for n in d['nodes']))
    stats['current_origin_counts']=dict(nodes=dict(Counter(n['origin'] for n in d['nodes'])),relations=dict(Counter(e['origin'] for e in d['relations'])))
    return d, touched


if __name__ == '__main__':
    graph, _ = repair(baseline())
    save(ROOT/'data/math_knowledge_graph.json', graph)
