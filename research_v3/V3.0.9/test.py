"""Development cross-checks directly from frozen authority and generated geometric state; not independent external audit."""
from pathlib import Path
from collections import defaultdict,deque,Counter
import math,itertools,json,hashlib,sys
from shapely.geometry import Polygon,LineString,Point,box
from shapely.ops import unary_union
from shapely.strtree import STRtree
import world as W
import growth as G
H=W.H;P=W.P;C=W.read(H/'data/common.json');g=W.read(W.AUTH);N={n['id']:n for n in g['nodes']};E={e['id']:e for e in g['relations']};old_routes={e['id']:e for e in W.read(W.R/'V3.0.4/data/routes.json')};ev=W.read(P/'audit_v276_FC/evidence_index.json');d1=W.read(P/'audit_v276_FC/D1_DISCREPANCIES.json');assert C['authority_sha256']==W.sha(W.AUTH)==W.BASE;assert set(C['nodes'])==set(N) and set(C['relations'])==set(E)
for i,n in C['nodes'].items():assert all(N[i].get(k)==v for k,v in n.items())
for i,e in C['relations'].items():assert e['source_math_id']==E[i]['source'] and e['target_math_id']==E[i]['target'] and e['conditions']==E[i]['conditions'] and e['strict']==E[i]['strict_eligible'] and e['type']==E[i]['type'] and all(e[k]==v for k,v in old_routes[i].items());assert e['movement']=='both'
assert Counter(e['logical_direction'] for e in C['relations'].values())=={'source_to_target':3391,'both_under_conditions':12,'not_asserted':2773}
assert C['d1']==d1 and C['evidence']==ev['by_relation'];assert [d1[k]['difference_count'] for k in ['module','domain','continent']]==[84,18,16];assert len(d1['module']['zero_measured_pairs'])==20 and sum(map(len,d1['module']['zero_measured_pairs'].values()))==40;assert len(C['evidence'])==2216 and sum(map(len,C['evidence'].values()))==2284
for i,b in C['evidence'].items():
 assert E[i]['strict_eligible']
 for binding in b:
  r=binding['record'];step=binding['step'];assert r['relation_id']==i and r['source_id']==E[i]['source'] and r['target_id']==E[i]['target'];target=N[r['target_id']]
  for k in step['path']:target=target[k]
  assert target[step['offset']:step['offset']+len(step['text'])]==step['text']
assert len({i for i,e in E.items() if e['strict_eligible']}-C['evidence'].keys())==1175
# no authority direct relation for historical negative module pair despite physical connectivity
module_by_node={i:C['entities'][m['main_entity']]['module'] for i,m in C['mapping'].items()};assert not any({module_by_node[e['source']],module_by_node[e['target']]}=={'AB:E','AB:G'} for e in E.values());print('PASS all authority nodes/edges, 2284 D2 source offsets, D1 and D3 directions',flush=True)

def check_geometry(w,rel,base):
 regs=w['regions'];V=w['vertices'];S=w['segments'];en=w['entries'];coasts={k:Polygon(r['coast']) for k,r in regs.items()};roads={};buildings={};zone_walk={};count=0
 for k,r in regs.items():
  c=coasts[k];assert c.is_valid;assert abs(c.area-r['land_area'])<1e-6;struct=box(*r['structure_rect_world']);env=Polygon(r['environment_world']);reserve=box(*r['reserve_world']);road_shapes=[box(*a) for a in r['road_rects_world']];cons=r.get('reserve_consumed_corridor');rb=[box(*a) for a in r.get('reserve_consumed_buildings',[])];
  if cons:road_shapes.append(box(*cons));reserve=reserve.difference(box(*cons))
  if rb:reserve=reserve.difference(unary_union(rb))
  road=unary_union(road_shapes);roads[k]=road;zone_walk[k]=unary_union([road,struct,env]);bpolys=[]
  for i,b in r['buildings'].items():
   q=box(*b['rect_world']);assert c.buffer(1e-8).covers(q);bpolys.append(q);buildings[i]=q;assert b['capacity']>=len(b['members']);count+=len(b['members']);assert b['capacity']%4==0
   for j,nid in enumerate(b['members']):
    p=en[nid];assert p['physical_patch']==k and p['entity']==i and p['mathematical_region']==b['mathematical_region'];assert math.dist([p['x'],p['y']],W.seat_coord(b,j))<1e-8 and q.contains(Point(p['x'],p['y']));assert V[p['vertex']]==[p['x'],p['y']]
  barea=unary_union(bpolys);assert abs(barea.area-sum(x.area for x in bpolys))<1e-6;zones={'building':barea,'structure':struct,'environment':env,'reserve':reserve,'circulation':road};zones['unassigned']=c.difference(unary_union(list(zones.values())))
  for x,y in itertools.combinations(zones.values(),2):assert x.intersection(y).area<1e-6
  for k2,q in zones.items():assert abs(q.area-r['area'][k2])<1e-5,(k,k2,q.area,r['area'][k2]);assert c.buffer(1e-7).covers(q)
  if base:assert r['area']['reserve']>=1.12*r['hard_min']['reserve']-1e-6 and r['area']['structure']>=r['hard_min']['structure']-1e-6 and r['area']['environment']>=r['hard_min']['environment']-1e-6
 assert count==len(en);assert len(set(p['vertex'] for p in en.values()))==len(en)
 for a,b in itertools.combinations(coasts.values(),2):assert a.distance(b)>1e-6
 tree=STRtree(list(coasts.values()));ad=defaultdict(set);types=Counter()
 for sid,s in S.items():
  u,v=s['u'],s['v'];p=LineString([V[u],V[v]]);assert abs(p.length-s['length'])<1e-8 and p.length>0;assert s['movement']=='both';k=s['patch'];kind=s['kind'];types[kind]+=1;ad[u].add(v);ad[v].add(u)
  if kind in ('ferry','boarding'):
   assert all(p.relate(q)[0]=='F' for q in coasts.values()),(kind,sid)
  if kind=='walk':assert roads[k].buffer(1e-7).covers(p),(sid,k,p.wkt)
  if kind=='plaza_walk':assert zone_walk[k].buffer(1e-7).covers(p),(sid,k)
  if kind=='internal':
   door=u if u.startswith('door:') else v;node=v if door==u else u;assert door.startswith('door:') and node.startswith('node:');eid=door[5:];assert buildings[eid].buffer(1e-7).covers(p);assert en[node[5:]]['entity']==eid
 reached=set();q=deque([next(iter(V))]);
 while q:
  x=q.popleft()
  if x in reached:continue
  reached.add(x);q.extend(ad[x]-reached)
 assert reached==set(V),(len(reached),len(V))
 assert set(w['relation_paths'])==set(rel);inverse=defaultdict(set);lengths=[]
 for i,e in rel.items():
  p=w['relation_paths'][i];u=en[e['source_math_id']]['vertex'];v=en[e['target_math_id']]['vertex'];assert p['start']==u and p['end']==v;L=0.
  for sid in p['segments']:
   s=S[sid];assert u in [s['u'],s['v']];u=s['v'] if u==s['u'] else s['u'];L+=s['length'];inverse[sid].add(i)
  assert u==v and abs(L-p['length'])<1e-6;lengths.append(L)
 assert w['segment_relations']=={k:sorted(v) for k,v in inverse.items()}
 return {'regions':len(regs),'entries':len(en),'buildings':len(buildings),'physical_segments':len(S),'all_paths':len(rel),'all_vertices_connected':len(reached),'ferry_or_boarding_cross_land':0,'area_reconstructed':True,'path_average':sum(lengths)/len(lengths),'segment_types':dict(types)}

