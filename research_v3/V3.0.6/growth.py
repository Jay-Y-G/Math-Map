"""V306 actual nonempty research claims drive finite growth; never modify authority.
Compare anchor-first and reflow on real entries and relationships. New math is sandbox only."""
import sys,copy,json,math,collections,itertools,hashlib,statistics,argparse
from pathlib import Path
H=Path(__file__).resolve().parent; sys.path.insert(0,str(H.parent/'V3.0.5'))
import layout as L
from fractions import Fraction as F
ROOT=H.parents[1];P=L.P;BASE=L.BASE
STAGES=['exhaust_capacity','new_module','new_region','affinity_change']; BASE_KEYS=['baseline/0.00/breadth/ring','baseline/0.00/breadth/joint','baseline/0.25/breadth/joint','measure_probability/0.25/breadth/joint']
NEW_MODULES={'EXP:REFLECTION':{'name':'正交反射（实验模块）','domain':'dom:linear','region':None},'EXP:AFFINE':{'name':'仿射逼近（实验模块）','domain':'dom:research306:affine','region':'research306:approximation'}}
def append_claim(I,c,owners,authority):
    e='geo:module:'+c['module'];nid=c['id'];assert nid not in I['mapping'];new=c['module'] in NEW_MODULES
    if e not in I['entities']:
        assert new;d=NEW_MODULES[c['module']];I['entities'][e]={'id':e,'module':c['module'],'name':d['name'],'domain':d['domain'],'members':[],'alternate_entries':[],'role':'sandbox_shared_building'}
        if d['region']:owners[d['domain']]=d['region']
    I['entities'][e]['members'].append(nid);I['mapping'][nid]={'math_id':nid,'main_entity':e,'main_entry':'entry:'+nid,'display_id':nid,'role':'sandbox_exhibit','alternates':[],'statement_status':'research_only_pending_external'};I['names'][nid]={'name':c['name'],'display_id':nid}
    for concept,role,field,quote in c['semantic']:
        assert concept in authority['concepts'];text=c[field];off=text.index(quote);I['semantic'].append({'node_id':nid,'concept_id':concept,'role':role,'witness_id':f'research306:w:{nid}:{len(I["semantic"])}','quote':quote,'field':field,'range':[off,off+len(quote)],'field_sha256':hashlib.sha256(text.encode()).hexdigest(),'research_only':True})
    for dep,reason in c['dependencies']:
        source=authority['display'].get(dep,dep);assert source in I['mapping'];se=I['mapping'][source]['main_entity'];rid='research306:edge:'+hashlib.sha256((source+'|'+nid).encode()).hexdigest()[:24];assert not any(r['id']==rid for r in I['routes']);I['routes'].append({'id':rid,'source_math_id':source,'target_math_id':nid,'source_entity':se,'target_entity':e,'strict':True,'type':'logical_dependency','logical_direction':'source_to_target','movement':'both','conditions':c['hypotheses'],'reason':reason,'research_only':True})
    return e

def region_refresh(reg):
    bs=reg['buildings'];reg['occupancy']=sum(len(b['members']) for b in bs.values());reg['capacity']=sum(b['capacity'] for b in bs.values());reg['building_area']=sum(b['w']*b['h'] for b in bs.values());reg['rmin']=max((math.hypot(b['x']+dx,b['y']+dy) for b in bs.values() for dx in [0,b['w']] for dy in [0,b['h']]),default=0)+L.MARGIN

def intersects(b,c,gap=L.BUILDING_GAP):return not (b['x']+b['w']+gap<=c['x']+1e-9 or c['x']+c['w']+gap<=b['x']+1e-9 or b['y']+b['h']+gap<=c['y']+1e-9 or c['y']+c['h']+gap<=b['y']+1e-9)
def max_radius(regions,k):
    return min((math.dist(regions[k]['center'],r['center'])-r['radius']-L.GAP for a,r in regions.items() if a!=k),default=math.inf)
def place_building(regions,region,eid,cap,members):
    r=regions[region];w,h=L.dims(cap);upper=max_radius(regions,region);upper=min(upper,r['radius']+30) # finite search step, not world boundary
    candidates=[];step=.8;lim=math.ceil(upper/step)
    for ix in range(-lim,lim+1):
        for iy in range(-lim,lim+1):
            x=ix*step-w/2;y=iy*step-h/2;needed=max(math.hypot(x+dx,y+dy) for dx in [0,w] for dy in [0,h])+L.MARGIN
            if needed>upper+1e-7:continue
            b={'x':x,'y':y,'w':w,'h':h,'capacity':cap,'members':list(members)}
            if any(intersects(b,c) for c in r['buildings'].values()):continue
            candidates.append((max(r['radius'],needed),needed,math.hypot(x+w/2,y+h/2),ix,iy,b))
    if not candidates:return False
    radius,_,_,_,_,b=min(candidates,key=lambda q:q[:5]);r['radius']=radius;r['buildings'][eid]=b;region_refresh(r);return True

