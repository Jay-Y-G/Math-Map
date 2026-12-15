from layout import *
import itertools, collections
I=load_inputs();D=read(H/'data/layouts.json');assert len(D['variants'])==16 and len(I['mapping'])==2584 and len(I['routes'])==6176
for k,v in D['variants'].items():
 regions=v['regions'];owners=I['classifications'][v['classification']];r,a=pack(I,owners,v['reserve']);assert a==v['affinity'];assert set(v['entries'])==set(I['mapping']);assert len(regions)==8;assert len({e for reg in regions.values() for e in reg['buildings']})==281
 assert v['solver']['solver_success'],k
 for k1,k2 in itertools.combinations(regions,2):
  a1,b1=regions[k1],regions[k2];assert math.dist(a1['center'],b1['center'])-a1['radius']-b1['radius']>=GAP-1e-5
 for rid,reg in regions.items():
  assert reg['radius']>=reg['rmin']-1e-6;assert reg['occupancy']<=reg['capacity'];assert reg['occupancy']==sum(len(b['members']) for b in reg['buildings'].values());assert reg['capacity']==sum(b['capacity'] for b in reg['buildings'].values())
  for eid,b in reg['buildings'].items():
   assert owners[I['entities'][eid]['domain']]==rid and b['members']==I['entities'][eid]['members'];assert len(b['members'])<=b['capacity'];assert all(math.hypot(b['x']+dx,b['y']+dy)<=reg['radius']-MARGIN+1e-5 for dx in [0,b['w']] for dy in [0,b['h']])
   for i in b['members']:
    e=v['entries'][i];assert e['entry']==I['mapping'][i]['main_entry'] and e['entity']==eid;assert 0<=e['x']-reg['center'][0]-b['x']<=b['w'] and 0<=e['y']-reg['center'][1]-b['y']<=b['h']
  for b,c in itertools.combinations(reg['buildings'].values(),2):assert b['x']+b['w']<=c['x']+1e-8 or c['x']+c['w']<=b['x']+1e-8 or b['y']+b['h']<=c['y']+1e-8 or c['y']+c['h']<=b['y']+1e-8
 assert metrics(regions,v['affinity'])==v['metrics'];assert entries(regions,I)==v['entries']
 # independently rebuild list of actual inter-region relations, no proximity-created relation
 owner={i:owners[e['domain']] for i,e in I['entities'].items()};expected={r['id'] for r in I['routes'] if owner[r['source_entity']]!=owner[r['target_entity']]};seen=[i for a in v['affinity'].values() for i in a['strict_ids']+a['other_ids']];assert len(seen)==len(set(seen)) and set(seen)==expected
 print(k,'PASS',len(expected),'cross-region registered IDs')
# reproducibility of optimization: all runs deterministic in same locked local runtime, tolerance across solver builds.
base=D['variants']['baseline/0.00/breadth/joint'];r,a=pack(I,I['classifications']['baseline'],0.);rr,sol=optimize(r,a,'breadth','joint');assert abs(sol['objective']-base['solver']['objective'])<1e-7;assert all(math.dist(rr[k]['center'],base['regions'][k]['center'])<1e-6 and abs(rr[k]['radius']-base['regions'][k]['radius'])<1e-6 for k in rr)
assert sha(AUTH)==BASE;print('PASS 16 candidates, 4496 building placements, 41344 node entry placements, exact relation sets, one deterministic solver replay, authority unchanged')
