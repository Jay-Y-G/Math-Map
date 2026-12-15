"""V3.0.2 neutral entities and candidate templates, no global layout choice."""
import json,hashlib,argparse,collections
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];P=ROOT/'outputs/math_graph_project_v1_9_5_DG';PREV=HERE.parent/'V3.0.1'
BASE='9d9ecd500d7d8bd163966db194e681c061a532355f2040ee2df554690256f936'
def read(p):return json.loads(p.read_text(encoding='utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,d):p.write_text(json.dumps(d,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf8')
def instantiate(template,instance,flags,physical):
 """Only declared flags supplied by a reviewed local example; never infer from words or location."""
 if template['family']!='any' and template['family']!=instance.get('family'):return {'status':'fallback','template':'neutral_text','reason':'family mismatch'}
 missing=set(template['conditions'])-set(flags)
 if missing:return {'status':'fallback','template':'neutral_text','reason':'missing '+','.join(sorted(missing))}
 if set(physical)-set(template['parameters']):raise ValueError('unknown physical parameter')
 return {'status':'candidate','template':template['id'],'mathematical_ref':instance.get('id'),'local_scope':instance.get('scope'),'physical':physical,'physical_comparison_across_rules':False,'legend':template['preserves']+'；'+template['loss']}
def build(out):
 out.mkdir(parents=True,exist_ok=False);a=P/'data/math_knowledge_graph.json';assert sha(a)==BASE
 g=read(a);n={x['id']:x for x in g['nodes']};r=g['relations'];mods={x['id']:x for x in g['catalog']['modules']};evp=P/'audit_v276_FC/evidence_index.json';ev=read(evp);d1p=P/'audit_v276_FC/D1_DISCREPANCIES.json';d1=read(d1p)
 proof=collections.defaultdict(list)
 for e in r:
  if e['type']=='proof_of':proof[e['source']].append(e['target'])
 entities={f'geo:module:{k}':{'id':f'geo:module:{k}','module':k,'name':m['name'],'domain':m['parent_domain'],'role':'neutral_shared_building','members':[],'alternate_entries':[]} for k,m in mods.items()}
 mapping={}
 for id,x in sorted(n.items()):
  members=x['catalog_memberships'];assert members
  # deterministic explicit primary membership, not area/size selection; alternate memberships kept.
  primary=members[0];entry=f'entry:{id}'
  targets=sorted(set(proof[id]));owner=None
  if len(targets)==1 and targets[0]!=id and n[targets[0]]['catalog_memberships'][0]==primary:owner=targets[0]
  rec={'math_id':id,'display_id':x['display_id'],'main_entity':'geo:module:'+primary,'main_entry':entry,'alternates':['geo:module:'+m for m in members[1:]],'role':'internal_proof_route' if owner else 'exhibit','subject_math_id':owner,'subject_relation_ids':[e['id'] for e in r if owner and e['source']==id and e['target']==owner and e['type']=='proof_of'],'statement_status':x['statement_status']}
  mapping[id]=rec;entities[rec['main_entity']]['members'].append(id)
  for ent in rec['alternates']:entities[ent]['alternate_entries'].append(id)
 routes=[];groups=collections.defaultdict(list)
 for e in sorted(r,key=lambda x:x['id']):
  src,tgt=e['source'],e['target'];se,te=mapping[src]['main_entity'],mapping[tgt]['main_entity'];bind=ev['by_relation'].get(e['id'],[])
  q={'id':e['id'],'source_math_id':src,'target_math_id':tgt,'source_entry':mapping[src]['main_entry'],'target_entry':mapping[tgt]['main_entry'],'source_entity':se,'target_entity':te,'type':e['type'],'strict':e['strict_eligible'],'conditions':e['conditions'],'evidence_state':'located' if bind else ('strict_unlocated' if e['strict_eligible'] else 'nonstrict_not_in_D2'),'binding_count':len(bind),'logical_direction':'source_to_target','movement':'both','road_kind':'registered_math_relation','physical_form':'unselected','joint_premises':'not_asserted','alternatives':'not_asserted'}
  routes.append(q);groups['|'.join(sorted((se,te)))].append(e['id'])
 templates=read(HERE/'templates.json');td={t['id']:t for t in templates};inst=read(PREV/'data/instances.json');cases=[]
 for i in inst:
  for t in templates:
   if t['family']==i['family'] and set(t['conditions'])=={'exact_scope'}:cases.append(instantiate(t,i,['exact_scope'],{}))
  if not any(c.get('mathematical_ref')==i['id'] for c in cases):cases.append(instantiate(td['neutral_text'],i,[],{}))
 # Teaching-only explicit counterexamples. No created graph edges.
 poset={'id':'illustration:power-set-two','family':'order','scope':'P({a,b}), inclusion, four elements; teaching example only'}
 poset_pairs=[['∅','{a}'],['∅','{b}'],['{a}','{a,b}'],['{b}','{a,b}']]
 illustrative={'poset':{'nodes':['∅','{a}','{b}','{a,b}'],'covers':poset_pairs,'incomparable':[['{a}','{b}']],'dag':instantiate(td['order_dag'],poset,['finite_display','explicit_order'],{'spacing':1}),'nested_general_poset_rejected':instantiate(td['order_nested'],poset,['finite_display','explicit_order'],{'padding':1})},'orthogonal':{'x':[3,2],'projection':[3,0],'residual':[0,2],'instance':instantiate(td['decomposition_vectors'],{'id':'illustration:projection','family':'decomposition','scope':'R² usual inner product'},['exact_scope','numeric_example','orthogonal'],{'vector_scale':1})},'unknown_fallback':instantiate(td['continuity_profile'],{'id':'unknown','family':'continuity'},[],{}),'explicit_equivalence':instantiate(td['equivalence_paired'],next(i for i in inst if i['display_id']=='K-4A53BB639C' and i['family']=='equivalence'),['exact_scope','explicit_equivalence'],{'panel_gap':1})}
 summary={'authority_sha256':sha(a),'previous_checkpoint_sha256':sha(PREV/'CHECKPOINT.json'),'template_count':len(templates),'entities':len(entities),'entries':len(mapping),'alternate_entries':sum(len(v['alternates']) for v in mapping.values()),'internal_proof_routes':sum(v['role']=='internal_proof_route' for v in mapping.values()),'math_routes':len(routes),'strict_routes':sum(v['strict'] for v in routes),'located_strict':sum(v['evidence_state']=='located' for v in routes),'binding_count':sum(v['binding_count'] for v in routes),'strict_unlocated':sum(v['evidence_state']=='strict_unlocated' for v in routes),'D1_sha256':sha(d1p),'D1_difference_counts':{k:v['difference_count'] for k,v in d1.items()},'D2_sha256':sha(evp),'physical_form':'unselected','joint_premise_groups':'not inferred','candidate_template_instances':len(cases),'note':'Primary first catalog membership, not formal geography. No node count proportional areas, no new math relations.'}
 for k,v in [('entities',entities),('mapping',mapping),('routes',routes),('route_groups',dict(groups)),('candidate_instances',cases),('illustrations',illustrative),('summary',summary)]:dump(out/(k+'.json'),v)
 print(json.dumps(summary,ensure_ascii=False));assert sha(a)==BASE
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);build(p.parse_args().out)