def new_patch(regions,key,eid,cap,members,preferred,math_region):
    w,h=L.dims(cap);b={'x':-w/2,'y':-h/2,'w':w,'h':h,'capacity':cap,'members':list(members)};radius=math.hypot(w/2,h/2)+L.MARGIN
    # Open search: expand candidate rings around preferred region/centroid; no fixed coordinate bounds.
    origin=regions[preferred]['center'] if preferred in regions else [sum(r['center'][j] for r in regions.values())/len(regions) for j in [0,1]]
    pos=None;start=radius+L.GAP+(regions[preferred]['radius'] if preferred in regions else 0)
    for ring in range(1000):
        for j in range(72):
            theta=2*math.pi*j/72;dist=start+ring*2;candidate=[origin[0]+dist*math.cos(theta),origin[1]+dist*math.sin(theta)]
            if all(math.dist(candidate,r['center'])>=radius+r['radius']+L.GAP-1e-7 for r in regions.values()):pos=candidate;break
        if pos is not None:break
    if pos is None:raise RuntimeError('finite search budget exhausted; no world boundary asserted')
    regions[key]={'center':pos,'radius':radius,'target_radius':radius,'rmin':radius,'buildings':{eid:b},'mathematical_region':math_region,'physical_patch':key};region_refresh(regions[key]);return key

def stable_stage(I,owners,regions,stage_claims,reserve,authority):
    events=[]
    for c in stage_claims:
        eid='geo:module:'+c['module'];old_entity=eid in I['entities'];old_region=next((k for k,v in regions.items() if eid in v['buildings']),None);eid=append_claim(I,c,owners,authority);nid=c['id'];mathreg=owners[I['entities'][eid]['domain']]
        if old_entity and old_region is not None:
            b=regions[old_region]['buildings'][eid]
            if len(b['members'])<b['capacity']:
                b['members'].append(nid);region_refresh(regions[old_region]);events.append({'id':nid,'mode':'spare_slot','region':old_region,'entity':eid});continue
            # Capacity exhaustion: preserve original building and allocate one annex; later overflow can reuse it.
            annex='geo:research306:annex:'+c['module'];target=next((k for k,v in regions.items() if annex in v['buildings']),None);I['entities'][eid]['members'].remove(nid)
            if annex not in I['entities']:
                I['entities'][annex]={'id':annex,'module':c['module'],'name':I['entities'][eid]['name']+'（研究附馆）','domain':I['entities'][eid]['domain'],'members':[],'alternate_entries':[],'role':'sandbox_annex'}
            I['entities'][annex]['members'].append(nid);I['mapping'][nid]['main_entity']=annex
            for r in I['routes']:
                if r['target_math_id']==nid:r['target_entity']=annex
                if r['source_math_id']==nid:r['source_entity']=annex
            if target is not None:
                b=regions[target]['buildings'][annex];assert len(b['members'])<b['capacity'];b['members'].append(nid);region_refresh(regions[target]);events.append({'id':nid,'mode':'annex_spare','region':target,'entity':annex});continue
            cap=L.capacity(1,reserve)
            if place_building(regions,old_region,annex,cap,[nid]):target=old_region;mode='annex_local'
            else:
                target='satellite:'+mathreg+':'+c['module'];new_patch(regions,target,annex,cap,[nid],old_region,mathreg);domain='dom:research306:physical:'+annex;I['entities'][annex]['domain']=domain;owners[domain]=target;mode='annex_satellite'
            events.append({'id':nid,'mode':mode,'region':target,'entity':annex});continue
        # New module or new region. Initial building capacity is reserved for complete stage additions so exact growth isn't placeholder filling.
        need=sum(x['module']==c['module'] for x in stage_claims);cap=L.capacity(need,reserve)
        if mathreg in regions and place_building(regions,mathreg,eid,cap,[nid]):target=mathreg;mode='new_module_local'
        else:
            target=mathreg if mathreg not in regions else 'satellite:'+mathreg+':'+c['module'];new_patch(regions,target,eid,cap,[nid],mathreg if mathreg in regions else 'algebra',mathreg);mode='new_region' if target==mathreg else 'new_module_satellite'
            if target!=mathreg:
                domain='dom:research306:physical:'+eid;I['entities'][eid]['domain']=domain;owners[domain]=target
        events.append({'id':nid,'mode':mode,'region':target,'entity':eid})
    return events

