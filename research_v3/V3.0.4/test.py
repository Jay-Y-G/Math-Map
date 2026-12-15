from generate import *
from tempfile import TemporaryDirectory
from copy import deepcopy
G=read(AUTH); N={n['id']:n for n in G['nodes']}; R0={r['id']:r for r in G['relations']}; old={r['id']:r for r in read(R/'V3.0.2/data/routes.json')}; new=read(H/'data/routes.json'); assert len(new)==len({r['id'] for r in new})==6176; ev=read(P/'audit_v276_FC/evidence_index.json')['by_relation']; counts=collections.Counter()
for q in new:
 e=R0[q['id']]; assert all(q[k]==old[e['id']][k] for k in old[e['id']] if k!='logical_direction');assert q['registered_endpoint_order']==[e['source'],e['target']];assert q['conditions']==e['conditions'];assert q['strict']==e['strict_eligible'];assert q['binding_count']==len(ev.get(e['id'],[]));assert q['movement']=='both';assert q['logical_direction']==('both_under_conditions' if e['type']=='equivalence' else 'source_to_target' if e['strict_eligible'] else 'not_asserted');counts[q['logical_direction']]+=1
assert counts=={'source_to_target':3391,'not_asserted':2773,'both_under_conditions':12}; assert sum(q['binding_count'] for q in new)==2284 and sum(q['evidence_state']=='located' for q in new)==2216 and sum(q['evidence_state']=='strict_unlocated' for q in new)==1175
for e in [dict(next(r for r in G['relations'] if r['type']=='equivalence'),directed=True),dict(next(r for r in G['relations'] if r['strict_eligible']),symmetric=True)]:
 try:direction(e,G['relation_types']);raise AssertionError('invalid direction accepted')
 except ValueError:pass
D=read(H/'data/payload.json');m=read(R/'V3.0.2/data/mapping.json');nr={r['id']:r for r in new}
for i,n in D['nodes'].items():assert n=={k:N[i].get(k) for k in n} and D['entries'][i]==m[i]
for i,r in D['relations'].items():assert {k:r[k] for k in R0[i]}==R0[i] and r['navigation']==nr[i] and r['bindings']==ev.get(i,[])
for k,s in D['samples'].items():
 S=set(s['selected']);internal={i for i,e in R0.items() if {e['source'],e['target']}<=S};incident={i for i,e in R0.items() if S.intersection((e['source'],e['target']))};assert set(s['internal_ids'])==internal and set(s['incident_ids'])==incident;assert set(s['external_ids'])=={v for i in incident for v in [R0[i]['source'],R0[i]['target']]}-S
assert {i for i,r in R0.items() if r['type']=='equivalence'}<=set(D['samples']['direction_fixture']['internal_ids'])
E=read(H/'data/template_examples.json');T=read(H/'data/template_registry.json')
negative=[('order_nested','nonlaminar',{}),('decomposition_vectors','oblique',{}),('decomposition_vectors','projection',{'vector_scale':-1}),('decomposition_vectors','projection',{'vector_scale':float('nan')}),('decomposition_vectors','projection',{'vector_scale':True}),('decomposition_vectors','projection',{'origin':[0,1,2]}),('continuity_profile','smooth',{'x_range':[2,1]}),('continuity_profile','smooth',{'samples':0.5}),('continuity_profile','smooth',{'samples':10001}),('order_dag','powerset',{'orientation':'weird'}),('equivalence_paired','untrusted',{'panel_gap':1}),('continuity_profile','neutral',{}),('order_dag','powerset',{'laminar':True}),('decomposition_vectors','projection',{'extra':1})]
for t,e,p in negative:assert validate_template(t,e,p,E,T)['status']=='fallback',(t,e,p)
for c in read(H/'data/template_cases.json'):
 assert c==validate_template(c.get('requested_template',c['template']),c['example'],c.get('physical',{}),E,T)
assert validate_template('decomposition_vectors','projection',{'vector_scale':1,'origin':[0,0]},E,T)['status']=='candidate_checked_input'
assert validate_template('order_nested','nested',{'padding':1},E,T)['status']=='candidate_checked_input'
assert validate_template('continuity_profile','smooth',{'x_range':[-1,1],'samples':101,'y_scale':1},E,T)['status']=='candidate_checked_input'
for name in ['external_regression','developer_regression']:
 for row in read(H/('data/'+name+'.json')):
  e=row['evidence'];n=N[e['node_id']];assert digest(n['statement'])==e['field_sha256'] and n['statement'][slice(*e['range'])]==e['quote']
assert all(r['classification'] in ('TP','TN') for r in read(H/'data/external_regression.json'))
assert all('confirmed' not in str(r['candidates']) for r in read(H/'data/semantic_scan.json'))
with TemporaryDirectory() as tmp:
 out=Path(tmp)/'data';build(out);assert {p.name:sha(p) for p in out.iterdir()}=={p.name:sha(p) for p in (H/'data').iterdir()}
assert sha(AUTH)==BASE;print('PASS 6176 IDs/endpoints/conditions/evidence, 12 symmetric equivalences, 3391 strict, 2773 no implication; 14 template negative controls; deterministic rebuild; authority unchanged')
