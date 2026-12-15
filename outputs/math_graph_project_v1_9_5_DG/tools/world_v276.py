"""V2.7.6 final closure candidate: frozen V275 geometry, read-only evidence, risk queue."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import json,re,sys
from world_v274 import stable, BASE
from historical_route_v271 import RELATION, replay

VERSION='2.7.6-FINAL-CLOSURE'
PARENT_HTML='d1f31bcb4db25a590f8ab1173a55e98ce7abd3f706ac8ca9ea7e8ee0c0ff723e'
OFFICIAL='d94c6800131f391c3332c054a7590009e772ca0082fa0dea79cc08e7fc5a2c63'
DECISION='195dbe2fc056f5ea6e30716609d5fd0a759c6b7dccde940e1acdbc676291e3ec'
QUEUE='30a3bbb6f07a2af95b5490ecf7671faaf6d40938505f07089c29cf09205a377d'
def digest(p):return sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def html_data(p,id):
    return json.loads(re.search(r'<script id="'+re.escape(id)+r'" type="application/json">(.*?)</script>',p.read_text(encoding='utf8'),re.S).group(1))

def verifier(project):
    # The original verifier stays unchanged; only these new callers use it.
    sys.path.insert(0,str(project.parents[1]/'version_storage'))
    from verify_review import canonical_hash,evidence_check
    return canonical_hash,evidence_check

def historical_dispatch(project,graph,record,sidecar):
    """Explicit, exact-hash dispatch for the one authorized retired AR217 record.
    Never returns a current strict edge or modifies the active authority.
    Other records are not accepted by this deliberately narrow entry point.
    """
    canonical_hash,evidence_check=verifier(project)
    prior=graph['audit_v248_MS']['historical_proof_relations'][RELATION]
    current=next(e for e in graph['relations'] if e['id']==RELATION)
    if record['relation_id']!=RELATION or canonical_hash(record) not in {r['digest'] for r in prior['bindings']}:
        raise ValueError('not the exact registered retired AR217 binding')
    assert canonical_hash(prior['previous'])==prior['previous_sha256']==current['relation_revision']['prior_hash']
    assert all(prior['previous'][k]==current[k] for k in ('id','source','target'))
    assert current['strict_eligible'] is False and prior['previous']['strict_eligible'] is True
    isolated={**graph,'relations':[prior['previous'] if e['id']==RELATION else e for e in graph['relations']]}
    assert evidence_check(isolated,{'AR217-retired':{**sidecar,'records':[record]}},{RELATION})==1
    return dict(relation_id=RELATION,record_sha256=canonical_hash(record),historical_matched=True,active_strict=False,scope='isolated historical only; no active binding')

def evidence(project,graph,official):
    assert digest(official)==OFFICIAL
    edges={r['id']:r for r in graph['relations']}
    canonical_hash,evidence_check=verifier(project)
    frozen=set((project/'audit_v266_KI/located_ids.txt').read_text(encoding='utf8').splitlines())
    assert len(frozen)==2216 and all(edges[i]['strict_eligible'] for i in frozen)
    published=html_data(official,'p0-routes')
    pubs=[r for r in published['records'] if r.get('step_id') and r['strict_eligible'] and edges[r['relation_id']]['strict_eligible']]
    assert len({r['relation_id'] for r in pubs})==2173
    raw_sources=defaultdict(list); source_hashes={}
    for path in sorted(project.glob('audit_*/route_bindings.json')):
        rel=path.relative_to(project).as_posix(); book=read(path)
        for row in book['records']:
            raw_sources[canonical_hash(row)].append(rel)
        source_hashes[rel]=digest(path)
    index=defaultdict(list); groups={}
    def add(book,rows,source):
        for r in rows:
            i=r['relation_id'];e=edges[i];route=book['routes'][r['route_id']];step=route['steps'][r['step_id']]
            assert e['strict_eligible'] and i in frozen and (r['source_id'],r['target_id'],r['conditions'])==(e['source'],e['target'],e['conditions'])
            assert route['target_id']==e['target'] and canonical_hash(step['text'])==r['step_text_hash']
            origins=raw_sources[canonical_hash(r)];assert origins
            index[i].append(dict(record=r,step=step,route_content_hash=route['content_hash'],source=source,original_paths=origins))
    add(published,pubs,'published_active_html')
    groups['published_active_html']=dict(records=len(pubs),relations=len(index),sha256=OFFICIAL)
    for layer,count in [('audit_v264_FG',29),('audit_v265_WS',14)]:
        path=project/layer/'route_bindings.json';book=read(path);rows=book['records'];ids={r['relation_id'] for r in rows}
        assert len(ids)==len(rows)==count and not ids.intersection(index)
        assert evidence_check(graph,{layer:book},ids)==count
        add(book,rows,layer);groups[layer]=dict(records=len(rows),relations=len(ids),sha256=digest(path))
    assert set(index)==frozen and RELATION not in index
    return dict(scope='current strict relation step locators only; existing verified bindings, no new evidence; nonstrict excluded',groups=groups,original_source_sha256=source_hashes,by_relation=dict(sorted(index.items())),located_strict=len(index),unlocated_strict=sum(r['strict_eligible'] for r in edges.values())-len(index),strict_total=sum(r['strict_eligible'] for r in edges.values()),total_relations=len(edges))

def risk_queue(project,graph,ev):
    path=project/'audit_v273_CG/V2_FINAL_QUEUE.json';assert digest(path)==QUEUE;q=read(path);nodes={r['id']:r for r in graph['nodes']};edges={r['id']:r for r in graph['relations']}
    rows=[]
    def add(group,key,level,category,reason,original,extra=None):
        rows.append(dict(group=group,key=key,priority=level,category=category,reason=reason,original=original,details=extra or {}))
    def material(n):return [dict(route_id=p.get('route_id'),has_text=True) for p in n.get('proofs',[]) if isinstance(p.get('text'),str) and p['text'].strip()]
    for r in q['missing_step_strict']:
        e=edges[r['id']];n=nodes[e['target']];assert e['strict_eligible'] and r['id'] not in ev['by_relation'] and (r['source'],r['target'],r['status'])==(e['source'],e['target'],e.get('verification_status'))
        m=material(n); st=n.get('proof_completeness');
        if st in ('written_proof_reviewed','written_proof_with_cited_technical_premise') and m:
            priority,cat,reason='P1','written_material_unlocated','目标已有书面材料；需逐关系核查实际调用与条件，不自动绑定。'
        elif m:
            priority,cat,reason='P1','outline_material_unlocated','目标有证明文本或纲要；文本存在不保证该边已使用。'
        else:
            priority,cat,reason='P1','no_target_proof_text','目标无证明正文；需审查前提、定义依赖或来源，不自动判数学错误。'
        add('missing_step_strict',r['id'],priority,cat,reason,r,dict(target_status=st,target_alias=n['display_id'],target_material=m,relation_type=e['type'],references=e.get('references',[]),conditions=e.get('conditions',[])))
    for r in q['proof_queue']:
        n=nodes[r['id']];assert r['status']==n.get('proof_completeness');st=r['status']
        if st in ('written_proof_with_cited_technical_premise','source_supported_external_theorem','external_reference_only'):
            cat='external_technical_premise';reason='原状态允许外部前提/引用；核查适用条件与引用，不声称闭合。';priority='P2'
        elif st in ('sketch_only','source_supported_proof_outline'):
            cat='proof_outline_review';reason='已有纲要状态；复核实际步骤与适用范围，非错误计数。';priority='P1'
        else:
            cat='proof_not_supplied';reason='未提供证明；未来按范围审批，非错误计数。';priority='P1'
        add('proof_queue',r['id'],priority,cat,reason,r,dict(material=material(n),statement_status=n.get('statement_status'),references=n.get('references',[])))
    for r in q['registered_unresolved_references']:
        key=f"reference:{r['paragraph']}:{r['kind']}"
        missing=r['kind']=='missing_reference'
        add('references',key,'P1' if missing else 'P2','unresolved_specific_reference' if missing else 'external_navigation_reference','F-20 原编号未解析；不得猜测或补边。' if missing else '外部/条件提示原记录待核，不是已验证数学引用。',r)
    for r in q['current_issues']:
        status=[dict(id=i,statement_status=nodes[i].get('statement_status'),proof_completeness=nodes[i].get('proof_completeness')) for i in r.get('affected_nodes',[])]
        unresolved=any(x['statement_status'] in ('title_only',None) for x in status) or r['id']=='AN:A04'
        # Original issue resolution is not an independent proof of closure.
        add('current_issues',r['id'],'P1' if unresolved else 'P2','historical_issue_unresolved_scope' if unresolved else 'historical_issue_review','保留原问题、处置与节点状态；'+('存在未展开条目或未解析编号，需定点复核。' if unresolved else '已有处置记录，未在本轮逐条重新证明；不得认定全闭合。'),r,dict(affected_status=status))
    for r in q['extension_gaps']:
        st=r['status'];cat='future_expansion' if st in ('deferred','not_covered','partially_covered') else 'accepted_scope_boundary' if st=='restricted_version' else 'proof_coverage_boundary'
        add('extension_gaps','gap:'+r['extension_batch']+':'+r['topic'],'P3',cat,'现行来源声明的覆盖边界；仅保留，不自动扩充。',r)
    add('dirichlet',q['dirichlet']['id'],'P2','user_deferred_provenance','用户已延期，保留锚点与原接受条件；不合并同名判别。',q['dirichlet'])
    add('history',RELATION,'P2','historical_dispatch_limited','已知旧通用验证器分派局限；仅新增独立精确哈希分派，不重写旧验证器。',q['AR_MASCHKE'])
    coverage=read(project/'audit_v266_KI/coverage_disposition.json')
    for r in coverage['tasks']:
        if r['id']==q['dirichlet']['id']:continue
        add('coverage_disposition',r['id'],'P3' if r['tier'] in ('B','C') else 'P2','future_expansion' if r['tier'] in ('B','C') and r['disposition']=='retained_unapproved' else 'scope_disposition','保留已登记范围/处置，未经批准不扩展数学。',r)
    for key,reason in [('EXTERNAL_V273','未取得V273独立外审原件；候审记录不等于原件。'),('GIT_EDGE','正式Git封存及锁定Edge/Windows须回原仓库复验。'),('FILE_NAV','真实file://导航须按实际环境复验。'),('GEOGRAPHY_SELECTION','正式分类、面积、陆水、中心、海岸、自然地理语义由用户决策。'),('GROWTH_TEXT_SEMANTICS_STRICT','V273空文本/非严格模拟不足以检验新增非空数学文本、共享语义、严格关系后的稳定性；独立未来任务。'),('RADIAL_GAPS','径向栅格留白，模块点锚非领土，节点无独立世界坐标；视觉范围须确认。')]:
        add('engineering',key,'P0' if key in ('GEOGRAPHY_SELECTION','GIT_EDGE') else 'P2','release_gate' if key in ('GEOGRAPHY_SELECTION','GIT_EDGE') else 'engineering_visual',reason,{})
    assert len({(r['group'],r['key']) for r in rows})==len(rows)
    return dict(version=VERSION,source_sha256=QUEUE,authority_sha256=BASE,priority_policy={'P0':'正式发布/进入V3的待满足治理门槛；非数学错误','P1':'定点证据或内容复核优先，不等于已发现数学错误','P2':'来源、外部前提、历史或工程范围待确认','P3':'已有范围边界或未获批扩张'},confirmed_new_math_blockers=[],scope='limited census and provenance checks; not exhaustive mathematical validation; groups may overlap; stable original rows retained',counts=dict(Counter(r['group'] for r in rows)),category_counts=dict(Counter(r['category'] for r in rows)),priority_counts=dict(Counter(r['priority'] for r in rows)),rows=rows)

def discrepancy(data):
    result={}
    for level,rows in data['all_pairs'].items():
        gaps={};zero={}
        for key,all_ids in rows.items():
            a,b=key.split('|');
            if a==b:continue
            measured=data['pairs'][level].get(key,{}).get('links',[]);assert set(measured)<=set(all_ids)
            diff=sorted(set(all_ids)-set(measured))
            if diff:gaps[key]=diff
            if not measured and all_ids:zero[key]=all_ids
        result[level]=dict(diff_ids_by_pair=gaps,zero_measured_pairs=zero,difference_count=sum(map(len,gaps.values())),zero_measured_count=len(zero),zero_measured_relations=sum(map(len,zero.values())))
    assert result['module']['difference_count']==84 and result['domain']['difference_count']==18 and result['continent']['difference_count']==16
    assert result['module']['zero_measured_count']==20 and result['module']['zero_measured_relations']==40
    return result

def build(project,out,official=None):
    authority=project/'data/math_knowledge_graph.json'; assert digest(authority)==BASE;graph=read(authority)
    parent=project/'audit_v275_SD/world_experiment.html';assert digest(parent)==PARENT_HTML
    decision=project/'audit_v275_SD/decision_data.json';assert digest(decision)==DECISION
    data=html_data(parent,'payload');assert data['decision275']==read(decision)
    official=official or project/'audit_v275_SD/math_graph_latest.html'
    ev=evidence(project,graph,official);q=risk_queue(project,graph,ev);d=discrepancy(data)
    sidecar=read(project/'audit_v217_AR/route_bindings.json');record,=[r for r in sidecar['records'] if r['relation_id']==RELATION];history=historical_dispatch(project,graph,record,sidecar)
    legacy=replay(project,authority);assert legacy==read(project/'audit_v271_SM/history_replay.json')
    # Preserve every parent payload field unchanged; append only two read-only views.
    data['evidence276']=ev;data['closure276']={'version':VERSION,'discrepancy_counts':{k:{n:v for n,v in row.items() if not isinstance(v,dict)} for k,row in d.items()},'risk_counts':q['counts'],'priority_counts':q['priority_counts']}
    out.mkdir(exist_ok=True,parents=True)
    template=Path(__file__).with_suffix('.html.in').read_text(encoding='utf8');assert template.count('__PAYLOAD__')==1
    (out/'world_experiment.html').write_text(template.replace('__PAYLOAD__',stable(data).decode().rstrip().replace('</','<\\/')),encoding='utf8',newline='\n')
    for name,x in [('evidence_index.json',ev),('RISK_QUEUE.json',q),('D1_DISCREPANCIES.json',d),('historical_dispatch.json',history)]: (out/name).write_bytes(stable(x))
    (out/'decision_data.json').write_bytes(decision.read_bytes())
    assert digest(authority)==BASE
    return data
if __name__=='__main__':
    p=ArgumentParser();p.add_argument('project',type=Path);p.add_argument('out',type=Path);p.add_argument('--official',type=Path);a=p.parse_args();build(a.project.resolve(),a.out,a.official)
