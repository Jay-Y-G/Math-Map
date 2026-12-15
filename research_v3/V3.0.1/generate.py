"""V3.0.1 open candidate census; no authority writes. Run with --out a new directory."""
import argparse,hashlib,json,re,collections
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]; P=ROOT/'outputs/math_graph_project_v1_9_5_DG'
BASE='9d9ecd500d7d8bd163966db194e681c061a532355f2040ee2df554690256f936'
def read(p): return json.loads(p.read_text(encoding='utf8'))
def hash_bytes(b):return hashlib.sha256(b).hexdigest()
def sha(p):return hash_bytes(p.read_bytes())
def dump(p,o):p.write_text(json.dumps(o,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf8')
def resolve(o,path):
 for k in path.split('/'):o=o[int(k)] if isinstance(o,list) else o[k]
 return o
def fields(o,keys):
 for k in keys:
  v=o.get(k)
  if isinstance(v,str) and v:yield k,v
  elif isinstance(v,list):
   for i,x in enumerate(v):
    if isinstance(x,str) and x:yield f'{k}/{i}',x
    elif k=='proofs' and isinstance(x,dict) and isinstance(x.get('text'),str):yield f'{k}/{i}/text',x['text']
def generate(out):
 out.mkdir(parents=True,exist_ok=False)
 a=P/'data/math_knowledge_graph.json';assert sha(a)==BASE
 g=read(a); nodes={n['id']:n for n in g['nodes']}; display={n['display_id']:n for n in nodes.values()}; relations={r['id']:r for r in g['relations']}
 assert len(nodes)==2584 and len(relations)==6176 and sum(r['strict_eligible'] for r in relations.values())==3391
 cat=[dict(zip(['family','label','kind','pattern','boundary'],x)) for x in read(HERE/'catalog.json')]; pattern={c['family']:re.compile(c['pattern'],re.I) for c in cat}
 matches=[]; no_hits=[]; missing=[]; matrix=collections.defaultdict(collections.Counter); by=collections.defaultdict(set); scan=collections.Counter()
 for kind,records,keys in [('node',nodes,['name','statement','hypotheses','proofs']),('relation',relations,['type','reason','conditions'])]:
  for id,o in sorted(records.items()):
   scan[kind]+=1; fs=list(fields(o,keys)); hit=False
   if kind=='node' and (not o.get('statement') or o.get('statement_status')=='title_only'):missing.append({'id':id,'reason':'statement missing or title_only'})
   for f,t in fs:
    scan[kind+'_fields']+=1
    for family,pat in pattern.items():
     m=pat.search(t)
     if m:
      hit=True;by[id].add(family);matches.append({'id':id,'record_type':kind,'family':family,'field':f,'range':list(m.span()),'quote':m.group(),'field_sha256':hash_bytes(t.encode()),'status':'candidate_unreviewed','polarity':'unresolved','role':'unresolved'})
   if not hit:no_hits.append({'record_type':kind,'id':id,'state':'not_identified_not_absent'})
 # Curated claims are separate from lexical matches. Scope is local to exact original text.
 instances=[]
 holdout=read(HERE/'holdout.json'); held={(x['id'],x['family']) for x in holdout}
 for d,f,obj,role,scope,caution in read(HERE/'curated.json'):
  assert (d,f) not in held
  n=display[d];s=n['statement']; row={'id':f'v301:{d}:{f}','node_id':n['id'],'display_id':d,'family':f,'objects':obj,'role':role,'scope':scope,'conditions':n.get('hypotheses',[]),'caution':caution,'statement_status':n['statement_status'],'evidence':{'field':'statement','range':[0,len(s)],'quote':s,'field_sha256':hash_bytes(s.encode())},'direction':'see exact assertion; no inferred graph edge','polarity':'conditional_or_definitional','status':'developer_curated_pending_external'}
  instances.append(row)
  for dom in n['domains']:matrix[dom][f]+=1
 # Existing evidence remains linked in its original concept namespace, not promoted to a new structure claim.
 wp=P/'audit_v266_KI/witnesses_and_votes.json';w=read(wp);refs=[];bad=[]
 for rec in w['witness_records']:
  try:
   v=resolve(nodes[rec['node_id']],rec['field']);lo,hi=rec['range'];ok=hash_bytes(v.encode())==rec['field_sha256'] and v[lo:hi]==rec['quote']
  except (KeyError,TypeError,IndexError):ok=False
  if not ok:bad.append(rec['id'])
  refs.append({'witness_id':rec['id'],'node_id':rec['node_id'],'concept_id':rec['concept_id'],'field':rec['field'],'range':rec['range'],'quote':rec['quote'],'review':rec['review'],'role':rec['role'],'scope':rec['scope'],'polarity':rec['polarity'],'source_matches':ok})
 # Preserve explicit mathematical relation metadata; never treat topic_contains as set inclusion.
 rel_inventory=[{k:r[k] for k in ['id','source','target','type','strict_eligible','conditions','reason','verification_status']} for r in sorted(relations.values(),key=lambda x:x['id'])]
 holdrows=[];conf=collections.Counter()
 for r in holdout:
  n=display[r['id']];pred=r['family'] in by[n['id']];truth=r['expected'];key=('TP' if truth else 'FP') if pred else ('FN' if truth else 'TN');conf[key]+=1
  holdrows.append({**r,'node_id':n['id'],'predicted_keyword_candidate':pred,'classification':key,'source':n['statement'],'review':'developer challenge labels; not independent external review'})
 summary={'authority_sha256':sha(a),'inputs':{x:sha(HERE/x) for x in ['catalog.json','curated.json','holdout.json','generate.py']},'inherited_semantic_source_sha256':sha(wp),'scanned':dict(scan),'candidate_nodes':sum(bool(by[n]) for n in nodes),'candidate_relations':sum(bool(by[r]) for r in relations),'candidate_field_family_hits':len(matches),'curated_instances':len(instances),'curated_nodes':len({r['node_id'] for r in instances}),'curated_families':len({r['family'] for r in instances}),'missing_statements':len(missing),'inherited_witnesses':len(refs),'inherited_witness_mismatch':bad,'inherited_coverage':w['counts']['node_coverage'],'challenge_confusion':{k:conf[k] for k in ['TP','FP','FN','TN']},'challenge_precision':conf['TP']/max(1,conf['TP']+conf['FP']),'challenge_recall':conf['TP']/max(1,conf['TP']+conf['FN']),'note':'Challenge measures raw keyword candidate detection on purposive 12 pairs, not semantic classifier accuracy or random population estimate. Curated examples are not independent external review. Unidentified ≠ absent.'}
 for name,o in [('structure_catalog',cat),('candidates',matches),('unidentified',no_hits),('missing_statements',missing),('instances',instances),('inherited_witnesses',refs),('relations',rel_inventory),('domain_matrix',dict(matrix)),('challenge_results',holdrows),('summary',summary)]:dump(out/(name+'.json'),o)
 assert sha(a)==BASE
 print(json.dumps(summary,ensure_ascii=False))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);generate(p.parse_args().out)
