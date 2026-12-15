"""Portable read-only knowledge API and candidate editing tools; stdlib only."""
from pathlib import Path
import json,hashlib,collections,argparse,sys,copy
DEFAULT=Path(__file__).resolve().parents[1]/'data/math_knowledge_graph.json'
def load(p=DEFAULT):return json.loads(Path(p).read_bytes())
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf8')
def primary(n):return next((m for m in n['catalog_memberships']if not m.startswith('INT:')),n['catalog_memberships'][0])
def reviews(d,entity_id):
 out=[]
 def walk(x,path):
  if isinstance(x,dict):
   if entity_id in x.get('entity_ids',[]):out.append(dict(path=path,record=x));return
   for k,v in x.items():walk(v,path+'/'+k)
  elif isinstance(x,list):
   for i,v in enumerate(x):walk(v,path+'/'+str(i))
 for k,v in d.items():
  if k.startswith('audit_'):walk(v,'/'+k)
 return out
class Knowledge:
 def __init__(self,d):
  self.data=d;self.nodes={n['id']:n for n in d['nodes']};self.edges={e['id']:e for e in d['relations']};self.inc=collections.defaultdict(list);self.out=collections.defaultdict(list)
  for e in d['relations']:self.inc[e['target']].append(e);self.out[e['source']].append(e)
 def resolve(self,key):
  if key in self.nodes or key in self.edges:return key
  value=self.data['registry']['alias_bindings'].get(key)
  if value in self.nodes:return value
  hits=[n['id']for n in self.nodes.values()if n.get('display_id')==key]
  if len(hits)==1:return hits[0]
  raise ValueError('Unknown/ambiguous ID. Use the canonical stable ID.')
 def entity(self,key):
  eid=self.resolve(key);n=self.nodes.get(eid,self.edges.get(eid));rs=set(n.get('references',[]))
  return dict(record=n,incoming=self.inc[eid],outgoing=self.out[eid],references=[r for r in self.data['references']if r['id']in rs],reviews=reviews(self.data,eid))
 def trace(self,key,direction='up',mode='strict'):
  start=self.resolve(key);seen={start};queue=[start];es={}
  for at in queue:
   steps=[]
   for e in (self.inc if direction=='up'else self.out)[at]:
    if mode=='strict'and not(e['strict_eligible']and e['type']in ['logical_dependency','definition_dependency']):continue
    if e['type']=='equivalence':continue
    steps.append((e,e['source']if direction=='up'else e['target']))
   if mode!='strict':
    for e in self.inc[at]+self.out[at]:
     if e['type']=='equivalence':steps.append((e,e['target']if e['source']==at else e['source']))
   for e,nxt in steps:
    es[e['id']]=e
    if nxt not in seen:seen.add(nxt);queue.append(nxt)
  return dict(nodes=sorted(seen),relations=sorted(es))
def validate(d):
 errors=[];warnings=[]
 def check(x,msg):
  if not x:errors.append(msg)
 for field in ['nodes','relations','catalog','sources','references','registry','relation_index']:check(field in d,'missing '+field)
 if errors:return dict(valid=False,errors=errors,warnings=warnings)
 by={n['id']:n for n in d['nodes']};ed={e['id']:e for e in d['relations']};refs={r['id']for r in d['references']};sources={s['id']for s in d['sources']};mods={m['id']for m in d['catalog']['modules']};doms={m['id']for m in d['catalog']['domains']}
 check(len(by)==len(d['nodes']),'duplicate node ID');check(len(ed)==len(d['relations']),'duplicate relation ID');check(len(refs)==len(d['references']),'duplicate reference ID');check(len(sources)==len(d['sources']),'duplicate source ID')
 for n in d['nodes']:
  if 'review_status' not in n:warnings.append('legacy_missing_review_status: '+n['id']+'; unknown, not approval')
  check(all(k in n for k in ['id','name','aliases','kinds','domains','catalog_memberships','source_records','statement','hypotheses','proofs','references']),n['id']+' required node fields')
  check(all(m in mods for m in n['catalog_memberships']),n['id']+' missing module');check(all(r in refs for r in n['references']),n['id']+' missing reference')
  for proof in n.get('proofs',[]):
   if proof.get('node_id'):check(proof['node_id']in by,n['id']+' missing proof node')
  if n.get('proof_for'):check(n['proof_for']in by,n['id']+' missing proof owner')
  for src in n['source_records']:check(src.get('source_id')in sources,n['id']+' missing source')
 for m in d['catalog']['modules']:check(m['parent_domain']in doms,m['id']+' missing domain')
 idx={n:dict(incoming=[],outgoing=[])for n in by};degree={n:0 for n in by};out=collections.defaultdict(list)
 for e in d['relations']:
  check(e['source']in by and e['target']in by,e['id']+' missing endpoint');check(e['type']in d['relation_types'],e['id']+' invalid type');check(all(r in refs for r in e.get('references',[])),e['id']+' missing reference')
  if e['source']not in by or e['target']not in by:continue
  idx[e['source']]['outgoing'].append(e['id']);idx[e['target']]['incoming'].append(e['id'])
  if e.get('proof_id'):check(e['proof_id']in by,e['id']+' missing proof ID')
  if e['strict_eligible']:
   check(e['type']in ['logical_dependency','definition_dependency'],e['id']+' illegal strict type');degree[e['target']]+=1;out[e['source']].append(e['target'])
 for nid,row in idx.items():check(d['relation_index'].get(nid)==row,nid+' stale authoritative relation index')
 for k,nid in d['registry']['alias_bindings'].items():check(nid in by,'alias '+k+' has missing target')
 for r in d['catalog'].get('membership_overlays',[]):check(r['node_id']in by and r['module_id']in mods and r['domain_id']in doms,'invalid membership overlay')
 q=collections.deque(n for n,v in degree.items()if not v);seen=0
 while q:
  n=q.popleft();seen+=1
  for t in out[n]:
   degree[t]-=1
   if not degree[t]:q.append(t)
 check(seen==len(by),'strict dependency cycle')
 for k in d:
  if k.startswith('audit_'):
   def walk(x):
    if isinstance(x,dict):
     if 'entity_ids'in x:
      for eid in x['entity_ids']:check(eid in by or eid in ed,k+' unknown reviewed entity '+eid)
     for v in x.values():walk(v)
    elif isinstance(x,list):
     for v in x:walk(v)
   walk(d[k])
 warnings.append('Structural checks are not mathematical proof verification. Historical raw unresolved citations and partial proof queues remain.')
 return dict(valid=not errors,errors=errors,warnings=warnings,counts=dict(nodes=len(by),relations=len(ed),modules=len(mods),strict=sum(e['strict_eligible']for e in d['relations'])),strict_DAG=seen==len(by))