def validate(I,regions,owners,orig):
    pos=L.entries(regions,I);assert set(pos)==set(I['mapping']);assert len(pos)==sum(len(b['members']) for r in regions.values() for b in r['buildings'].values())
    for a,b in itertools.combinations(regions.values(),2):assert math.dist(a['center'],b['center'])>=a['radius']+b['radius']+L.GAP-1e-5
    for key,r in regions.items():
        assert r['capacity']>=r['occupancy'];assert r['radius']>=r['rmin']-1e-6
        for e,b in r['buildings'].items():
            assert b['members']==I['entities'][e]['members'];assert len(b['members'])<=b['capacity'];assert owners[I['entities'][e]['domain']]==key
            assert all(math.hypot(b['x']+dx,b['y']+dy)+L.MARGIN<=r['radius']+1e-5 for dx in [0,b['w']] for dy in [0,b['h']])
        for b,c in itertools.combinations(r['buildings'].values(),2):assert not intersects(b,c,gap=0)
    rel={r['id']:r for r in I['routes']};assert len(rel)==len(I['routes']);assert all(rel[r['id']]==r for r in orig['routes']);assert all(I['mapping'][i]==m for i,m in orig['mapping'].items());assert all(set(r['source_math_id'] for r in [e])<=pos.keys() and e['target_math_id'] in pos for e in I['routes']);
    for e in I['routes'][len(orig['routes']):]:assert e['strict'] and e['research_only'] and e['logical_direction']=='source_to_target' and e['target_math_id'] not in orig['mapping']
    _,aff=L.affinity(I,owners);return pos,aff

def lengths(pos,routes):return {e['id']:math.hypot(pos[e['source_math_id']]['x']-pos[e['target_math_id']]['x'],pos[e['source_math_id']]['y']-pos[e['target_math_id']]['y']) for e in routes}
def pct(a,p):return sorted(a)[min(len(a)-1,int(p*(len(a)-1)))] if a else 0.
def report_metrics(orig,base,prev,cur,I,regions,aff,old_aff,events,solver):
    old=base['entries'];before=prev['entries'];r=base['regions'];prevreg=prev['regions'];p=cur; ds=[math.hypot(old[k]['x']-p[k]['x'],old[k]['y']-p[k]['y']) for k in old];step=[math.hypot(before[k]['x']-p[k]['x'],before[k]['y']-p[k]['y']) for k in before];dl=[abs(a-b) for a,b in zip(lengths(old,orig['routes']).values(),lengths(p,orig['routes']).values())]
    orig_pairs={L.pair(old[e['source_math_id']]['region'],old[e['target_math_id']]['region']) for e in orig['routes'] if old[e['source_math_id']]['region']!=old[e['target_math_id']]['region']};new_pairs={L.pair(p[e['source_math_id']]['region'],p[e['target_math_id']]['region']) for e in orig['routes'] if p[e['source_math_id']]['region']!=p[e['target_math_id']]['region']};m=L.metrics(regions,aff)
    key='geo:module:LA:I';rb=next(x['buildings'][key] for x in regions.values() if key in x['buildings']);baseb=next(x['buildings'][key] for x in r.values() if key in x['buildings']);a0=sum(math.pi*x['radius']**2 for x in r.values());aa=m['land_area'];bbox0=base['metrics']['bounding_box_area'];delta={k:v['weight']-old_aff.get(k,{}).get('weight',0) for k,v in aff.items() if abs(v['weight']-old_aff.get(k,{}).get('weight',0))>1e-9}
    rel_by_id={q['id']:q for q in I['routes']}
    return {**m,'new_math_nodes':len(p)-len(old),'new_math_relations':len(I['routes'])-len(orig['routes']),'new_semantic_bindings':len(I['semantic'])-len(orig['semantic']),'old_math_ids_lost':len(set(old)-set(p)),'old_entry_id_changes':sum(old[k]['entry']!=p[k]['entry'] for k in old),'old_entity_changes':sum(old[k]['entity']!=p[k]['entity'] for k in old),'old_region_changes':sum(old[k]['region']!=p[k]['region'] for k in old),'old_registered_relation_changes':sum(rel_by_id[q['id']]!=q for q in orig['routes']),'old_pair_topology_changes':len(orig_pairs^new_pairs),'moved_old_entries':sum(x>1e-6 for x in ds),'old_entry_displacement_mean':statistics.mean(ds),'old_entry_displacement_p95':pct(ds,.95),'old_entry_displacement_max':max(ds),'step_moved_previous_entries':sum(x>1e-6 for x in step),'step_displacement_max':max(step),'old_route_length_change_mean':statistics.mean(dl),'old_route_length_change_p95':pct(dl,.95),'old_region_center_max_displacement':max(math.dist(r[k]['center'],regions[k]['center']) for k in r),'land_area_change':aa-a0,'bbox_area_change':m['bounding_box_area']-bbox0,'land_area_change_pct':100*(aa/a0-1),'bbox_area_change_pct':100*(m['bounding_box_area']/bbox0-1),'new_physical_patches':sorted(set(regions)-set(r)),'satellites':sum(k.startswith('satellite:') for k in regions),'LAI_base_occupancy':len(baseb['members']),'LAI_base_capacity':baseb['capacity'],'LAI_occupancy':len(rb['members']),'LAI_capacity':rb['capacity'],'LAI_annex_members':sum(len(b['members']) for reg in regions.values() for eid,b in reg['buildings'].items() if eid=='geo:research306:annex:LA:I'),'affinity_weight_delta_from_baseline':delta,'events':events,'solver':solver}

