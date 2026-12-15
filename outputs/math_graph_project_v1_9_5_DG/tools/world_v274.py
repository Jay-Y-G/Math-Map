"""V2.7.4 read-only presentation corrections; preserve V2.7.3 replay."""
from pathlib import Path
from argparse import ArgumentParser
from math import hypot, sqrt
from hashlib import sha256
import json
from world_v273 import build_payload, stable, BASE, pair_key
from mainland_layout_v272 import objective, feasible

VERSION='2.7.4-GEOMETRY-DISPLAY'
EPS=1e-10

def read(p): return json.loads(p.read_bytes())
def edges(poly): return zip(poly,poly[1:]+poly[:1])
def cross(a,b): return a[0]*b[1]-a[1]*b[0]
def sub(a,b): return (a[0]-b[0],a[1]-b[1])
def inside(p,poly):
    x,y=p
    return sum((a[1]>y)!=(b[1]>y) and
               x < a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1])
               for a,b in edges(poly))%2==1

def interpolate(a,b,t): return [a[i]+t*(b[i]-a[i]) for i in range(2)]

def covered_intervals(a,b,poly):
    """Open segment intervals inside a simple polygon; split at all boundary hits.
    Collinear edges are included as breakpoints; tangencies alone have no interior length."""
    v=sub(b,a); norm=v[0]**2+v[1]**2
    if norm<=EPS**2: return []
    cuts=[0.,1.]
    for c,d in edges(poly):
        w=sub(d,c); u=sub(c,a); det=cross(v,w)
        if abs(det)>EPS:
            t=cross(u,w)/det; s=cross(u,v)/det
            if -EPS<=t<=1+EPS and -EPS<=s<=1+EPS: cuts.append(max(0.,min(1.,t)))
        elif abs(cross(u,v))<=EPS:
            for p in (c,d):
                q=sub(p,a); t=(q[0]*v[0]+q[1]*v[1])/norm
                if -EPS<=t<=1+EPS: cuts.append(max(0.,min(1.,t)))
    cuts=sorted(set(cuts))
    return [[s,t] for s,t in zip(cuts,cuts[1:]) if t-s>EPS and inside(interpolate(a,b,(s+t)/2),poly)]

def water_segments(a,b,polygons):
    blocked=sorted((s,t) for poly in polygons for s,t in covered_intervals(a,b,poly))
    cursor=0.; result=[]
    for s,t in blocked:
        if s>cursor+EPS: result.append([interpolate(a,b,cursor),interpolate(a,b,s)])
        cursor=max(cursor,t)
    if cursor<1-EPS: result.append([interpolate(a,b,cursor),b])
    return result

def hierarchy_positions(world, layout, old_points):
    """Clip raster domain regions to active coast at render time. Put each
    module within an existing sampled cell of its own domain. Retain valid anchors; relocate only invalid ones to unused cell centers."""
    domains=layout['hierarchy']['domains']; modules=layout['hierarchy']['modules']
    coords={}; old_wrong=[]; cell_overflow=0; moved=[]; relocated=[]
    for land_id,area in world['mainlands'].items():
        partition=area['interior_partition']; res=partition['resolution']; poly=area['outline']
        coords[land_id]=area['center']
        for did,block in partition['domains'].items():
            assert domains[did]['mainland']==land_id
            coords[did]=block['seed']
            cells={tuple(q) for q in block['cells']}
            assert inside(coords[did],poly)
            assert len(cells)>=len(domains[did]['modules'])
            for i,j in cells:
                if not all(inside((x/res,y/res),poly) for x,y in [(i,j),(i+1,j),(i,j+1),(i+1,j+1)]):
                    cell_overflow+=1
            from math import floor
            remaining=set(cells)
            pending=[]
            used=set()
            for mid in sorted(domains[did]['modules']):
                assert modules[mid]['domain']==did
                x,y=old_points[mid]; cell=(floor(x*res),floor(y*res))
                # Valid existing locations are retained byte-for-byte, including
                # distinct points in the same cell. Only exact coincidences move.
                if cell not in cells or not inside((x,y),poly):
                    old_wrong.append(mid); pending.append(mid)
                elif (x,y) in used:
                    pending.append(mid)
                else:
                    coords[mid]=old_points[mid]; used.add((x,y)); remaining.discard(cell)
            for mid in pending:
                x,y=old_points[mid]
                i,j=min(remaining,key=lambda q:(((q[0]+.5)/res-x)**2+((q[1]+.5)/res-y)**2,q))
                remaining.remove((i,j))
                coords[mid]=[(i+.5)/res,(j+.5)/res]
                assert inside(coords[mid],poly)
                relocated.append(mid)
                moved.append(hypot(coords[mid][0]-x,coords[mid][1]-y))
    assert set(coords)==set(old_points)
    return coords,dict(old_module_anchor_outside_parent=len(old_wrong),old_outside_ids=old_wrong,
                       cells_with_noninterior_corner=cell_overflow,max_module_anchor_shift=max(moved,default=0),relocated_module_anchors=len(relocated),relocated_ids=relocated,
                       module_anchors=len(modules),domain_anchors=len(domains))

