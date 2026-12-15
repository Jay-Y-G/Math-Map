from generate import *
from tempfile import TemporaryDirectory
G=read(P/'data/math_knowledge_graph.json'); N={n['id']:n for n in G['nodes']};R={r['id']:r for r in G['relations']};M=read(HERE/'data/mapping.json');E=read(HERE/'data/entities.json');routes=read(HERE/'data/routes.json');groups=read(HERE/'data/route_groups.json');T={t['id']:t for t in read(HERE/'templates.json')}
assert set(M)==set(N) and len({v['main_entry'] for v in M.values()})==2584
assert sorted(n for e in E.values() for n in e['members'])==sorted(N)
for n,m in M.items():
 assert m['math_id']==n and m['main_entity']=='geo:module:'+N[n]['catalog_memberships'][0]
 assert m['alternates']==['geo:module:'+k for k in N[n]['catalog_memberships'][1:]]
 if m['subject_math_id']:
  assert m['subject_relation_ids']
  for rid in m['subject_relation_ids']:assert (R[rid]['source'],R[rid]['target'],R[rid]['type'])==(n,m['subject_math_id'],'proof_of')
assert sorted(v for vals in groups.values() for v in vals)==sorted(R)
assert {r['id'] for r in routes}==set(R) and len(routes)==len(R)
for r in routes:
 e=R[r['id']];assert (r['source_math_id'],r['target_math_id'],r['type'],r['strict'])==(e['source'],e['target'],e['type'],e['strict_eligible'])
 assert r['source_entry']==M[e['source']]['main_entry'] and r['target_entry']==M[e['target']]['main_entry']
 assert r['movement']=='both' and r['logical_direction']=='source_to_target' and r['joint_premises']=='not_asserted' and r['physical_form']=='unselected'
 assert r['evidence_state']!='located' or r['strict']
assert sum(r['binding_count'] for r in routes)==2284 and sum(r['evidence_state']=='located' for r in routes)==2216 and sum(r['evidence_state']=='strict_unlocated' for r in routes)==1175
I=read(HERE/'data/illustrations.json');assert I['poset']['nested_general_poset_rejected']['status']=='fallback';assert I['unknown_fallback']['status']=='fallback'
assert instantiate(T['decomposition_vectors'],{'family':'decomposition'},['exact_scope','numeric_example'],{})['status']=='fallback'
assert instantiate(T['equivalence_passage'],{'family':'equivalence'},['exact_scope'],{})['status']=='fallback'
assert instantiate(T['order_nested'],{'family':'order'},['finite_display','explicit_order'],{})['status']=='fallback'
assert instantiate(T['continuity_atlas'],{'family':'measure_metric'},['exact_scope'],{})['status']=='fallback'
assert all(t['conditions'] is not None and t['forbidden'] and t['fallback'] and t['loss'] for t in T.values())
with TemporaryDirectory() as t:
 p=Path(t)/'out';build(p);assert {f.name:sha(f) for f in p.iterdir()}=={f.name:sha(f) for f in (HERE/'data').iterdir()}
print('PASS: identity roundtrip 2584, relation roundtrip 6176, D2, grouping, scope/negative controls, deterministic replay')