def rational_checks():
    sq=lambda v:sum(x*x for x in v);dot=lambda a,b:sum(x*y for x,y in zip(a,b));sub=lambda a,b:tuple(x-y for x,y in zip(a,b));add=lambda a,b:tuple(x+y for x,y in zip(a,b));mul=lambda c,v:tuple(c*x for x in v);proj=lambda x,u:mul(dot(x,u)/sq(u),u)
    count=0
    for u in [(F(1),F(2),F(3)),(F(2),F(-1),F(1)),(F(0),F(1),F(0))]:
        for i,j in itertools.product(range(-5,6),repeat=2):
            x=(F(i,3),F(j,2),F(i-j,7));y=(F(j,5),F(i,2),F(j+i,9));z=sub(x,y);p=proj(z,u);q=sub(z,p);assert dot(p,q)==0 and sq(z)==sq(p)+sq(q);assert sq(p)<=sq(z) and sq(q)<=sq(z) and ((sq(p)==sq(z))==(sq(q)==0));R=lambda x:sub(mul(2,proj(x,u)),x);assert R(R(x))==x and sq(sub(R(x),R(y)))==sq(z);a=(F(1),F(-2),F(3));a2=add(a,mul(F(i,3),u));p1=add(a,proj(sub(x,a),u));p2=add(a2,proj(sub(x,a2),u));assert p1==p2;assert sq(sub(x,p1))<=sq(sub(x,add(a,mul(F(j,2),u))));count+=1
    pc=0;p=[F(1,10),F(2,10),F(3,10),F(4,10)];blocks=[[0,2],[1,3]]
    for i,j in itertools.product(range(-5,6),repeat=2):
        x=[F(i),F(j),F(i-j,2),F(i+j,3)];z=x.copy();y=[F(j),F(i),F(j),F(i)]
        for b in blocks:
            v=sum(p[k]*x[k] for k in b)/sum(p[k] for k in b)
            for k in b:z[k]=v
            assert sum(p[k]*(x[k]-z[k]) for k in b)==0
        norm=lambda a:sum(w*t*t for w,t in zip(p,a));assert norm(sub(x,y))==norm(sub(x,z))+norm(sub(z,y));assert (norm(sub(z,y))==0)==(z==y);pc+=1
    return {'non_axis_projection_reflection_affine_exact_fraction_cases':count,'weighted_partition_exact_fraction_cases':pc,'note':'Checks supplement explicit proofs; do not constitute full theorem verification.'}

