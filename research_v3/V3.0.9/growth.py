"""Transactional fixed-append candidate: isolated real V306 claims plus explicitly non-math capacity tests."""
from pathlib import Path
import hashlib,math,json,copy,itertools,collections,argparse
import numpy as np
from shapely.geometry import box,Polygon,LineString,Point
from shapely.ops import unary_union
import world as W
H=W.H;R=W.R
class SafeStop(Exception):pass
def state_hash(s):return hashlib.sha256(W.enc(s).encode()).hexdigest()
def initial(world,C):
 return {'world':{k:copy.deepcopy(world[k]) for k in ['candidate','parameters','regions','entries','vertices','segments','relation_paths','segment_relations','ferries']},'math_nodes':copy.deepcopy(C['nodes']),'math_relations':copy.deepcopy(C['relations']),'mapping':copy.deepcopy(C['mapping']),'semantic':[],'synthetic_capacity':{},'events':[],'home':{i:{'domain':C['attrs'][i]['primary_domain'],'region':p['mathematical_region']} for i,p in world['entries'].items()}}

def available_building(s,module,domain):
 w=s['world'];bs=[(rid,b) for rid,r in w['regions'].items() for b in r['buildings'].values() if b['module']==module and b['domain']==domain];return sorted(bs,key=lambda t:(t[1]['id']!='geo:module:'+module,t[1]['id']))
def new_id(s,module):
 used={b['id'] for r in s['world']['regions'].values() for b in r['buildings'].values()};main='geo:module:'+module
 if main not in used:return main
 for i in itertools.count(1):
  k=f'geo:research309:annex:{module}:{i}'
  if k not in used:return k

def recompute_area(r):
 # Reserve is an exclusive parcel until consumed; no double counting roadway/footprint.
 rb=r.get('reserve_consumed_buildings',[]);rb_area=sum(box(*a).area for a in rb);road=r.get('reserve_consumed_corridor');road_area=box(*road).area if road else 0.;original=r.setdefault('pre_growth_area',dict(r['area']));r['area']['building']=original['building']+rb_area;r['area']['circulation']=original['circulation']+road_area;r['area']['reserve']=original['reserve']-rb_area-road_area;assert r['area']['reserve']>=-1e-7 and abs(sum(r['area'].values())-r['land_area'])<1e-6;r['capacity']=sum(b['capacity'] for b in r['buildings'].values());r['occupancy']=sum(len(b['members']) for b in r['buildings'].values())

def allocate_local(s,eid,module,domain,math_region,name,budget):
 w=s['world'];par=w['parameters'];V=w['vertices'];S=w['segments'];n=4;ww,hh=W.dims(n);checks=0
 for rid,r in sorted(w['regions'].items(),key=lambda t:(t[0]!=math_region,t[0])):
  if r['mathematical_region']!=math_region:continue
  x0,y0,x1,y1=r['reserve_world'];g=r['gap'];y=y0+g
  if y+hh+g>y1+1e-8:continue
  for j in range(0,max(0,math.ceil((x1-x0)/(ww+g)))):
   checks+=1
   if checks>budget:return None,checks
   x=x0+g+j*(ww+g);rect=[x,y,x+ww,y+hh];p=box(*rect)
   if x+ww+g>x1+1e-8 or any(p.buffer(g/2,join_style=2).intersects(box(*z).buffer(g/2-1e-7,join_style=2)) for z in r.get('reserve_consumed_buildings',[])):continue
   b={'id':eid,'module':module,'domain':domain,'mathematical_region':math_region,'capacity':n,'members':[],'alternate_entries':[],'rect_world':rect,'physical_patch':rid,'name':name,'role':'research_annex'};r['buildings'][eid]=b;r.setdefault('reserve_consumed_buildings',[]).append(rect);lane_y=y0+g/2;lane=W.vertex(V,'lane:'+eid,[x+ww/2,lane_y]);door=W.vertex(V,'door:'+eid,[x+ww/2,y]);W.segment(V,S,'reserve-spine:'+rid,lane,'walk',rid);W.segment(V,S,lane,door,'walk',rid);end=max(x+ww/2+g/2,r.get('reserve_consumed_corridor',[x0,y0,x0,y0])[2]);r['reserve_consumed_corridor']=[x0,y0,end,y0+g];recompute_area(r);return (rid,b),checks
 return None,checks

