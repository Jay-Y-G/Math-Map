"""Replay-independent exhaustive check of frozen growth outputs; exact rational mathematical examples."""
from growth import *
D=L.read(H/'data/results.json');S=L.read(H/'data/snapshots.json');A=L.read(H/'data/addition_record.json');orig=L.load_inputs();B=L.read(H.parent/'V3.0.5/data/layouts.json')['variants'];C=L.read(H/'claims.json');G=L.read(L.AUTH);assert A['new_nodes']==C and len(C)==10 and len(A['new_routes'])==17 and len(A['new_semantic'])==21
n={c['id']:c for c in C};known=set(orig['mapping']);new_edges=set();display={x['display_id']:x['id'] for x in G['nodes']};expected=set()
for c in C:
 assert c['id'] not in known and c['statement'] and c['proof'] and c['hypotheses'];assert all(display.get(d,d) in known for d,_ in c['dependencies']);expected.update((display.get(d,d),c['id']) for d,_ in c['dependencies']);known.add(c['id'])
for e in A['new_routes']:
 assert e['strict'] and e['research_only'] and e['target_math_id'] in n and e['conditions']==n[e['target_math_id']]['hypotheses'];new_edges.add((e['source_math_id'],e['target_math_id']))
assert new_edges==expected
for w in A['new_semantic']:
 t=n[w['node_id']][w['field']];assert hashlib.sha256(t.encode()).hexdigest()==w['field_sha256'] and t[slice(*w['range'])]==w['quote']
assert len(S)==len(D['results'])==32;total=0
for m in D['results']:
 key=m['base']+'|'+m['mode']+'|'+m['stage'];q=S[key];assert q['metrics']==m;regs=q['regions'];pos=q['entries'];base=B[m['base']]['entries'];count=[4,6,8,10][STAGES.index(m['stage'])];assert len(pos)==2584+count and set(pos)==set(base)|{c['id'] for c in C if STAGES.index(c['stage'])<=STAGES.index(m['stage'])};assert m['new_math_nodes']==count
 assert all(pos[i]['entry']==b['entry'] and pos[i]['entity']==b['entity'] and pos[i]['region']==b['region'] for i,b in base.items())
 for a,b in itertools.combinations(regs.values(),2):assert math.dist(a['center'],b['center'])>=a['radius']+b['radius']+L.GAP-1e-5
 seen=set()
 for k,r in regs.items():
  assert r['capacity']>=r['occupancy'] and r['radius']>=r['rmin']-1e-5
  assert r['capacity']==sum(b['capacity'] for b in r['buildings'].values());assert r['occupancy']==sum(len(b['members']) for b in r['buildings'].values())
  for e,b in r['buildings'].items():
   assert len(b['members'])<=b['capacity'];assert all(math.hypot(b['x']+dx,b['y']+dy)+L.MARGIN<=r['radius']+1e-5 for dx in [0,b['w']] for dy in [0,b['h']]);assert all(pos[i]['entity']==e and pos[i]['region']==k and i not in seen for i in b['members']);seen.update(b['members'])
  for a,b in itertools.combinations(r['buildings'].values(),2):assert not intersects(a,b,0)
 assert seen==set(pos);delta=[math.hypot(pos[i]['x']-b['x'],pos[i]['y']-b['y']) for i,b in base.items()];assert sum(d>1e-6 for d in delta)==m['moved_old_entries'];assert abs(max(delta)-m['old_entry_displacement_max'])<1e-8
 old_ids={r['id'] for r in orig['routes'] if pos[r['source_math_id']]['region']!=pos[r['target_math_id']]['region']};seen_ids=[i for a in q['affinity'].values() for i in a['strict_ids']+a['other_ids']];assert len(seen_ids)==len(set(seen_ids)) and old_ids==set(seen_ids)&{r['id'] for r in orig['routes']};assert m['old_registered_relation_changes']==m['old_pair_topology_changes']==m['old_entry_id_changes']==0
 if m['mode']=='anchor_first':assert max(delta)==0 and m['old_route_length_change_mean']==0
 if m['stage']=='affinity_change':assert m['affinity_weight_delta_from_baseline']['algebra|probability']>0 and 'research306:approximation' in regs
 total+=len(pos)
assert rational_checks()==D['rational_checks'];assert L.sha(L.AUTH)==BASE
print('PASS 32 growth stages; '+str(total)+' entry placements; all old IDs and original topology; 10 nonempty proved research records; 17 strict dependencies; 21 exact bindings; 484 exact rational examples; authority unchanged')