def build(out):
    out.mkdir(parents=True,exist_ok=False);orig=L.load_inputs();data=L.read(H.parent/'V3.0.5/data/layouts.json');G=L.read(L.AUTH);A={'display':{n['display_id']:n['id'] for n in G['nodes']},'concepts':{c['id'] for c in L.read(P/'audit_v266_KI/concepts.json')}};claims=L.read(H/'claims.json');assert len(claims)==10 and len({c['id'] for c in claims})==10
    source_ids={A['display'].get(d,d) for c in claims for d,_ in c['dependencies']};frozen_sources={n['id']:{k:n.get(k) for k in ['id','display_id','name','statement','hypotheses','statement_status']} for n in G['nodes'] if n['id'] in source_ids};
    # Full actual additions and exact relation witnesses, no invented old graph node. Validate new-only dependency order.
    seen=set(orig['mapping']);
    for c in claims:
        assert c['statement'] and c['proof'] and c['hypotheses'];assert all(A['display'].get(d,d) in seen for d,_ in c['dependencies']);seen.add(c['id'])
    tests=rational_checks();result=[];snapshots={};addition_record=None
    for basekey in BASE_KEYS:
        base=data['variants'][basekey];reserve=base['reserve'];classif=base['classification'];policy=base['policy'];old_aff=base['affinity'];
        for mode in ['anchor_first','joint_reflow']:
            I=copy.deepcopy(orig);owners=copy.deepcopy(I['classifications'][classif]);regions=copy.deepcopy(base['regions']);prev={'regions':copy.deepcopy(regions),'entries':base['entries']}
            for stage in STAGES:
                cs=[c for c in claims if c['stage']==stage];events=[]
                if mode=='anchor_first':events=stable_stage(I,owners,regions,cs,reserve,A);solver={'algorithm':'anchor_first_append','solver_success':True,'description':'fixed prior centers and buildings; spare/annex/expand or open satellite; no repack'}
                else:
                    for c in cs:eid=append_claim(I,c,owners,A);events.append({'id':c['id'],'mode':'repack','entity':eid})
                    rr,aa=L.pack(I,owners,reserve);regions,solver=L.optimize(rr,aa,policy,'joint',anchors={k:v['center'] for k,v in prev['regions'].items()});assert solver['solver_success']
                pos,aff=validate(I,regions,owners,orig);m=report_metrics(orig,base,prev,pos,I,regions,aff,old_aff,events,solver);m.update({'base':basekey,'mode':mode,'stage':stage});result.append(m);snapshots[basekey+'|'+mode+'|'+stage]={'regions':copy.deepcopy(regions),'entries':pos,'affinity':aff,'metrics':m};prev={'regions':copy.deepcopy(regions),'entries':pos};print(basekey,mode,stage,'moved',m['moved_old_entries'],'max',round(m['old_entry_displacement_max'],2),'patches',m['new_physical_patches'],'LA:I',m['LAI_occupancy'],m['LAI_capacity'],flush=True)
            if addition_record is None and mode=='joint_reflow':addition_record={'new_nodes':claims,'new_routes':I['routes'][len(orig['routes']):],'new_semantic':I['semantic'][len(orig['semantic']):],'frozen_original_sources':frozen_sources,'authority_sha256':BASE,'scope':'hypothetical records, not claims of mathematical novelty or authority changes'}
    # Separate geometry-only 1.5 area stress from actual growth, count collision of frozen centers.
    geom=[]
    for k in BASE_KEYS:
        r=data['variants'][k]['regions'];g=[math.dist(a['center'],b['center'])-math.sqrt(1.5)*(a['radius']+b['radius']) for a,b in itertools.combinations(r.values(),2)];geom.append({'base':k,'land_area_multiplier':1.5,'violations_clearance':sum(x<L.GAP for x in g),'overlap_pairs':sum(x<0 for x in g),'min_gap':min(g),'math_growth':False})
    L.dump(out/'results.json',{'authority_sha256':BASE,'stages':STAGES,'bases':BASE_KEYS,'results':result,'rational_checks':tests,'separate_geometry_pressure':geom,'no_release_or_selection':True});L.dump(out/'snapshots.json',snapshots);L.dump(out/'addition_record.json',addition_record)
    # Render only geometry, identities and actual measured metrics for visual comparison. Keep full entry lookup in separate JSON.
    visual={k:{'regions':{rid:{'center':r['center'],'radius':r['radius'],'buildings':{e:{q:b[q] for q in ['x','y','w','h','capacity']}|{'occupancy':len(b['members'])} for e,b in r['buildings'].items()}} for rid,r in v['regions'].items()},'metrics':v['metrics']} for k,v in snapshots.items()}
    original={k:{'regions':{rid:{'center':r['center'],'radius':r['radius'],'buildings':{e:{q:b[q] for q in ['x','y','w','h','capacity']}|{'occupancy':len(b['members'])} for e,b in r['buildings'].items()}} for rid,r in data['variants'][k]['regions'].items()},'metrics':data['variants'][k]['metrics']} for k in BASE_KEYS}
    payload={'baseline':original,'snapshots':visual,'stages':STAGES,'bases':BASE_KEYS,'claims':claims};src=(H/'compare.html').read_text();js=json.dumps(payload,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c');(out/'growth_compare.html').write_text(src.replace('__PAYLOAD__',js));assert L.sha(L.AUTH)==BASE;print(tests)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);build(p.parse_args().out)