def allocate_satellite(s,eid,module,domain,math_region,name,budget):
 if budget<=0:raise SafeStop('finite open-plane search budget exhausted')
 w=s['world'];regs=w['regions'];V=w['vertices'];S=w['segments'];par=w['parameters'];patch='patch:research309:'+eid;assert patch not in regs
 e={'id':eid,'module':module,'domain':domain,'name':name,'members':[],'alternate_entries':[]};r=W.make_region(patch,{eid:e},par);r['mathematical_region']=math_region;r['buildings'][eid]['mathematical_region']=math_region;r['buildings'][eid]['role']='research_satellite';rad=r['radius'];near=next((k for k,t in regs.items() if t['mathematical_region']==math_region),min(regs));orig=regs[near]['center'];oldsea=unary_union([LineString([V[z['u']],V[z['v']]]) for z in S.values() if z['kind'] in ['ferry','boarding']]);pos=None;tries=0
 # Search unbounded in principle but finite per transaction; never alter old region/domain when choosing physical patch.
 for j in range(budget):
  tries+=1;rr=regs[near]['radius']+rad+par['gap']+3+(j//24)*6;theta=2*math.pi*(j%24)/24;c=[orig[0]+rr*math.cos(theta),orig[1]+rr*math.sin(theta)]
  if any(math.dist(c,q['center'])<rad+q['radius']+par['gap']+2 for q in regs.values()):continue
  candidate=W.position_region(r,c);coast=Polygon(candidate['coast']);if_box=box(*candidate['bounds']).buffer(1,join_style=2)
  if not oldsea.is_empty and if_box.intersects(oldsea.buffer(.5)):continue
  pos=candidate;break
 if pos is None:raise SafeStop('finite satellite search exhausted; no global world boundary asserted')
 regs[patch]=pos;W.local_network(pos,V,S,w['entries']);target=min((k for k in regs if k!=patch),key=lambda k:math.dist(pos['center'],regs[k]['center']));f=W.sea_visibility(regs,V,S,[(patch,target)]);w['ferries'].update(f);return (patch,pos['buildings'][eid]),tries

def append_one(s,c,synthetic=False,force_satellite=False,local_budget=800,satellite_budget=1200):
 w=s['world'];nid=c['id'];module=c['module'];assert nid not in w['entries'] and nid not in s['math_nodes'];domain=c['domain'];mr=c['mathematical_region'];name=c['name'];bs=available_building(s,module,domain);target=None;mode=None;checks=0
 if not force_satellite:
  for rid,b in bs:
   if len(b['members'])<b['capacity']:
    target=(rid,b);mode='spare_slot' if b['id']=='geo:module:'+module else 'annex_spare';break
 eid=new_id(s,module)
 if target is None and not force_satellite:
  target,n=allocate_local(s,eid,module,domain,mr,name,local_budget);checks+=n
  if target:mode='annex_local' if bs else 'new_module_local'
 if target is None:
  target,n=allocate_satellite(s,eid,module,domain,mr,name,satellite_budget);checks+=n;mode='satellite' if bs else 'new_patch'
 rid,b=target;idx=len(b['members']);assert idx<b['capacity'];b['members'].append(nid);W.add_seat(w['vertices'],w['segments'],w['entries'],b,nid,idx,mr);recompute_area(w['regions'][rid]);s['home'][nid]={'domain':domain,'region':mr};s['mapping'][nid]={'math_id':nid,'main_entity':b['id'],'main_entry':'entry:'+nid,'alternates':[],'research_only':True,'capacity_only':synthetic}
 if synthetic:s['synthetic_capacity'][nid]={'scope':'capacity only, not mathematical node/claim','module':module,'id':nid}
 else:s['math_nodes'][nid]=copy.deepcopy(c['record'])
 ev={'id':nid,'mode':mode,'entity':b['id'],'physical_patch':rid,'mathematical_region':mr,'domain':domain,'capacity_only':synthetic,'checks':checks};s['events'].append(ev);return ev

def validate(s,old=None):
 w=s['world'];regs=w['regions'];bs={k:b for r in regs.values() for k,b in r['buildings'].items()};seen=[]
 for rid,r in regs.items():
  assert r['physical_patch']==rid;assert r['capacity']==sum(b['capacity'] for b in r['buildings'].values()) and r['occupancy']==sum(len(b['members']) for b in r['buildings'].values());assert r['area']['reserve']>=-1e-7 and abs(sum(r['area'].values())-r['land_area'])<1e-5;coast=Polygon(r['coast']);polys=[]
  for eid,b in r['buildings'].items():
   assert b['physical_patch']==rid and len(b['members'])<=b['capacity'];q=box(*b['rect_world']);assert coast.buffer(1e-7).covers(q);polys.append(q);seen+=b['members']
   for i,nid in enumerate(b['members']):
    p=w['entries'][nid];assert p['entity']==eid and p['physical_patch']==rid and p['mathematical_region']==s['home'][nid]['region']==b['mathematical_region'] and s['home'][nid]['domain']==b['domain'];assert math.dist([p['x'],p['y']],W.seat_coord(b,i))<1e-8 and s['mapping'][nid]['main_entity']==eid;assert w['vertices'][p['vertex']]==[p['x'],p['y']]
  assert abs(sum(p.area for p in polys)-unary_union(polys).area)<1e-6
 assert len(seen)==len(set(seen))==len(w['entries']) and set(seen)==set(w['entries'])==set(s['home'])==set(s['mapping']);assert set(s['math_nodes'])|set(s['synthetic_capacity'])==set(seen) and not (set(s['math_nodes'])&set(s['synthetic_capacity']))
 for a,b in itertools.combinations(regs.values(),2):assert Polygon(a['coast']).distance(Polygon(b['coast']))>1e-6
 assert set(w['relation_paths'])==set(s['math_relations']);inverse=collections.defaultdict(set)
 for i,e in s['math_relations'].items():
  p=w['relation_paths'][i];u=w['entries'][e['source_math_id']]['vertex'];v=w['entries'][e['target_math_id']]['vertex'];assert p['start']==u and p['end']==v;length=0
  for sid in p['segments']:
   q=w['segments'][sid];assert u in (q['u'],q['v']);u=q['v'] if u==q['u'] else q['u'];length+=q['length'];inverse[sid].add(i)
  assert u==v and abs(length-p['length'])<1e-6
 assert {k:sorted(v) for k,v in inverse.items()}==w['segment_relations']
 if old:
  ow=old['world'];assert all(w['entries'][k]==p for k,p in ow['entries'].items());assert all(w['segments'][k]==p for k,p in ow['segments'].items());assert all(w['vertices'][k]==p for k,p in ow['vertices'].items());assert all(w['relation_paths'][k]==p for k,p in ow['relation_paths'].items());assert all(s['home'][k]==p for k,p in old['home'].items());assert all(s['mapping'][k]==p for k,p in old['mapping'].items());assert all(s['math_nodes'][k]==p for k,p in old['math_nodes'].items());assert all(s['math_relations'][k]==p for k,p in old['math_relations'].items());assert s['semantic'][:len(old['semantic'])]==old['semantic']
  for k,r in ow['regions'].items():assert regs[k]['coast']==r['coast'] and regs[k]['center']==r['center'];assert all(regs[k]['buildings'][eid]['rect_world']==b['rect_world'] and regs[k]['buildings'][eid]['members'][:len(b['members'])]==b['members'] for eid,b in r['buildings'].items())
 return True

def transaction(s,items,relations=(),bindings=(),synthetic=False,force_satellite=False,local_budget=800,satellite_budget=1200,fault=None):
 before=state_hash(s);t=copy.deepcopy(s)
 try:
  for i,c in enumerate(items):
   if c['id'] in t['mapping']:raise SafeStop('duplicate entry ID')
   append_one(t,c,synthetic,force_satellite,local_budget,satellite_budget)
   if fault=='after_first_placement' and i==0:raise SafeStop('injected failure after entity/member/entry/road mutation')
  w=t['world']
  for e in relations:
   assert e['id'] not in t['math_relations'] and e['source_math_id'] in t['math_nodes'] and e['target_math_id'] in t['math_nodes'];t['math_relations'][e['id']]=copy.deepcopy(e)
  t['semantic']+=copy.deepcopy(list(bindings))
  if relations:
   p,idx=W.paths_for(w['vertices'],w['segments'],w['entries'],list(relations));w['relation_paths'].update(p)
   for k,r in idx.items():w['segment_relations'][k]=sorted(set(w['segment_relations'].get(k,[]))|set(r))
  if fault=='after_indexes':raise SafeStop('injected failure after semantic and traffic indexes')
  validate(t,s)
 except (SafeStop,AssertionError,ValueError) as exc:
  assert state_hash(s)==before;return s,{'status':'rolled_back','reason':str(exc) or type(exc).__name__,'before_sha256':before,'after_sha256':state_hash(s),'unchanged':True}
 return t,{'status':'committed','before_sha256':before,'after_sha256':state_hash(t),'events':t['events'][len(s['events']):]}

def inputs(C,world):
 data=W.read(R/'V3.0.6/data/addition_record.json');owners=C['classifications'][world['parameters']['class']];domain={e['module']:e['domain'] for e in C['entities'].values()};domain.update({'EXP:REFLECTION':'dom:linear','EXP:AFFINE':'dom:research306:affine'});items=[]
 for c in data['new_nodes']:
  d=domain[c['module']];items.append({'id':c['id'],'module':c['module'],'name':c['name'],'domain':d,'mathematical_region':owners.get(d,'research306:approximation'),'record':c})
 bindings=W.read(R/'V3.0.7/data/corrected_bindings.json');return items,data['new_routes'],bindings

def summary(old,new):
 w=new['world'];a=old['world'];oldids=list(a['entries']);A=np.array([[a['entries'][i]['x'],a['entries'][i]['y']] for i in oldids]);B=np.array([[w['entries'][i]['x'],w['entries'][i]['y']] for i in oldids]);u,_,vt=np.linalg.svd((B-B.mean(0)).T@(A-A.mean(0)));q=u@vt
 if np.linalg.det(q)<0:u[:,-1]*=-1;q=u@vt
 aligned=(B-B.mean(0))@q+A.mean(0);d=np.linalg.norm(A-B,axis=1);da=np.linalg.norm(A-aligned,axis=1);reg=a['regions'];return {'old_entry_count':len(oldids),'moved_old_entries':int((d>1e-8).sum()),'old_coordinate_max_displacement':float(d.max()),'aligned_max':float(da.max()),'aligned_rms':float(np.sqrt((da**2).mean())),'old_route_changes':sum(a['relation_paths'][i]!=w['relation_paths'][i] for i in a['relation_paths']),'old_physical_segments_changed':sum(a['segments'][i]!=w['segments'][i] for i in a['segments']),'old_math_membership_changes':sum(old['home'][i]!=new['home'][i] for i in oldids),'new_land_area':sum(r['land_area'] for r in w['regions'].values())-sum(r['land_area'] for r in reg.values()),'old_region_reserve_consumed':sum(r['area']['reserve']-w['regions'][k]['area']['reserve'] for k,r in reg.items()),'new_patches':sorted(set(w['regions'])-set(reg)),'entries':len(w['entries']),'math_nodes':len(new['math_nodes']),'math_relations':len(new['math_relations']),'new_semantic_bindings':len(new['semantic']),'capacity_only_count':len(new['synthetic_capacity']),'new_capacity':sum(r['capacity'] for r in w['regions'].values())-sum(r['capacity'] for r in reg.values()),'modes':dict(collections.Counter(e['mode'] for e in new['events'])),'growth_preserves_old_registered_paths':True,'note':'old paths preserved, not claimed globally shortest after addition; old coordinates unchanged in finite tested transaction.'}

def build(out):
 C=W.read(H/'data/common.json');out.mkdir(exist_ok=True,parents=True);report={}
 for name in W.PARAM:
  w=W.read(H/'data'/f'{name}.json');orig=initial(w,C);items,rel,bindings=inputs(C,w);new,log=transaction(orig,items,rel,bindings);assert log['status']=='committed',log;assert len(new['math_nodes'])==2594 and len(new['math_relations'])==6193 and len(new['semantic'])==21;real=summary(orig,new);print(name,'real',real,flush=True);report[name]={'real':real,'real_transaction':log,'geometric_pressure':{'area_multiplier':1.5,'old_center_overlap_pairs':[W.pair(x,y) for x,y in itertools.combinations(w['regions'],2) if math.dist(w['regions'][x]['center'],w['regions'][y]['center'])<math.sqrt(1.5)*(w['regions'][x]['radius']+w['regions'][y]['radius'])],'note':'bounding disk clearance pressure, not actual mathematical growth or polygon overlap count'},'semantic_correction':{'bindings':21,'uses':'V307 corrected records, not new authoritative assertions'}}
  # store actual post-transaction derived state; include old/new graph data and indexes for independent verification
  W.dump(out/f'{name}_growth_state.json',new)
  if name=='expression':
   realhash=state_hash(new);target=next(c for c in items if c['module']=='LA:I');synthetic=[{**target,'id':f'capacity309:repeat:{i}','name':'容量压力（非数学）'} for i in range(25)];pressure,log2=transaction(new,synthetic,synthetic=True);assert log2['status']=='committed',log2;assert len({e['entity'] for e in log2['events']})>=3;assert len(pressure['math_nodes'])==2594 and len(pressure['math_relations'])==6193
   forced={**target,'id':'capacity309:forced_satellite','name':'容量卫星（非数学）'};sat,log3=transaction(pressure,[forced],synthetic=True,force_satellite=True,local_budget=0);assert log3['status']=='committed',log3;assert log3['events'][0]['mode']=='satellite';sid=log3['events'][0]['physical_patch'];assert sat['world']['regions'][sid]['mathematical_region']==target['mathematical_region'] and sid!=target['mathematical_region'];
   basehash=state_hash(sat);neg=[]
   for key,kw in [('exhausted_search',{'force_satellite':True,'local_budget':0,'satellite_budget':0}),('partial_placement_fault',{'fault':'after_first_placement'}),('post_index_fault',{'fault':'after_indexes'}),('duplicate_id',{})]:
    c={**target,'id':forced['id'] if key=='duplicate_id' else 'capacity309:negative:'+key,'name':'负对照（非数学）'};back,res=transaction(sat,[c],synthetic=True,**kw);assert res['status']=='rolled_back' and state_hash(back)==basehash and state_hash(sat)==basehash;neg.append({'case':key,**res})
   # fault injection with real bindings + relation update on original state, not merely capacity records
   back,res=transaction(orig,items,rel,bindings,fault='after_indexes');assert res['status']=='rolled_back' and state_hash(back)==state_hash(orig);neg.append({'case':'real_math_and_evidence_index_fault',**res});assert state_hash(new)==realhash
   report[name]['repeat_capacity']={'transaction':log2,'summary':summary(new,pressure),'forced_satellite':log3,'post_satellite_summary':summary(new,sat),'negative_controls':neg,'note':'26 synthetic capacity placements, zero new math statements/edges/semantic bindings'};W.dump(out/'pressure_state.json',sat);print('pressure',report[name]['repeat_capacity']['post_satellite_summary'],flush=True)
 W.dump(out/'growth_report.json',report)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=H/'data');build(p.parse_args().out)
