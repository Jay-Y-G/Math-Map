"""V309 joint research worlds. Fixed hard land-use budgets, actual traversable path graph.
No change to mathematical authority or inference from physical connectivity."""
from pathlib import Path
import json,math,hashlib,itertools,collections,copy,sys,argparse,gzip,base64,time
import numpy as np
from scipy.optimize import minimize
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from shapely.geometry import box,Polygon,LineString,Point
from shapely.ops import unary_union
H=Path(__file__).resolve().parent;R=H.parent;ROOT=H.parents[1];P=ROOT/'outputs/math_graph_project_v1_9_5_DG';AUTH=P/'data/math_knowledge_graph.json'; BASE='9d9ecd500d7d8bd163966db194e681c061a532355f2040ee2df554690256f936'
sys.path.insert(0,str(R/'V3.0.8'));from field import field
PARAM={
'expression':{'label':'表达优先','class':'baseline','capacity_reserve':.15,'structure':.18,'environment':.08,'reserve':.15,'corridor':1.2,'gap':5.,'arrangement':'joint','default_attr':'H','default_method':'nearest','coast_lobe':.6,'compactness':.12,'semantic_weight':6.},
'natural':{'label':'自然探索优先','class':'measure_probability','capacity_reserve':.35,'structure':.12,'environment':.42,'reserve':.35,'corridor':2.0,'gap':10.,'arrangement':'ring','default_attr':'Q','default_method':'kernel','coast_lobe':2.5,'compactness':0.,'semantic_weight':0.},
'balance':{'label':'综合平衡','class':'baseline','capacity_reserve':.25,'structure':.16,'environment':.22,'reserve':.25,'corridor':1.6,'gap':7.,'arrangement':'joint','default_attr':'B','default_method':'kernel','coast_lobe':1.4,'compactness':.25,'semantic_weight':3.}}
def read(p):return json.loads(Path(p).read_text())
def enc(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def dump(p,x):Path(p).write_bytes((enc(x)+'\n').encode('utf-8'))
def sha(p):return hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
def cap(n,r):return max(4,4*math.ceil(n*(1+r)/4))
def dims(n):return 4.,1.4+.64*(n/4)
def coords(poly):return [list(p) for p in poly.exterior.coords]
def pair(a,b):return '|'.join(sorted((a,b)))
def vec(x,y):return [float(x),float(y)]
def translated(rect,dx,dy):return [rect[0]+dx,rect[1]+dy,rect[2]+dx,rect[3]+dy]
def polygon_rect(rect):return box(*rect)
def rec_bounds(r):return r['bounds']
def make_region(key,entities,par):
 """Shelf rooms with open corridors and four mutually exclusive parcels, plus net circulation and unused core."""
 gap=par['corridor'];items=[]
 for eid,e in sorted(entities.items()):
  n=cap(len(e['members']),par['capacity_reserve']);w,h=dims(n);items.append((eid,n,w,h,e))
 items.sort(key=lambda t:(-t[3],t[0]));budget=sum((w+gap)*(h+gap) for _,_,w,h,_ in items);cols=max(1,min(len(items),math.ceil(math.sqrt(budget)/(4+gap))));rows=[items[i:i+cols] for i in range(0,len(items),cols)];width=gap+cols*(4+gap);y=0.;bs={};road_rects=[];rowdefs=[]
 for i,row in enumerate(rows):
  ymax=max(t[3] for t in row);road_rects.append([gap,y,width,y+gap]);rowdefs.append({'id':i,'lane_y':y+gap/2,'doors':[]});x=gap
  for eid,n,w,h,e in row:
   b={'id':eid,'module':e['module'],'domain':e['domain'],'mathematical_region':key,'capacity':n,'members':list(e['members']),'alternate_entries':e.get('alternate_entries',[]),'rect':[x,y+gap,x+w,y+gap+h],'row':i,'name':e['name']};bs[eid]=b;rowdefs[-1]['doors'].append(eid);x+=w+gap
  y+=gap+ymax
 height=y+gap;core=width*height;structure_width=max(2.,par['structure']*core/height);env_width=max(2.,par['environment']*core/height);basewidth=width+structure_width+env_width;reserve_h=max(gap+dims(4)[1]+gap,1.12*par['reserve']*core/(basewidth-gap));totalh=height+reserve_h
 # east coast lobe only in decorative environmental strip; all base boxes lie inside coast.
 lobe=par['coast_lobe'];coast=Polygon([(0,0),(basewidth,0),(basewidth+lobe,height*.25),(basewidth+lobe*.55,height*.50),(basewidth+lobe,height*.75),(basewidth,height),(basewidth,totalh),(0,totalh)])
 structure=box(width,0,width+structure_width,height);env=coast.intersection(box(width+structure_width,0,basewidth+lobe,height));reserve=box(gap,height,basewidth,totalh);road_rects.append([0,0,gap,totalh]);road=unary_union([box(*r) for r in road_rects]);built=unary_union([box(*b['rect']) for b in bs.values()]);zones={'building':built,'structure':structure,'environment':env,'reserve':reserve,'circulation':road};unassigned=coast.difference(unary_union(list(zones.values())));zones['unassigned']=unassigned
 for a,b in itertools.combinations(zones.values(),2):assert a.intersection(b).area<1e-7
 assert abs(sum(a.area for a in zones.values())-coast.area)<1e-6 and coast.is_valid
 targets={'structure':par['structure']*core,'environment':par['environment']*core,'reserve':par['reserve']*core,'circulation_width':gap};assert structure.area>=targets['structure']-1e-7 and env.area>=targets['environment']-1e-7 and reserve.area>=targets['reserve']-1e-7
 bounds=list(coast.bounds);cx=(bounds[0]+bounds[2])/2;cy=(bounds[1]+bounds[3])/2;radius=max(math.hypot(x-cx,y-cy) for x,y in itertools.product([bounds[0],bounds[2]],[bounds[1],bounds[3]]));
 return {'id':key,'mathematical_region':key,'physical_patch':key,'local_center':[cx,cy],'radius':radius,'coast_local':coords(coast),'bounds_local':bounds,'building_core':[0.,0.,width,height],'buildings':bs,'rows':rowdefs,'structure_rect':list(structure.bounds),'environment_polygon':coords(env),'reserve_rect':list(reserve.bounds),'road_rects':road_rects,'area':{k:float(v.area) for k,v in zones.items()},'land_area':float(coast.area),'hard_min':targets,'core_area':core,'gap':gap,'port_local':[0.,gap/2],'spine_x':gap/2,'capacity':sum(b['capacity'] for b in bs.values()),'occupancy':sum(len(b['members']) for b in bs.values()),'reserve_design_surplus_factor':1.12,'note':'all areas exclusive at ground plane; interior seat circulation is overlapping building usage, not extra land'}

def place(regions,par,aff):
 keys=sorted(regions);r=np.array([regions[k]['radius'] for k in keys]);n=len(keys);theta=np.arange(n)*2*np.pi/n;rr=(2*max(r)+par['gap'])/(2*math.sin(math.pi/n));start=np.column_stack((rr*np.cos(theta),rr*np.sin(theta)));pairs=np.array(list(itertools.combinations(range(n),2)));w=np.array([aff[pair(keys[i],keys[j])]['objective_weight'] for i,j in pairs]);w=w/max(w.sum(),1.);L=max(r.mean(),1.);gap=par['gap'];
 def clearance(z):
  c=z.reshape(n,2);return np.linalg.norm(c[pairs[:,0]]-c[pairs[:,1]],axis=1)-r[pairs[:,0]]-r[pairs[:,1]]-gap
 def loss(z):
  c=z.reshape(n,2);d=np.linalg.norm(c[pairs[:,0]]-c[pairs[:,1]],axis=1);return float(w@d/L+par['compactness']*np.mean((c*c).sum(1))/L**2)
 opts=[(loss(start.ravel()),start.ravel(),{'method':'ring','success':True})];attempt=[]
 if par['arrangement']=='joint':
  for order in [np.arange(n),np.array(sorted(range(n),key=lambda i:-sum(aff[pair(keys[i],keys[j])]['objective_weight'] for j in range(n) if j!=i)))]:
   x=start[order].ravel();s=minimize(loss,x,method='SLSQP',constraints=[{'type':'ineq','fun':clearance},{'type':'eq','fun':lambda z:z.reshape(n,2).sum(0)}],options={'maxiter':150,'ftol':1e-8});valid=np.isfinite(s.x).all() and clearance(s.x).min()>=-1e-6;attempt.append({'success':bool(s.success),'feasible':bool(valid),'nit':int(s.nit),'message':str(s.message),'objective':loss(s.x) if valid else None});
   if valid:opts.append((loss(s.x),s.x,{'method':'fixed_radius_joint','success':bool(s.success)}))
 value,z,chosen=min(opts,key=lambda x:x[0]);centers=z.reshape(n,2);return {k:centers[i].tolist() for i,k in enumerate(keys)},{**chosen,'objective':value,'attempts':attempt,'min_disk_gap':float(clearance(z).min()+gap),'area_fixed_not_optimized':True,'coordinate_gauge':'centroid zero; not world center'}

def position_region(r,center):
 r=copy.deepcopy(r);dx,dy=center[0]-r['local_center'][0],center[1]-r['local_center'][1];r['center']=center;r['translation']=[dx,dy];r['coast']=[[x+dx,y+dy] for x,y in r['coast_local']];r['bounds']=translated(r['bounds_local'],dx,dy);r['port']=[r['port_local'][0]+dx,r['port_local'][1]+dy];r['dock']=[r['bounds'][0]-1.0,r['port'][1]];r['structure_rect_world']=translated(r['structure_rect'],dx,dy);r['environment_world']=[[x+dx,y+dy] for x,y in r['environment_polygon']];r['reserve_world']=translated(r['reserve_rect'],dx,dy);r['road_rects_world']=[translated(a,dx,dy) for a in r['road_rects']]
 for b in r['buildings'].values():b['rect_world']=translated(b['rect'],dx,dy);b['physical_patch']=r['id']
 return r

def vertex(V,k,xy):
 p=[float(xy[0]),float(xy[1])];assert k not in V or math.dist(V[k],p)<1e-8;V[k]=p;return k

def segment(V,S,u,v,kind,patch=None):
 assert u in V and v in V and u!=v;key='seg:'+hashlib.sha256((kind+'|'+pair(u,v)).encode()).hexdigest()[:24];length=math.dist(V[u],V[v]);assert length>1e-8,(u,v,V[u],V[v]);rec={'u':u,'v':v,'kind':kind,'patch':patch,'length':length,'movement':'both'};assert key not in S or S[key]==rec or {S[key]['u'],S[key]['v']}=={u,v};S.setdefault(key,rec);return key

def seat_coord(b,i):
 x,y,_,_=b['rect_world'];return [x+.5+(i%4+.5)*.75,y+.9+(i//4+.5)*.64]
def add_seat(V,S,entries,b,nid,idx,math_region):
 assert idx<b['capacity'];p=seat_coord(b,idx);nv=vertex(V,'node:'+nid,p);door='door:'+b['id'];segment(V,S,nv,door,'internal',b['physical_patch']);entries[nid]={'entry':'entry:'+nid,'entity':b['id'],'physical_patch':b['physical_patch'],'mathematical_region':math_region,'x':p[0],'y':p[1],'vertex':nv}

def local_network(r,V,S,entries):
 rid=r['id'];dx,dy=r['translation'];gap=r['gap'];sp=vertex(V,'port:'+rid,r['port']);dock=vertex(V,'dock:'+rid,r['dock']);segment(V,S,sp,dock,'boarding',rid);prev=sp
 for row in r['rows']:
  yy=row['lane_y']+dy;spine=vertex(V,f'spine:{rid}:{row["id"]}',[dx+gap/2,yy]);segment(V,S,prev,spine,'walk',rid);prev=spine;last=spine
  for eid in row['doors']:
   b=r['buildings'][eid];x,y,x2,y2=b['rect_world'];door=vertex(V,'door:'+eid,[(x+x2)/2,y]);lane=vertex(V,'lane:'+eid,[(x+x2)/2,yy]);segment(V,S,last,lane,'walk',rid);segment(V,S,lane,door,'walk',rid);last=lane
   for i,nid in enumerate(b['members']):add_seat(V,S,entries,b,nid,i,b['mathematical_region'])
  if row['id']==0:
   sx,sy,sx2,sy2=r['structure_rect_world'];p=vertex(V,'plaza-lane:'+rid,[sx,yy]);segment(V,S,last,p,'walk',rid);q=vertex(V,'plaza:'+rid,[(sx+sx2)/2,yy]);segment(V,S,p,q,'plaza_walk',rid);env=Polygon(r['environment_world']);garden=vertex(V,'garden:'+rid,[env.bounds[0]+min(1.,(env.bounds[2]-env.bounds[0])/2),yy]);segment(V,S,q,garden,'plaza_walk',rid)
 # spine extends to reserved plot access; no building placement in this dedicated corridor
 end=vertex(V,'reserve-spine:'+rid,[dx+gap/2,r['reserve_world'][1]+gap/2]);segment(V,S,prev,end,'walk',rid)

def sea_visibility(regions,V,S,targets=None):
 """Construct candidate ferry paths from visibility graph of expanded coast bounding boxes.
 Touching rectangle boundaries allowed; no segment interior through an obstacle. Keep only used cross-pair and MST paths."""
 keys=sorted(regions);obstacles={k:box(*r['bounds']).buffer(1,join_style=2) for k,r in regions.items()};vv={};es={}
 for k in keys:
  r=regions[k];vv['dock:'+k]=V['dock:'+k];a,b,c,d=obstacles[k].bounds
  for i,p in enumerate([(a,b),(a,d),(c,b),(c,d)]):vv[f'buoy:{k}:{i}']=list(p)
 ids=sorted(vv);ad=collections.defaultdict(list)
 for i,u in enumerate(ids):
  for v in ids[i+1:]:
   line=LineString([vv[u],vv[v]])
   if line.length<1e-8 or any(line.relate(o)[0]!='F' for o in obstacles.values()):continue
   ad[u].append((v,line.length));ad[v].append((u,line.length))
 import heapq
 def shortest(src,tar):
  dist={src:0.};prev={};q=[(0.,src)]
  while q:
   d,u=heapq.heappop(q)
   if d!=dist[u]:continue
   if u==tar:break
   for v,l in ad[u]:
    nd=d+l
    if nd<dist.get(v,math.inf)-1e-9:dist[v]=nd;prev[v]=u;heapq.heappush(q,(nd,v))
  assert tar in dist,(src,tar);path=[tar]
  while path[-1]!=src:path.append(prev[path[-1]])
  return dist[tar],path[::-1]
 # Connected physical backbone is independent of math edges. Connect all dock pairs in initial candidate (28), in growth only explicit new pairs.
 use=targets if targets is not None else list(itertools.combinations(keys,2));out={}
 for a,b in use:
  d,path=shortest('dock:'+a,'dock:'+b);sids=[]
  for u,v in zip(path,path[1:]):
   vertex(V,u,vv[u]);vertex(V,v,vv[v]);sids.append(segment(V,S,u,v,'ferry'))
  out[pair(a,b)]={'length':d,'segments':sids,'vertices':path,'math_claim':False}
 return out

def paths_for(V,S,entries,relations):
 ids=sorted(V);idx={v:i for i,v in enumerate(ids)};rows=[];cols=[];vals=[];edge={}
 for sid,e in S.items():
  u,v=idx[e['u']],idx[e['v']];# parallel physical links select shortest; none in base
  if (u,v) in edge and S[edge[u,v]]['length']<=e['length']:continue
  edge[u,v]=edge[v,u]=sid
 for (u,v),sid in edge.items():rows.append(u);cols.append(v);vals.append(S[sid]['length'])
 mat=csr_matrix((vals,(rows,cols)),shape=(len(ids),len(ids)));srcs=sorted({entries[e['source_math_id']]['vertex'] for e in relations});si={v:i for i,v in enumerate(srcs)};ds,pr=dijkstra(mat,directed=False,indices=[idx[v] for v in srcs],return_predecessors=True);out={};reverse=collections.defaultdict(list)
 for e in relations:
  u=entries[e['source_math_id']]['vertex'];v=entries[e['target_math_id']]['vertex'];s=idx[u];t=idx[v];j=si[u];assert math.isfinite(ds[j,t]);path=[];cur=t
  while cur!=s:
   prev=int(pr[j,cur]);assert prev>=0;path.append(edge[prev,cur]);cur=prev
  path=path[::-1];out[e['id']]={'segments':path,'length':float(ds[j,t]),'start':u,'end':v,'physical_not_logical':True}
  for sid in set(path):reverse[sid].append(e['id'])
 return out,{k:sorted(v) for k,v in reverse.items()}

def common():
 assert sha(AUTH)==BASE;g=read(AUTH);E=read(R/'V3.0.2/data/entities.json');M=read(R/'V3.0.2/data/mapping.json');routes=read(R/'V3.0.4/data/routes.json');raw={e['id']:e for e in g['relations']};ev=read(P/'audit_v276_FC/evidence_index.json');d1=read(P/'audit_v276_FC/D1_DISCREPANCIES.json');attrs={n['id']:n for n in read(R/'V3.0.7/data/nodes.json')};fields=read(R/'V3.0.8/data/fields.json');dec=read(P/'audit_v276_FC/decision_data.json');
 nodes={n['id']:{k:n.get(k) for k in ['id','name','display_id','domains','catalog_memberships','statement','hypotheses','scope','statement_status','proof_completeness','proofs','references','review_status']} for n in g['nodes']};rel={e['id']:{**e,'reason':raw[e['id']]['reason'],'verification_status':raw[e['id']]['verification_status']} for e in routes};
 assert len(nodes)==2584 and len(rel)==6176 and len(E)==281 and sum(e['strict'] for e in routes)==3391 and len(ev['by_relation'])==2216 and sum(map(len,ev['by_relation'].values()))==2284
 return {'authority_sha256':BASE,'nodes':nodes,'relations':rel,'evidence':ev['by_relation'],'d1':d1,'d2_counts':{k:ev[k] for k in ['located_strict','unlocated_strict','strict_total','total_relations']},'entities':E,'mapping':M,'attrs':attrs,'samples':fields['samples'],'local_rules':fields['local_rules'],'structures':read(R/'V3.0.7/data/GIT.json'),'classifications':{k:v['owners'] for k,v in dec['mappings'].items()},'raw_types':dec['raw_types'],'semantic_status_note':'V307 candidate/confirmed distinction; fields are graph proxies only. D2 binds source text, not fresh mathematical proof.'}

def surfaces(world,C):
 regions=world['regions'];bounds=world['metrics']['bounds'];step=2.5;X=np.arange(bounds[0],bounds[2],step)+step/2;Y=np.arange(bounds[1],bounds[3],step)+step/2;xx,yy=np.meshgrid(X,Y);p=np.column_stack((xx.ravel(),yy.ravel()));g=np.full(len(p),'unknown',dtype='U64')
 from shapely import contains_xy
 for k,r in regions.items():
  mask=contains_xy(Polygon(r['coast']),p[:,0],p[:,1]);assert not np.any(mask&(g!='unknown'));g[mask]=k
 ids=sorted(world['entries']);a=np.array([[world['entries'][i]['x'],world['entries'][i]['y']] for i in ids]);rg=np.array([world['entries'][i]['physical_patch'] for i in ids]);out={}
 for attr in ['H','P','Q','B']:
  v=np.array([C['attrs'][i][attr] if C['attrs'][i][attr] is not None else np.nan for i in ids]);
  for meth in ['nearest','kernel']:
   f,_=field(p,g,a,rg,v,meth,5);out[attr+'/'+meth]=[None if not np.isfinite(x) else round(float(x),6) for x in f]
 return {'bounds':bounds,'step':step,'shape':[len(X),len(Y)],'regions':g.tolist(),'values':out,'radius':5,'meaning':'same observed H/P/Q/B; bounded map model, not math property; unsupported null, unknown outside coast'}

def make_world(name,C,aggregate):
 par=PARAM[name];owners=C['classifications'][par['class']];groups=collections.defaultdict(dict)
 for eid,e in C['entities'].items():groups[owners[e['domain']]][eid]=e
 affinity={}
 for row in aggregate[par['class']]['pairs']:
  affinity[pair(row['a'],row['b'])]={'strict':row['strict'],'all_count':row['all_count'],'S':row['S_jaccard'],'S_status':row['semantic_status'],'coverage':row['coverage'],'R_only':row['W305_R_only'],'objective_weight':row['W305_R_only']+(0 if row['S_jaccard'] is None else par['semantic_weight']*row['S_jaccard'])}
 reg={k:make_region(k,v,par) for k,v in groups.items()};centers,solver=place(reg,par,affinity);reg={k:position_region(r,centers[k]) for k,r in reg.items()};V={};S={};entries={}
 for r in reg.values():local_network(r,V,S,entries)
 ferries=sea_visibility(reg,V,S);routes=list(C['relations'].values());paths,index=paths_for(V,S,entries,routes);poly={k:Polygon(r['coast']) for k,r in reg.items()};
 # Actual route metrics: registered logical edges and unrestricted physical travel remain different.
 cross=[e for e in routes if entries[e['source_math_id']]['physical_patch']!=entries[e['target_math_id']]['physical_patch']];direct=[];routed=[];third=0;straight_by_rel=[];cross_ids=[]
 for e in routes:
  a,b=entries[e['source_math_id']],entries[e['target_math_id']];d=math.hypot(a['x']-b['x'],a['y']-b['y']);direct.append(d);routed.append(paths[e['id']]['length']);
  if a['physical_patch']!=b['physical_patch']:
   cross_ids.append(e['id']);line=LineString([(a['x'],a['y']),(b['x'],b['y'])]);third+=any(line.intersection(q).length>1e-8 for k,q in poly.items() if k not in [a['physical_patch'],b['physical_patch']]);straight_by_rel.append(d)
 bounds=[min(r['bounds'][0] for r in reg.values())-8,min(r['bounds'][1] for r in reg.values())-8,max(r['bounds'][2] for r in reg.values())+8,max(r['bounds'][3] for r in reg.values())+8];area={k:sum(r['area'][k] for r in reg.values()) for k in ['building','structure','environment','reserve','circulation','unassigned']};land=sum(r['land_area'] for r in reg.values());bbox=(bounds[2]-bounds[0])*(bounds[3]-bounds[1]);weights=sum(a['objective_weight'] for a in affinity.values());center_metric=sum(a['objective_weight']*math.dist(reg[k.split('|')[0]]['center'],reg[k.split('|')[1]]['center']) for k,a in affinity.items())/weights
 # Ferry is a physical corridor, not classification of all blank space as sea. Report corridor buffer area separate from land and unknown.
 water=unary_union([LineString([V[s['u']],V[s['v']]]).buffer(.3) for s in S.values() if s['kind'] in ['ferry','boarding']]).difference(unary_union(list(poly.values()))).intersection(box(*bounds));
 metrics={'bounds':bounds,'land_area':land,'area':area,'bbox_area':bbox,'constructed_water_corridor_area':water.area,'unknown_unassigned_outside_land_and_water':bbox-land-water.area,'capacity':sum(r['capacity'] for r in reg.values()),'occupancy':len(entries),'entities':len(C['entities']),'regions':len(reg),'vertices':len(V),'segments':len(S),'segment_kinds':dict(collections.Counter(x['kind'] for x in S.values())),'registered_relations':len(paths),'physicalized_relations':len(paths),'strict':sum(e['strict'] for e in routes),'cross_region_relations':len(cross),'cross_direct_lines_cross_third_land':int(third),'ferry_actual_cross_land_interior':sum(any(LineString([V[s['u']],V[s['v']]]).relate(q)[0]!='F' for q in poly.values()) for s in S.values() if s['kind']=='ferry'),'mean_registered_path_length':float(np.mean(routed)),'mean_registered_direct_length':float(np.mean(direct)),'mean_cross_route_length':float(np.mean([paths[i]['length'] for i in cross_ids])),'mean_cross_direct_length':float(np.mean(straight_by_rel)),'mean_cross_detour_ratio':float(np.mean([paths[i]['length']/d for i,d in zip(cross_ids,straight_by_rel) if d>1e-9])),'affinity_weighted_center_distance':center_metric,'raw_R_weighted_center_distance':sum(a['R_only']*math.dist(reg[k.split('|')[0]]['center'],reg[k.split('|')[1]]['center']) for k,a in affinity.items())/sum(a['R_only'] for a in affinity.values()),'min_actual_reserve_to_hard_min':min(r['area']['reserve']/r['hard_min']['reserve'] for r in reg.values()),'actual_total_physical_segment_length':sum(s['length'] for s in S.values()),'all_region_dock_pairs':len(ferries),'shared_segments_with_multiple_registered_relations':sum(len(x)>1 for x in index.values()),'graph_connected':True,'no_physicalization_from_proximity':True,'unknown_outside_viewport':'unbounded and unassigned; no global land/water ratio'}
 w={'candidate':name,'parameters':par,'regions':reg,'entries':entries,'vertices':V,'segments':S,'relation_paths':paths,'segment_relations':index,'ferries':ferries,'affinity':affinity,'metrics':metrics,'solver':solver,'alternate_entrances':{nid:[{'entity':e,'vertex':'door:'+e,'main_entry':m['main_entry'],'same_math_id':nid} for e in m['alternates']] for nid,m in C['mapping'].items() if m['alternates']},'design_note':'All routes are bidirectional travel, not sufficiency or reverse strict. Candidate geometry, no formal selection.'};w['fields']=surfaces(w,C);return w

def render_html(template,C,W,out):
 # Gzip embeds original data; JS DecompressionStream in tested Chromium, no network or external libraries.
 payload=base64.b64encode(gzip.compress(enc({'common':C,'world':W}).encode(),compresslevel=6,mtime=0)).decode();out.write_bytes(template.replace('__PACKED__',payload).encode('utf-8'))

def build(out):
 out.mkdir(parents=True,exist_ok=True);C=common();aggregate=read(R/'V3.0.7/data/aggregate.json');dump(out/'common.json',C);template=(H/'world.html').read_text();comparison={}
 for name in PARAM:
  w=make_world(name,C,aggregate);dump(out/(name+'.json'),w);render_html(template,C,w,out/(name+'.html'));comparison[name]={'parameters':w['parameters'],'metrics':w['metrics'],'solver':w['solver'],'html_bytes':(out/(name+'.html')).stat().st_size,'sha256':sha(out/(name+'.html'))};print(name,enc(comparison[name]),flush=True)
 dump(out/'comparison.json',comparison)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=H/'data');build(p.parse_args().out)
