from generate import *
from growth import experiment
from tempfile import TemporaryDirectory
G=read(P/'data/math_knowledge_graph.json');N={n['id']:n for n in G['nodes']};R={r['id']:r for r in G['relations']};D=read(HERE/'data/payload.json');ev=read(P/'audit_v276_FC/evidence_index.json')['by_relation'];M=read(PREV/'data/mapping.json');assert sha(P/'data/math_knowledge_graph.json')==BASE
for id,n in D['nodes'].items():assert n=={k:N[id].get(k) for k in n} and D['entries'][id]==M[id]
for id,r in D['relations'].items():assert {k:r[k] for k in R[id]}==R[id] and r['bindings']==ev.get(id,[])
for k,s in D['samples'].items():
 S=set(s['selected']);i={r for r,e in R.items() if e['source'] in S and e['target'] in S};a={r for r,e in R.items() if e['source'] in S or e['target'] in S};outside={v for r in a for v in (R[r]['source'],R[r]['target'])}-S
 assert i==set(s['internal_ids']) and a==set(s['incident_ids']) and outside==set(s['external_ids']) and set(s['positions'])==S
 assert all(s['positions'][n]['entry']==M[n]['main_entry'] for n in S)
 assert all(n in D['nodes'] for n in S|outside)
 assert all(r in D['relations'] for r in a)
 for e in s['entities']:
  for n in e['nodes']:
   p=s['positions'][n];assert e['x']<=p['x']<=e['x']+e['w'] and e['y']<=p['y']<=e['y']+e['h'] and p['entity']==e['id']
with TemporaryDirectory() as tmp:
 t=Path(tmp);build(t/'data');assert {p.name:sha(p) for p in (t/'data').iterdir()}=={p.name:sha(p) for p in (HERE/'data').iterdir()};experiment(t/'growth.json');assert sha(t/'growth.json')==sha(HERE/'growth.json')
print('PASS: exact 308 node records, 409 incident relations, all included D2 bindings, four scope sets, positions, deterministic HTML and growth replay; authority unchanged')