def changes(a,b,path=''):
 if type(a)!=type(b):return [dict(path=path,before=a,after=b)]
 if isinstance(a,dict):
  out=[]
  for k in sorted(a.keys()|b.keys()):
   p=path+'/'+k.replace('~','~0').replace('/','~1')
   if k not in a:out.append(dict(path=p,before_present=False,after=b[k]))
   elif k not in b:out.append(dict(path=p,before=a[k],after_present=False))
   else:out+=changes(a[k],b[k],p)
  return out
 if a!=b:return [dict(path=path,before=a,after=b)]
 return []
def diff(a,b):
 result={}
 for kind in ['nodes','relations','sources','references']:
  x={v['id']:v for v in a[kind]};y={v['id']:v for v in b[kind]}
  result[kind]=dict(added=sorted(y.keys()-x.keys()),removed=sorted(x.keys()-y.keys()),changed=[dict(id=k,changes=changes(x[k],y[k]))for k in sorted(x.keys()&y.keys())if x[k]!=y[k]])
 result['other_changes']=changes({k:v for k,v in a.items()if k not in result},{k:v for k,v in b.items()if k not in result})
 result['identical']=a==b
 return result
def export_module(d,mid,base_sha):
 nodes=[copy.deepcopy(n) for n in d['nodes']if primary(n)==mid];ids={n['id']for n in nodes}
 if not nodes:raise ValueError('Unknown/empty primary module '+mid)
 return dict(kind='generated_module_edit_view',base_sha256=base_sha,module_id=mid,owned_nodes=nodes,readonly_relations=copy.deepcopy([e for e in d['relations']if e['source']in ids or e['target']in ids]),review_policy='draft only; no identity/ownership/source/review changes; mathematical edits require explicit draft flag and later evidence review')
def apply_module(d,envelope,base_sha,allow_content=False):
 if envelope['base_sha256']!=base_sha:raise ValueError('Stale edit view: base SHA mismatch')
 expected=export_module(d,envelope['module_id'],base_sha)
 if envelope['readonly_relations']!=expected['readonly_relations']:raise ValueError('Relations are read-only in node edit views')
 rows=envelope['owned_nodes'];old={n['id']:n for n in expected['owned_nodes']}
 if len(rows)!=len(old)or {n['id']for n in rows}!=old.keys():raise ValueError('Cannot add/delete/rename IDs in module edit view')
 immutable=['id','display_id','aliases','catalog_memberships','domains','source_records','references','review_status','issue_ids','formal_verified']
 for n in rows:
  o=old[n['id']]
  if any(n.get(k)!=o.get(k)for k in immutable):raise ValueError('Identity, ownership, sources and review fields protected')
  if not allow_content and any(c['path']!='/maintenance_test_note'for c in changes(o,n)):raise ValueError('Only maintenance_test_note allowed without --allow-content-draft')
 out=copy.deepcopy(d);replace={n['id']:n for n in rows};out['nodes']=[replace.get(n['id'],n)for n in out['nodes']]
 validation=validate(out)
 if not validation['valid']:raise ValueError(str(validation['errors']))
 return out
if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--data',type=Path,default=DEFAULT);sp=ap.add_subparsers(dest='cmd',required=True)
 sp.add_parser('validate');p=sp.add_parser('show');p.add_argument('id');p=sp.add_parser('module');p.add_argument('id');p.add_argument('--output',required=True,type=Path);p=sp.add_parser('apply-module');p.add_argument('file',type=Path);p.add_argument('--output',required=True,type=Path);p.add_argument('--allow-content-draft',action='store_true');p=sp.add_parser('diff');p.add_argument('other',type=Path);p=sp.add_parser('trace');p.add_argument('id');p.add_argument('--direction',choices=['up','down'],default='up');p.add_argument('--mode',choices=['strict','navigation'],default='strict');args=ap.parse_args();d=load(args.data)
 if args.cmd=='validate':out=validate(d)
 elif args.cmd=='show':out=Knowledge(d).entity(args.id)
 elif args.cmd=='trace':out=Knowledge(d).trace(args.id,args.direction,args.mode)
 elif args.cmd=='diff':out=diff(d,load(args.other))
 elif args.cmd=='module':dump(args.output,export_module(d,args.id,digest(args.data)));out={'generated':str(args.output),'authoritative':False}
 else:
  if args.output.resolve()==args.data.resolve():raise ValueError('Candidate cannot overwrite authoritative input')
  candidate=apply_module(d,load(args.file),digest(args.data),args.allow_content_draft);dump(args.output,candidate);out={'candidate':str(args.output),'published':False,'diff':diff(d,candidate)}
 print(json.dumps(out,ensure_ascii=False,indent=2));sys.exit(1 if args.cmd=='validate'and not out['valid']else 0)
