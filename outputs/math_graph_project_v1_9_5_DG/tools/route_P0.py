"""Resolve versioned, route-specific uses and keep unidentified steps explicit."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
from repair_P0 import AUDIT, BASE_SHA, OUT, ROOT, read, save, digest


# Each row follows the frozen audit order within the target. S locates a statement
# clause, P a proof excerpt, and A an assumption used in a proof excerpt. '-' means
# there is no sufficiently precise use in the current proof text.
LOCATORS = '''
THEORY|S:Cn(T)={σ:T⊢σ}|S:Mod(T)为满足T的结构类|S:本库称完备理论时另要求一致
SUBSTRUCTURE|S:含全部常量、对函数封闭且各关系为B关系在A上的限制|P:存在量词的正向把证人 b 送到 h(b)
EMBEDDING|S:M⊨φ(a⃗)⇔N⊨φ(e(a⃗))|-
VAUGHT|P:原子来自子结构|P:正向由初等性把存在式传入A取证人再传回|P:存在正向用给定证人与归纳假设
DEFINABILITY|P:反向由有限合取的存在式经初等性回到M|S:M⊨φ(b⃗,a⃗)
CONSERVATIVE|S:每个L句σ若T′⊢σ则T⊢σ|P:由完备性取得T∪{¬σ}模型|P:可靠性排除T′⊢σ
FINITE-SAT|P:完备性给Γ⊢⊥|P:有限推导只用某有限Δ|P:可靠性推出Δ无模型
GENERAL-COMPACT|P:极限用有限支撑|-|A:良序枚举最终语言句子
DIAGRAM|P:全部带名句子保证所有公式真值|P:与完整初等图合用紧致性|P:令新常量满足p的各实例
SKOLEM|P:由Tarski–Vaught得N≺M|P:并集含常量且对原函数封闭，取关系限制给子结构|A:在ZFC中良序化M|P:以C启动同一闭包|P:有限元组数及可数并均至多λ
UPWARD|P:其L约化含M的初等副本i[M]|P:由任意集合大小签名的紧致性得模型K|P:应用指定A的精确向下版本
NONSTANDARD|P:用紧致性取模型|-
SKOLEM-PARADOX|P:经典可数完备性给模型|P:向下定理得到可数模型|-
CE|P:反向交错模拟所有输入，将出现停机者输出
PR|P:原始递归以参数和上一步值产生下一步
CODING-MODELS|P:有限配置编码使一步转移及t步模拟原始递归|P:μ搜索首次停机时间
UNIVERSAL|P:通用机读有限程序表并逐步模拟
HALTING|P:令d为D代码|P:可枚举性由通用模拟在观察到停机时接受
REDUCTION|P:先算f(x)，再用B的判定或半判定
RICE|P:所以K≤ₘ该索引集|P:编译程序q_(e,x)(y)|P:所以K≤ₘ该索引集
ARITH|S:以自然数为域|P:加乘可用自然数递归定义|S:0、后继、加法和乘法按通常意义解释
Q|-
PA|S:PA取Q并加入所有归纳实例|S:加入所有归纳实例|S:推理规则沿用经典一阶演算
EFFECTIVE|P:并行枚举有限候选推导及公理出现的枚举阶段|P:证明有限保证每个定理终被列出
CODE|S:固定变量编号及连结词元数|-|P:长度、提取、串接可由有界因子搜索、原始递归素数枚举与乘方实现
REPRESENT|-|P:原始递归计算用有限序列编码
PROOF-PREDICATE|P:逐行验公式、规则和作用域|P:公理叶附固定枚举器的有限计算证书|P:每个固定p,n的真伪由表示定理在Q内处理
CON-FORMULA|S:¬Pr_T(⌜0=S0⌝)|-
DIAG-FUNCTION|P:扫描、替换及再编码均可按原始递归实现|S:自由x替换成数词n̄|P:扫描、替换及再编码均可按原始递归实现
DIAGONAL|P:所以d(k)=⌜G⌝|P:在Q中D(k̄,y)等价于y=d(k)的数词等式
GODEL-SENTENCE|P:把已固定的证明谓词否定后代入对角引理|S:取φ(v)=¬Pr_T(v)
TARSKI|P:若有Tr，将¬Tr代入对角引理|P:Q的定理在ℕ真
GODEL-FIRST|P:于是T同时证明Pr_T与其否定|P:Q核对Prf_T(p̄,⌜G_T⌝)|P:Q逐项可证¬Prf_T
ROSSER|-|P:Q逐个否定q≤n的有限个候选并核对n|P:对p有限次用前驱公理
DERIVABILITY|P:D3以标准Σ₁证明谓词及PA形式化的Σ₁完备性|P:D2在PA中形式化证明拼接和末步蕴含消去
LOB|P:取L↔(□L→A)|P:由D1、D2得
SECOND|P:令A为0=S0|P:Löb推出T⊢A
DECIDABLE-THEORY|P:前者并行找σ或¬σ的证明|P:前者并行找σ或¬σ的证明|P:一致性由每步保留及有限证明得到
ARITH-UNDECIDABLE|P:再用有效完备扩张构造|P:与Rosser定理冲突|P:半判定另由有效证明枚举给出
BOUNDED-RUN|P:一步更新和t次迭代均原始递归|-|P:具体t的h实例可在Q证明|P:标准ℕ满足Q但使存在句为假
CHURCH|P:将(e,x)有效变换为Q₀→∃t h(ē,x̄,t)|P:故停机问题归约到有效性|P:故停机问题归约到有效性|P:由Q推出后件和可靠性得有效|P:枚举有效句则用可靠性与可数完备性及逻辑证明枚举|P:枚举有效句则用可靠性与可数完备性及逻辑证明枚举
COMPUTABLE-REAL|P:每个程序至多确定一个满足此误差的实数|-|P:得注入ℕ
'''.strip()


def content_hash(node):
    return digest({key:node[key] for key in ('statement','hypotheses')})


def proof_links(graph, relation):
    nodes = {n['id']:n for n in graph['nodes']}
    pid = relation.get('proof_id')
    proof = nodes.get(pid)
    if not proof:
        return None
    dest = relation['target']
    if pid == dest or proof.get('proof_for') == dest:
        return {'proof_id':pid,'via':'direct_or_proof_for'}
    for e in graph['relations']:
        if e['type']=='proof_of' and e['source']==pid and e['target']==dest:
            return {'proof_id':pid,'via':'proof_of','proof_of_id':e['id']}
    return None


def make_bindings(graph):
    nodes = {n['id']:n for n in graph['nodes']}
    edges = {e['id']:e for e in graph['relations']}
    audited = read(AUDIT/'strict_dependency_evidence.json')
    by_target = defaultdict(list)
    for r in audited:
        if r['batch']=='V18-MT': by_target[r['target_display']].append(r)
    choices = {}
    for line in LOCATORS.splitlines():
        name, *markers = line.split('|')
        choices['MT-'+name] = markers
    assert choices.keys() == by_target.keys()
    reviews = {e:r['id'] for r in graph['audit_v18_MT']['records'] for e in r['entity_ids']}
    result = dict(schema_version='1.0',baseline_sha256=BASE_SHA,routes={},records=[],legacy_proof_links={})

    def bind(e, marker, review_id, use, historical=False, role=None):
        s,t = nodes[e['source']],nodes[e['target']]
        route_id = step_id = step_text_hash = locator = None
        level = 'pending_step_review' if e['strict_eligible'] else 'non_strict_comparison'
        if marker != '-' and e['strict_eligible']:
            code, text = marker.split(':',1)
            locator = role or {'S':'definition_clause','P':'proof_step','A':'assumed_axiom'}[code]
            if code=='S':
                route_id = t['display_id']+':definition'
                path = ['statement']
                content = t['statement']
            else:
                i = next(i for i,p in enumerate(t['proofs']) if text in p['text'])
                route_id = t['proofs'][i]['route_id']
                path = ['proofs',i,'text']
                content = t['proofs'][i]['text']
            route = result['routes'].setdefault(route_id,dict(target_id=t['id'],content_hash=digest(content),steps={}))
            assert route['target_id']==t['id'] and route['content_hash']==digest(content)
            step_text_hash = digest(text)
            step_id = route_id+':'+step_text_hash[:16]
            assert content.count(text)==1, (route_id,text)
            route['steps'][step_id] = dict(text=text,path=path,offset=content.index(text))
            level = 'written_use_checked'
        result['records'].append(dict(relation_id=e['id'],source_id=s['id'],target_id=t['id'],strict_eligible=e['strict_eligible'],
            pilot_historical_mt=historical,target_statement_hash=content_hash(t),source_version_id=s['id']+'@'+content_hash(s),
            locator_kind=locator,route_id=route_id,step_id=step_id,step_text_hash=step_text_hash,conditions=e['conditions'],
            evidence_refs=e.get('references',[]),review_id=review_id,verification_level=level,actual_use=use))

    for target, rows in by_target.items():
        assert len(rows)==len(choices[target]), (target,len(rows),choices[target])
        for row, marker in zip(rows,choices[target]):
            e = edges[row['id']]
            use = e['reason']
            review_id = reviews[e['id']]
            if row['source_display']=='V14-FOL-satisfaction' and target=='MT-SUBSTRUCTURE': review_id='P0-R15'
            if row['source_display']=='FL-ELEMENTARY' and target=='MT-EMBEDDING': review_id='P0-R14'
            if target in ('MT-SKOLEM','MT-UPWARD'): review_id='P0-R16-edges'
            bind(e,marker,review_id,use,historical=True)
    ring = next(e for e in graph['relations'] if e.get('extension_batch')=='V182-P0')
    for text, use in [('环行列式的列多线性','展开各列'),('环行列式的交替性消去重复索引','消去重复列'),('列置换符号律','固定索引集重组')]:
        bind(ring,'P:'+text,'P0-R03',use)
    for eid in ('mg:89c62976-86cf-5ab7-894e-497eade88eee',ring['id']):
        result['legacy_proof_links'][eid] = proof_links(graph,edges[eid])
    return result


def statement_version(graph, node, claimed_hash):
    if claimed_hash == content_hash(node):
        return node
    entry=graph.get('audit_v216_CO',{}).get('editorial_statement_history',{}).get(node['id'])
    if entry is None and node.get('display_id')=='PR-CS':
        entry=graph.get('audit_v223_BC',{}).get('statement_corrections',{}).get(node['id'])
        assert entry and entry['kind']=='equality_scope_correction', 'unknown equality correction'
    else:
        assert entry and entry['kind']=='editorial_scope_only', 'unknown statement version'
    assert entry['current_sha256']==content_hash(node), 'stale edited statement'
    previous=entry['previous']
    assert previous['hypotheses']==node['hypotheses'], 'edited hypotheses'
    assert claimed_hash==entry['previous_sha256']==content_hash(previous), 'bad historic statement'
    return {**node,**previous}


def validate(graph, evidence):
    nodes={n['id']:n for n in graph['nodes']}
    edges={e['id']:e for e in graph['relations']}
    references={r['id'] for r in graph['references']}
    reviews={r['id']:r for key in ('audit_v182_P0','audit_v18_MT','audit_v183_RN','audit_v184_PID','audit_v190_NUM','audit_v191_TOP','audit_v192_SH','audit_v193_CELL','audit_v194_ATX','audit_v195_DG','audit_v196_GB','audit_v197_DR','audit_v198_DC','audit_v199_CUP','audit_v1910_VB','audit_v1911_EC','audit_v2_CORE','audit_v201_ANALYSIS','audit_v202_PDE','audit_v203_MART','audit_v204_ALG','audit_v205_TC','audit_v206_NI','audit_v207_OC','audit_v208_AN','audit_v209_CW','audit_v210_CT','audit_v211_CB','audit_v212_MU','audit_v213_SL','audit_v214_PT','audit_v215_TF','audit_v216_CO','audit_v217_AR','audit_v218_NS', 'audit_v219_NF','audit_v220_SA','audit_v221_MF','audit_v222_MI','audit_v223_BC','audit_v224_IC','audit_v225_FC','audit_v226_CM','audit_v227_OL','audit_v228_IM') for r in graph.get(key,{}).get('records',[])}
    errors=[]
    for row in evidence['records']:
        eid=row['relation_id']
        try:
            e=edges[eid]; s=nodes[row['source_id']]; t=nodes[row['target_id']]
            history=graph.get('audit_v2_CORE',{}).get('historical_pending_relation_versions',{}).get(eid)
            if history and row.get('step_id') is None and row.get('verification_level')=='pending_step_review':
                assert (history['id'],history['source'],history['target'])==(eid,e['source'],e['target'])
                assert digest(history)==e['relation_revision']['prior_hash'], 'bad historical edge hash'
                e=history
            row_history=next((h[eid] for layer in ('audit_v215_TF','audit_v217_AR','audit_v220_SA','audit_v221_MF','audit_v222_MI','audit_v223_BC')
                              if eid in (h:=graph.get(layer,{}).get('historical_proof_relations',{}))),None)
            if row_history and any(x['digest']==digest(row) for x in row_history['bindings']):
                prior=row_history['previous']
                assert digest(prior)==row_history['previous_sha256']==e['relation_revision']['prior_hash']
                assert all(prior[k]==e[k] for k in ('id','source','target'))
                e=prior
            assert (e['source'],e['target'],e['strict_eligible'],e['conditions'])==(s['id'],t['id'],row['strict_eligible'],row['conditions']), 'relation changed'
            t=statement_version(graph,t,row['target_statement_hash'])
            source_id,sep,source_hash=row['source_version_id'].partition('@')
            assert sep and source_id==s['id'], 'wrong source version ID'
            statement_version(graph,s,source_hash)
            assert set(row['evidence_refs'])<=references and eid in reviews[row['review_id']]['entity_ids'], 'unresolved evidence'
            if row['step_id'] is None:
                assert row['locator_kind'] is row['route_id'] is row['step_text_hash'] is None, 'inconsistent pending location'
                continue
            route=evidence['routes'][row['route_id']]; step=route['steps'][row['step_id']]
            assert route['target_id']==t['id'], 'wrong target'
            value=t
            for key in step['path']: value=value[key]
            if step['path'][0]=='proofs':
                assert t['proofs'][step['path'][1]]['route_id']==row['route_id'], 'wrong proof route'
            assert digest(value)==route['content_hash'], 'stale route text'
            offset=step['offset']
            assert value[offset:offset+len(step['text'])]==step['text'] and digest(step['text'])==row['step_text_hash'], 'stale proof step'
            assert row['locator_kind'] in {'definition_clause','proof_step','assumed_axiom','alternative_route'}, 'unknown locator role'
            if row['locator_kind']=='definition_clause': assert e['type']=='definition_dependency' and step['path']==['statement'], 'invalid definition binding'
            else: assert e['type']=='logical_dependency' and step['path'][0]=='proofs', 'invalid proof binding'
        except (AssertionError, KeyError, IndexError) as exc:
            errors.append({'relation_id':eid,'error':str(exc)})
    for eid, link in evidence['legacy_proof_links'].items():
        if not link or proof_links(graph,edges[eid])!=link: errors.append({'relation_id':eid,'error':'legacy proof link unresolved'})
    return errors


def main():
    parser=argparse.ArgumentParser()
    query=parser.add_mutually_exclusive_group()
    query.add_argument('--relation'); query.add_argument('--route')
    parser.add_argument('--evidence',type=Path,help='Select a read-only evidence sidecar for a query')
    args=parser.parse_args()
    graph=read(ROOT/'data/math_knowledge_graph.json')
    dest=args.evidence or OUT/'route_bindings.json'
    if args.relation or args.route:
        evidence=read(dest)
        result=[r for r in evidence['records'] if (r['relation_id']==args.relation if args.relation else r['route_id']==args.route)]
        routes={rid:evidence['routes'][rid] for rid in dict.fromkeys(r['route_id'] for r in result) if rid is not None}
        print(json.dumps({'records':result,'routes':routes,'validation_errors':validate(graph,evidence)},ensure_ascii=False,indent=2))
    else:
        if args.evidence: parser.error('--evidence requires a relation or route query')
        evidence=make_bindings(graph)
        errors=validate(graph,evidence)
        if errors: raise SystemExit(json.dumps(errors,ensure_ascii=False))
        save(dest,evidence)


if __name__=='__main__': main()
