"""Read-only D3 projection and conservative semantic/template research. No graph mutation."""
import argparse, collections, hashlib, json, math, re, copy
from pathlib import Path
H=Path(__file__).resolve().parent; ROOT=H.parents[1]; R=H.parent; P=ROOT/'outputs/math_graph_project_v1_9_5_DG'; AUTH=P/'data/math_knowledge_graph.json'; BASE='9d9ecd500d7d8bd163966db194e681c061a532355f2040ee2df554690256f936'
def read(p):return json.loads(p.read_text(encoding='utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf8')
def digest(x):return hashlib.sha256(x.encode()).hexdigest()
def direction(e,types):
    t=e['type']; strict=e['strict_eligible']; sym=e.get('symmetric'); directed=e.get('directed')
    if t=='equivalence':
        if sym is False or directed is True or strict:raise ValueError('contradictory equivalence metadata')
        logic='both_under_conditions'; symmetry='symmetric'; meaning='条件等价；不创建反向strict'
    elif strict:
        if t not in ('logical_dependency','definition_dependency') or sym is True or directed is False:raise ValueError('contradictory strict metadata')
        logic='source_to_target';symmetry='not_asserted';meaning='指定证明或定义依赖方向，不是单独充分性'
    else:
        logic='not_asserted';symmetry='symmetric' if sym is True else 'not_asserted';meaning='登记关系类型，不解释成逻辑推论'
    return {'registered_endpoint_order':[e['source'],e['target']], 'registered_type_direction':types[t]['direction'], 'raw_symmetric':sym,'raw_directed':directed,'logical_direction':logic,'mathematical_symmetry':symmetry,'movement':'both','direction_meaning':meaning}
# Restricted role-aware patterns: never convert into confirmed semantics without reviewed evidence.
# Positive patterns are matched only in statement, not title/proof/hypotheses; explicit blockers are conservative.
PATTERNS={
 'continuity':(r'连续(?:于|映射|函数|的函数|性)|一致连续|ε.{0,25}δ',r'连续统|测度从|从下连续|从上连续'),
 'equivalence':(r'当且仅当|等价|同构|⇔',r'不必满射|不(?:一定|自动|能)等价|不能把.{0,40}等价|不推出.{0,20}等价'),
 'completeness':(r'(?:空间|范数|度量).{0,18}(?:是|为|则).{0,8}完备|完备(?:度量|赋范)空间的定义|每个.{0,20}Cauchy.{0,20}收敛',r'缺完备|不完备|测度空间完备|Banach.{0,80}则sup|X Banach'),
 'topological_compactness':(r'开覆盖.{0,25}有限子覆盖|紧致空间|紧空间',r'算子.{0,20}紧|紧当且仅当|逻辑|序列紧致'),
 'product':(r'直积|⊗|联合.{0,20}乘积|乘积测度',r'不等于边缘积|矩形支撑并不|矩形.{0,25}不独立'),
 'density':(r'稠密|cl\s*A\s*=\s*X',r'概率密度|密度函数'),
 'dimension':(r'dim\s*|维数|rank\s*L',r'不一定有限维'),
 'limit':(r'收敛|趋于|→0|极限',r'^$'),
 'duality':(r'双对偶|对偶|V\*\*',r'^$'),
 'decomposition':(r'直和|分解|正交投影|SVD',r'不(?:一定|能|可)分解'),
 'order':(r'偏序|全序|包含|⊆|⊂',r'^$'),
 'differentiability':(r'可微|Fréchet|可导',r'不推出可微|不可微|不能推出.{0,12}求导'),
 'invariance':(r'不变量|保持|相似.{0,30}特征',r'^$'),
 'recursion':(r'递归|递推|迭代',r'^$'),
 'stability':(r'稳定',r'不足以|不能判|不能决定'),
 'quotient':(r'商群|商集|商空间|正规子群|V/ker',r'^$')}
def candidate(statement,family):
    if not isinstance(statement,str) or not statement.strip():return 'unknown_missing_statement'
    if family not in PATTERNS:return 'abstain_unimplemented_family'
    pat,block=PATTERNS[family]
    if re.search(block,statement,re.I):return 'abstain_role_or_polarity'
    return 'candidate_needs_review' if re.search(pat,statement,re.I) else 'abstain_no_supported_pattern'
# Explicit reviewed dispositions of external findings, not unseen test labels; exact source evidence accompanies each.
EXTERNAL=[('ST-CONTINUUM','continuity',False,'cardinal_not_mapping','连续统是基数'),('K-6F2FB07B1D','equivalence',False,'negated_counterexample','无限群单射不必满射'),('FA-NONCOMPLETEUBP','completeness',False,'counterexample','c00缺完备性'),('FA-UBP','completeness',False,'assumption','Banach空间是前提'),('K-A5F8528B5E','completeness',False,'different_object','测度完备非度量完备'),('FA-DIAGCOMPACT','topological_compactness',False,'different_object','算子紧性'),('PR-RECTANGLE','product',False,'negated_counterexample','矩形支撑不推出独立'),('K-194CA9C565','density',True,'definition','拓扑闭包'),('PR-FACTOR','product',True,'conditional_equivalence','联合分布等于边缘乘积；密度等式a.e.'),('GT-LAPKERNEL','dimension',True,'conclusion','简单无向图，核维数等于分量数'),('HA-FEJERCONV','limit',True,'conditional_conclusion','Lp 1≤p<∞；连续周期时一致'),('K-1CB656A22A','duality',True,'construction','双对偶典范单射；有限维同构'),('K-8B61291FB2','decomposition',True,'conclusion','不同特征值的特征空间直和'),('K-3A7F4EE9C6','equivalence',True,'conditional_equivalence','同一域有界函数，一致收敛等价sup范数收敛')]
def evidence(n):
    s=n['statement'];return {'node_id':n['id'],'display_id':n['display_id'],'field':'statement','range':[0,len(s)],'quote':s,'field_sha256':digest(s),'hypotheses':n['hypotheses'],'scope':n.get('scope')}
def validate_template(tid,example,physical,examples,templates):
    """An example ID resolves to a frozen checked input, never arbitrary flags or user-supplied scope.
    Unsupported templates safely abstain; parameters are display-only, not math claims."""
    t=templates[tid]; e=examples.get(example)
    def fail(reason):return {'status':'fallback','template':'neutral_text','reason':reason,'requested_template':tid,'example':example}
    if not e or tid not in e['allowed_templates'] or not e.get('scope') or not e.get('evidence'):return fail('no verified scoped input for template')
    if not isinstance(physical,dict) or set(physical)-set(t['parameters']):return fail('unknown parameter')
    for k,v in physical.items():
        if k in ('orientation','path_style','palette','texture'):
            if v not in {'orientation':['horizontal','vertical'],'path_style':['solid','dashed'],'palette':['neutral','forest'],'texture':['none','dots']}[k]:return fail('invalid enum '+k)
        elif k in ('origin','x_range','plot_x','plot_y'):
            if not isinstance(v,list) or len(v)!=2 or any(type(w) not in (float,int) or not math.isfinite(w) or abs(w)>1e6 for w in v):return fail('invalid pair '+k)
            if k!='origin' and v[0]>=v[1]:return fail('invalid interval '+k)
        else:
            if type(v) not in (float,int) or not math.isfinite(v) or not 0<v<=1e6:return fail('invalid positive value '+k)
            if k in ('samples','sampling','capacity','max_frames','row_limit') and (type(v)!=int or v>10000):return fail('invalid count '+k)
    if tid=='order_dag' or tid=='order_nested':
        sets=[set(x) for x in e['sets']]; assert len({frozenset(x) for x in sets})==len(sets)
        if tid=='order_nested' and any(a&b and not(a<=b or b<=a) for a in sets for b in sets):return fail('nonlaminar family')
    if tid=='decomposition_vectors':
        x,p,q=e['vectors'];assert len(x)==len(p)==len(q)==2 and all(a==b+c for a,b,c in zip(x,p,q))
        if sum(a*b for a,b in zip(p,q))!=0:return fail('nonorthogonal sample')
    return {'status':'candidate_checked_input','template':tid,'example':example,'scope':e['scope'],'evidence':e['evidence'],'physical':physical,'cross_rule_comparison':False}
def build(out):
    out.mkdir(parents=True,exist_ok=False);assert sha(AUTH)==BASE;g=read(AUTH);nodes={n['id']:n for n in g['nodes']}; bydisplay={n['display_id']:n for n in nodes.values()}; rel={e['id']:e for e in g['relations']}; prev=read(R/'V3.0.2/data/routes.json'); d2=read(P/'audit_v276_FC/evidence_index.json')['by_relation']; routes=[]
    for r in prev:
        e=rel[r['id']];assert [r['source_math_id'],r['target_math_id']]==[e['source'],e['target']]
        routes.append({**r,**direction(e,g['relation_types'])})
    route={r['id']:r for r in routes}; dump(out/'routes.json',routes)
    # All nodes scanned, all supported patterns may abstain. Confirmed only individually curated with exact evidence.
    audit=[]; counts=collections.Counter(); catalog=read(R/'V3.0.1/catalog.json'); families=sorted(PATTERNS)
    for n in sorted(nodes.values(),key=lambda v:v['id']):
        cand={f:candidate(n['statement'],f) for f in families};counts.update(cand.values()); positives=[f for f,v in cand.items() if v=='candidate_needs_review']; audit.append({'node_id':n['id'],'candidates':positives,'blocked':{f:v for f,v in cand.items() if v.startswith('abstain_role')},'missing':not bool(n['statement'])})
    rows=[];conf=collections.Counter()
    for d,f,t,role,note in EXTERNAL:
        n=bydisplay[d]; pred=candidate(n['statement'],f);c=('TP' if t else 'FP') if pred=='candidate_needs_review' else ('FN' if t else 'TN');conf[c]+=1
        rows.append({'family':f,'expected':t,'role':role,'disposition':note,'evidence':evidence(n),'prediction':pred,'classification':c,'evaluation':'external report exposed regression, not independent holdout'})
    old=read(R/'V3.0.1/holdout.json');oldrows=[];oldconf=collections.Counter()
    for r in old:
        n=bydisplay[r['id']];f=r['family'];t=r['expected'];p=candidate(n['statement'],f);c=('TP' if t else 'FP') if p=='candidate_needs_review' else ('FN' if t else 'TN');oldconf[c]+=1;oldrows.append({**r,'prediction':p,'classification':c,'evidence':evidence(n)})
    # Preserve all prior evidence, add scoped dispositions. Correct old overly combined IFT claim in this derived layer only.
    oldinst=read(R/'V3.0.1/data/instances.json');inst=[]
    for i in oldinst:
        n=nodes[i['node_id']]; ev=i['evidence'];lo,hi=ev['range'];assert digest(n[ev['field']])==ev['field_sha256'] and n[ev['field']][lo:hi]==ev['quote']
        if i['family']=='singularity' and i['display_id']=='K-3162013EEC':i={**i,'role':'regularity_boundary_not_occurrence','scope':'原逆函数定理的Df可逆条件；隐函数定理须另取方程F、光滑性及D_yF可逆等自身条件，不共享假设','caution':'正则性前提不表示奇异点实际存在'}
        inst.append(i)
    templates={t['id']:{**t,'implemented_fallback':'neutral_text','validator':'frozen scoped input + typed numeric range; unsupported input abstains'} for t in read(R/'V3.0.2/templates.json')+read(R/'V3.0.3/local_templates.json')}
    examples={
     'powerset':{'scope':'P({a,b}) inclusion, finite teaching example','sets':[[],['a'],['b'],['a','b']],'allowed_templates':['order_dag','order_nested'],'evidence':'Enumerate all four subsets; inclusion computed from set contents, not keyword.'},
     'nonlaminar':{'scope':'finite subsets of {a,b,c}','sets':[['a','b'],['b','c']],'allowed_templates':['order_dag','order_nested'],'evidence':'Intersection {b} nonempty, neither contains other.'},
     'nested':{'scope':'finite chain of subsets','sets':[[],['a'],['a','b']],'allowed_templates':['order_nested','order_dag'],'evidence':'Direct subset comparisons.'},
     'projection':{'scope':'R² Euclidean inner product, U=x-axis','vectors':[[3,2],[3,0],[0,2]],'allowed_templates':['decomposition_vectors','decomposition_rooms'],'evidence':'x=p+q; dot(p,q)=0; source '+bydisplay['K-652A6FA381']['id']},
     'oblique':{'scope':'R² nonorthogonal decomposition','vectors':[[3,2],[2,0],[1,2]],'allowed_templates':['decomposition_vectors','decomposition_rooms'],'evidence':'dot(p,q)=2; nonorthogonal negative.'},
     'smooth':{'scope':'f(x)=x|x|, x∈[-1,1], real coordinate; global C1 not C2','allowed_templates':['continuity_profile','continuity_atlas'],'evidence':'x≥0: x²; x<0: −x²; f′=2|x|, derivative at zero of f′ fails.'},
     'equiv':{'scope':'linear T:V→W, V/ker T ≅ im T; not identity','allowed_templates':['equivalence_paired','equivalence_passage'],'evidence':evidence(bydisplay['K-4A53BB639C'])},
     'fourier':{'scope':'L=π, κ=1, t=.2, initial sin x+.5sin2x, homogeneous Dirichlet','allowed_templates':['fourier_modal_profile','decomposition_rooms'],'evidence':'u=e^(−t)sin x+.5e^(−4t)sin2x solves heat equation and zero endpoints; finite modes only.'},
     'neutral':{'scope':'no mathematical claim beyond source text','allowed_templates':['neutral_text'],'evidence':'neutral source text display; no extra assertion'}}
    cases=[]
    for k,e in examples.items():
        for t in e['allowed_templates']:cases.append(validate_template(t,k,{},examples,templates))
    # Test actual UI payload with both equivalence endpoints selected (separate direction-only fixture, not additional authority).
    payload=read(R/'V3.0.3/data/payload.json'); eq=[e for e in rel.values() if e['type']=='equivalence']; ids=sorted({x for e in eq for x in (e['source'],e['target'])});M=read(R/'V3.0.2/data/mapping.json');E=read(R/'V3.0.2/data/entities.json');grou=collections.defaultdict(list)
    for i in ids:grou[M[i]['main_entity']].append(i)
    ents=[];pos={}
    for j,(eid,ns) in enumerate(sorted(grou.items())):
        x=35+j%4*240;y=35+j//4*145;w=220;h=max(110,55+math.ceil(len(ns)/3)*26);ents.append({'id':eid,'name':E[eid]['name'],'nodes':ns,'x':x,'y':y,'w':w,'h':h,'capacity':max(12,len(ns))})
        for k,i in enumerate(ns):pos[i]={'x':x+35+k%3*70,'y':y+50+k//3*26,'entity':eid,'entry':M[i]['main_entry']}
    incident=[e for e in rel.values() if e['source'] in ids or e['target'] in ids]; internal=[e for e in incident if e['source'] in ids and e['target'] in ids]; external=sorted({i for e in incident for i in (e['source'],e['target'])}-set(ids))
    fields=['id','display_id','name','statement','hypotheses','scope','statement_status','proofs','proof_completeness','review_status','references','domains','catalog_memberships']
    for i in ids+external:payload['nodes'][i]={k:nodes[i].get(k) for k in fields};payload['entries'][i]=M[i]
    for e in incident:payload['relations'][e['id']]={**e,'navigation':route[e['id']],'bindings':d2.get(e['id'],[])}
    for rid in payload['relations']:payload['relations'][rid]['navigation']=route[rid]
    payload['samples']['direction_fixture']={'label':'D3 双端回归（全部12条等价）','boundary':'隔离测试区域；所有等价端点选中；非正式布局','selected':ids,'entities':ents,'positions':pos,'internal_ids':[e['id'] for e in internal],'incident_ids':[e['id'] for e in incident],'external_ids':external,'templates':['neutral_text']}
    payload['stats']['direction_fixture']={'selected':len(ids),'internal':len(internal),'internal_strict':sum(e['strict_eligible'] for e in internal),'incident':len(incident),'outside_endpoints':len(external),'outside_relation_count':len(rel)-len(incident),'excluded_nodes':len(nodes)-len(ids)}
    # Fix rendering and detail labels; old historical HTML unchanged.
    src=(R/'V3.0.3/template.html').read_text();src=src.replace('V3.0.3','V3.0.4').replace('orient="auto"><path d="M0 0 L6 3 L0 6Z" fill="#8e8271"','orient="auto-start-reverse"><path d="M0 0 L6 3 L0 6Z" fill="#8e8271"')
    src=src.replace("'marker-end':r.strict_eligible?'url(#arrow)':'url(#arrow2)',", "'data-logic':r.navigation.logical_direction,")
    src=src.replace("line.style.pointerEvents='stroke';", "if(r.navigation.logical_direction==='source_to_target')line.setAttribute('marker-end','url(#arrow)');if(r.navigation.logical_direction==='both_under_conditions'){line.setAttribute('marker-start','url(#arrow2)');line.setAttribute('marker-end','url(#arrow2)')}line.style.pointerEvents='stroke';")
    src=src.replace('方向 source→target；漫游双向；证据状态 ${r.navigation.evidence_state}', '登记顺序 source / target；数学方向 ${r.navigation.logical_direction===\'both_under_conditions\'?\'条件双向等价 ↔\':r.navigation.logical_direction===\'source_to_target\'?\'单向依赖 →（非单独充分）\':\'未登记逻辑蕴含方向\'}；漫游双向；证据状态 ${r.navigation.evidence_state}')
    src=src.replace('${D.nodes[r.source].name} → ${D.nodes[r.target].name}', "${D.nodes[r.source].name} ${r.navigation.logical_direction==='both_under_conditions'?'↔':r.navigation.logical_direction==='source_to_target'?'→':'—'} ${D.nodes[r.target].name}")
    src=src.replace('非严格关系</span>', '非严格关系（无蕴含箭头；条件等价↔）</span>')
    src=src.replace('seg(70,160,310,160);seg(310,160,310,60,true);seg(70,160,310,60);text(315,60', 'seg(70,160,220,160);seg(220,160,220,60,true);seg(70,160,220,60);text(225,60').replace("text(200,150,'P_Ux=(3,0)');text(315,110,'残差 (0,2)');", "text(110,150,'P_Ux=(3,0)');text(225,110,'残差 (0,2)');text(475,158,'x');text(75,16,'y');text(340,28,'同尺度 50 px/单位');")
    assert '方向 source→target' not in src and "'data-logic'" in src
    (out/'template.html').write_text(src); dump(out/'payload.json',payload); js=json.dumps(payload,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c').replace('\u2028','\\u2028').replace('\u2029','\\u2029')
    (out/'all.html').write_text(src.replace('__PAYLOAD__',js).replace('__INITIAL__',json.dumps('smoothness')),encoding='utf8')
    for k,v in [('semantic_scan',audit),('external_regression',rows),('developer_regression',oldrows),('instances',inst),('template_registry',templates),('template_examples',examples),('template_cases',cases)]:dump(out/(k+'.json'),v)
    summary={'authority_sha256':sha(AUTH),'directions':dict(collections.Counter(r['logical_direction'] for r in routes)),'equivalence_count':len(eq),'strict':sum(r['strict'] for r in routes),'located':sum(r['evidence_state']=='located' for r in routes),'bindings':sum(r['binding_count'] for r in routes),'unlocated':sum(r['evidence_state']=='strict_unlocated' for r in routes),'scanned_nodes':len(nodes),'implemented_pattern_families':len(families),'scan_pair_counts':dict(counts),'external_exposed_regression':dict(conf),'developer_exposed_regression':dict(oldconf),'new_manual_dispositions':len(rows),'old_instances':len(inst),'template_cases':dict(collections.Counter(c['status'] for c in cases)),'note':'patterns only nominate candidates; external report examples were seen before design. No independent holdout or automatic confirmed labels.'};dump(out/'summary.json',summary);print(json.dumps(summary,ensure_ascii=False));assert sha(AUTH)==BASE
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);build(p.parse_args().out)
