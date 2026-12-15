"""Build deterministic, completely offline four local research samples."""
import json,hashlib,argparse,collections,math,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];P=ROOT/'outputs/math_graph_project_v1_9_5_DG';PREV=HERE.parent/'V3.0.2';BASE='9d9ecd500d7d8bd163966db194e681c061a532355f2040ee2df554690256f936'
def read(p):return json.loads(p.read_text(encoding='utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf8')
def positions(ids, mapping):
 """Fixed research grid; group by existing module, order by display selection (append stable)."""
 groups=collections.defaultdict(list)
 for id in ids:groups[mapping[id]['main_entity']].append(id)
 entities=[];coords={}
 for i,(e,ns) in enumerate(groups.items()):
  x=30+(i%3)*285;y=35+(i//3)*190
  # local rooms 3 per row, fixed capacity 12; expansion changes height only if needed
  capacity=max(12,math.ceil(len(ns)/3)*3);h=60+math.ceil(capacity/3)*27
  entities.append({'id':e,'x':x,'y':y,'w':265,'h':h,'capacity':capacity,'nodes':ns})
  for j,id in enumerate(ns):coords[id]={'x':x+42+(j%3)*86,'y':y+52+(j//3)*27,'entity':e,'entry':mapping[id]['main_entry']}
 return entities,coords
def build(out):
 out.mkdir(parents=True,exist_ok=False);a=P/'data/math_knowledge_graph.json';assert sha(a)==BASE
 g=read(a);N={n['id']:n for n in g['nodes']};D={n['display_id']:n['id'] for n in N.values()};R={r['id']:r for r in g['relations']};M=read(PREV/'data/mapping.json');E=read(PREV/'data/entities.json');routes={r['id']:r for r in read(PREV/'data/routes.json')};evidence=read(P/'audit_v276_FC/evidence_index.json')['by_relation'];selection=read(HERE/'selection.json');templates=read(PREV/'templates.json')+read(HERE/'local_templates.json');instances=read(HERE.parent/'V3.0.1/data/instances.json');samples={};stats={}
 for key,s in selection.items():
  selected=list(map(D.__getitem__,s['nodes']));S=set(selected);ent,pos=positions(selected,M)
  internal=[r for r in R.values() if r['source'] in S and r['target'] in S];incident=[r for r in R.values() if r['source'] in S or r['target'] in S];other={v for r in incident for v in (r['source'],r['target'])}-S
  ss={**s,'selected':selected,'entities':[dict(e,name=E[e['id']]['name']) for e in ent],'positions':pos,'internal_ids':[r['id'] for r in internal],'incident_ids':[r['id'] for r in incident],'external_ids':sorted(other),'scope_note':'Only selected nodes receive positions. Other incident endpoints are text-only outside this sample; undisplayed relations are not absent.'}
  samples[key]=ss;stats[key]={'selected':len(S),'entities':len(ent),'internal':len(internal),'internal_strict':sum(r['strict_eligible'] for r in internal),'incident':len(incident),'outside_endpoints':len(other),'outside_relation_count':len(R)-len(incident),'excluded_nodes':len(N)-len(S),'internal_located':sum(r['id'] in evidence for r in internal),'internal_nonstrict':sum(not r['strict_eligible'] for r in internal)}
 selected_union={n for s in samples.values() for n in s['selected']};inc_union={r for s in samples.values() for r in s['incident_ids']};node_union={n for s in samples.values() for n in s['selected']+s['external_ids']}
 # Full exact records for referenced sample and incident endpoints, not all authority data.
 node_records={id:{k:N[id].get(k) for k in ['id','display_id','name','statement','hypotheses','scope','statement_status','proofs','proof_completeness','review_status','references','domains','catalog_memberships']} for id in sorted(node_union)}
 payload={'authority_sha256':BASE,'samples':samples,'nodes':node_records,'relations':{id:{**R[id],**{'navigation':routes[id]},'bindings':evidence.get(id,[])} for id in sorted(inc_union)},'entries':{id:M[id] for id in sorted(node_union)},'templates':{t['id']:t for t in templates},'curated':{id:[i for i in instances if i['node_id']==id] for id in sorted(selected_union)},'stats':stats,'note':'研究候选；非正式地图；坐标为展示参数，非数学量；示例与数学原文分离'}
 dump(out/'payload.json',payload);src=(HERE/'template.html').read_text(encoding='utf8');js=json.dumps(payload,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c').replace('\u2028','\\u2028').replace('\u2029','\\u2029')
 for key in ['all',*samples]:
  html=src.replace('__PAYLOAD__',js).replace('__INITIAL__',json.dumps('smoothness' if key=='all' else key));(out/(key+'.html')).write_text(html,encoding='utf8')
 dump(out/'summary.json',{'authority_sha256':sha(a),'parent_checkpoint_sha256':sha(PREV/'CHECKPOINT.json'),'statistics':stats,'unique_selected_nodes':len(selected_union),'included_node_records':len(node_union),'included_relation_records':len(inc_union),'files':{f.name:{'bytes':f.stat().st_size,'sha256':sha(f)} for f in sorted(out.iterdir()) if f.is_file()}});assert sha(a)==BASE
 print(json.dumps(stats,ensure_ascii=False))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);build(p.parse_args().out)