report={};growthrep=W.read(H/'data/growth_report.json');add=W.read(W.R/'V3.0.6/data/addition_record.json');corr=W.read(W.R/'V3.0.7/data/corrected_bindings.json');
for name in W.PARAM:
 w=W.read(H/'data'/f'{name}.json');assert len(w['entries'])==2584 and len(w['alternate_entrances'])<=19 and sum(map(len,w['alternate_entrances'].values()))==19;assert set(w['entries'])==set(N)
 for i,entry in w['entries'].items():assert entry['entry']==C['mapping'][i]['main_entry'] and entry['entity']==C['mapping'][i]['main_entity']
 assert w['metrics']['ferry_actual_cross_land_interior']==0 and w['metrics']['physicalized_relations']==6176
 base=check_geometry(w,C['relations'],True);fs=w['fields'];assert len(fs['values'])==8 and all(len(v)==math.prod(fs['shape']) for v in fs['values'].values());assert all(x is None for vs in fs['values'].values() for x,k in zip(vs,fs['regions']) if k=='unknown')
 s=W.read(H/'data'/f'{name}_growth_state.json');orig=G.initial(w,C);assert G.validate(s,orig);assert len(s['math_nodes'])==2594 and len(s['math_relations'])==6193 and s['semantic']==corr;assert all(s['math_nodes'][c['id']]==c for c in add['new_nodes']) and all(s['math_relations'][e['id']]==e for e in add['new_routes']);assert G.state_hash(s)==growthrep[name]['real_transaction']['after_sha256'];gre=check_geometry(s['world'],s['math_relations'],False)
 report[name]={'base':base,'real_growth':gre};print(name,'PASS',base,gre,flush=True)
 if name=='expression':
  pr=W.read(H/'data/pressure_state.json');assert G.validate(pr,s);assert len(pr['synthetic_capacity'])==26 and pr['math_nodes']==s['math_nodes'] and pr['math_relations']==s['math_relations'] and pr['semantic']==s['semantic'];assert G.state_hash(pr)==growthrep[name]['repeat_capacity']['forced_satellite']['after_sha256'];report['pressure']=check_geometry(pr['world'],pr['math_relations'],False);assert all(r['before_sha256']==r['after_sha256'] and r['unchanged'] for r in growthrep[name]['repeat_capacity']['negative_controls']);c={'id':'capacity309:verify-budget','module':'LA:I','domain':'dom:linear','mathematical_region':'algebra','name':'capacity-only verification'};back,result=G.transaction(pr,[c],synthetic=True,force_satellite=True,satellite_budget=0);assert result['status']=='rolled_back' and G.state_hash(back)==G.state_hash(pr);report['additional_budget_control']=result
print('PASS 3 real worlds + 3 growth states + repeated capacity state, all geometry/physical paths/inverse and exact D1 D2 D3',flush=True)
W.dump(H/'data/verification.json',report)