def interfaces(world):
    result={}; mainlands=world['mainlands']
    for a,land in mainlands.items():
        for p in land['ports']:
            b=p['peer']; key=pair_key(a,b)
            if key in result or not p['relation_ids']: continue
            back=next(q for q in mainlands[b]['ports'] if q['peer']==a)
            assert set(back['relation_ids'])==set(p['relation_ids'])
            start,end=p['point'],back['point']
            if a>b: start,end=end,start
            hits=[k for k,v in mainlands.items() if k not in (a,b) and covered_intervals(start,end,v['outline'])]
            result[key]=dict(endpoints=[start,end],third_mainlands=sorted(hits),
                             water_segments=water_segments(start,end,[v['outline'] for v in mainlands.values()]),
                             relation_ids=p['relation_ids'])
    return result

def objective_audit(layout):
    inputs=layout['pair_inputs']; candidates=layout['candidates']; fixed=candidates['fixed']['mainlands']
    keys=list(fixed); orig=[fixed[k]['center'] for k in keys]; radii={k:fixed[k]['radius'] for k in keys}
    max_r=max(r['relation_strength'] or 0 for r in inputs)
    max_s=max(r['s_gated'] or 0 for r in inputs)
    for r in inputs:
        terms=[(v/top,w) for v,top,w in [(r['relation_strength'],max_r,.65),(r['s_gated'],max_s,.35)] if v is not None and top]
        expected=sum(v*w for v,w in terms)/sum(w for _,w in terms) if terms else None
        assert (expected is None and r['affinity'] is None) or abs(expected-r['affinity'])<2e-8
    out={}
    for name,cand in candidates.items():
        coords=[cand['mainlands'][k]['center'] for k in keys]
        # Stored coordinates have nine-digit rounding, so hard feasibility can
        # differ by a few ulps; report the original solver record separately.
        loss={}
        for mode in ('affinity','balanced'):
            total,_,parts=objective(coords,orig,keys,inputs,radii,mode,slope=True)
            loss[mode]=dict(total=total,parts=parts)
        if name!='fixed':
            assert abs(loss[name]['total']-cand['solver']['objective'])<2e-8
            assert all(abs(v-cand['solver']['losses'][k])<2e-8 for k,v in loss[name]['parts'].items())
        out[name]=dict(solved=cand['solver']['solved'],objectives=loss,solver=cand['solver'])
    return dict(models=out,max_relation_strength=max_r,max_s_gated=max_s,
                weights={'relation':.65,'s_gated':.35},parameters=layout['parameters'])

def build_payload_274(authority,measurement,layout,contours):
    data=build_payload(authority,measurement,layout,contours)
    audit=objective_audit(layout); geometry={}
    for row in layout['pair_inputs']:
        a,b=row['region_ids']; pair=data['pairs']['continent'][pair_key(a,b)]
        pair['solver_input']={k:row[k] for k in ('affinity','s_gated','s_governed','s_lexical','relation_strength','broad_score','port_score','r_concentration','r_common','observed_domains','domain_pair_count')}
    for model,methods in data['worlds'].items():
        geometry[model]={}
        for method,world in methods.items():
            world['display_points'],info=hierarchy_positions(world,layout,data['positions'][model]['points'])
            world['display_interfaces']=interfaces(world)
            world['domain_display_geometry']='intersection_of_allocated_raster_cells_and_active_mainland_outline'
            info.update(interface_count=len(world['display_interfaces']),
                        third_mainland_crossings=sum(bool(r['third_mainlands']) for r in world['display_interfaces'].values()))
            geometry[model][method]=info
    data['audit274']=dict(version=VERSION,objective=audit,geometry=geometry)
    return data

def build(project,out):
    authority=project/'data/math_knowledge_graph.json'
    data=build_payload_274(authority,read(project/'audit_v271_SM/measurement.json'),
       read(project/'audit_v272_ML/layout_candidates.json'),read(project/'audit_v273_CG/contours.json'))
    out.mkdir(parents=True,exist_ok=True)
    template=Path(__file__).with_suffix('.html.in').read_text(encoding='utf8')
    assert template.count('__PAYLOAD__')==1
    (out/'world_experiment.html').write_text(template.replace('__PAYLOAD__',stable(data).decode().rstrip().replace('</','<\\/')),encoding='utf8',newline='\n')
    (out/'display_audit.json').write_bytes(stable(data['audit274']))
    assert sha256(authority.read_bytes()).hexdigest()==BASE
    return data

if __name__=='__main__':
    p=ArgumentParser();p.add_argument('project',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args();build(a.project,a.out)
