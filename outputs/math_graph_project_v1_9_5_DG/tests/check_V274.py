"""Regression for V2.7.4 presentation-only candidate. Run against frozen sources."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from math import floor, hypot, isclose
import json, sys, tempfile
PROJECT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(PROJECT/'tools'))
from world_v274 import build, covered_intervals, water_segments, inside
from world_v273 import BASE, positions

def read(p): return json.loads(p.read_bytes())

def run(out, use_shapely=False):
    layout=read(PROJECT/'audit_v272_ML/layout_candidates.json')
    parent=read(PROJECT/'audit_v273_CG/contours.json')
    graph=read(PROJECT/'data/math_knowledge_graph.json')
    assert sha256((PROJECT/'data/math_knowledge_graph.json').read_bytes()).hexdigest()==BASE
    assert (len(graph['nodes']),len(graph['relations']),sum(r['strict_eligible'] for r in graph['relations']),len(graph['catalog']['modules']))==(2584,6176,3391,281)
    data=build(PROJECT,out)
    assert data['stats']=={'continents':8,'nodes':2584,'relations':6176}
    h=layout['hierarchy']; old=positions(layout)
    assert len(data['levels']['domain'])==17 and len(data['levels']['module'])==281
    rows={ '|'.join(r['region_ids']):r for r in layout['pair_inputs']}
    assert len(rows)==28
    for key,row in rows.items():
        pair=data['pairs']['continent'][key]
        assert set(pair['links'])==set(row['relation_ids'])
        for field,value in pair['solver_input'].items():
            assert value==row[field]
    # Exact synthetic crossings, noncrossing, multiple disjoint obstacles.
    sq=[[.2,.2],[.4,.2],[.4,.4],[.2,.4]]
    sq2=[[.6,.2],[.8,.2],[.8,.4],[.6,.4]]
    a,b=[0,.3],[1,.3]
    assert [[round(x,9) for x in v] for v in covered_intervals(a,b,sq)]==[[.2,.4]]
    assert [[[round(x,9) for x in v] for v in seg] for seg in water_segments(a,b,[sq,sq2])]==[[a,[.2,.3]],[[.4,.3],[.6,.3]],[[.8,.3],b]]
    assert covered_intervals([0,0],[1,0],sq)==[]
    assert covered_intervals([.2,0],[0,.2],sq)==[]
    # A concave polygon can enter/leave twice.
    concave=[[.1,.1],[.9,.1],[.9,.9],[.6,.9],[.6,.4],[.4,.4],[.4,.9],[.1,.9]]
    assert [[round(x,9) for x in v] for v in covered_intervals([0,.5],[1,.5],concave)]==[[.1,.4],[.6,.9]]
    results=[]
    if use_shapely:
        from shapely.geometry import Polygon, Point, LineString, box
        from shapely.ops import unary_union
    for m,methods in data['worlds'].items():
        for k,w in methods.items():
            original=parent['models'][m][k]
            assert all(w[field]==original[field] for field in original)
            assert w['domain_display_geometry']=='intersection_of_allocated_raster_cells_and_active_mainland_outline'
            points=w['display_points']; info=data['audit274']['geometry'][m][k]
            moved=[]; n_domains=n_modules=0; domain_cells=0; polygons={}
            for land_id,land in w['mainlands'].items():
                assert points[land_id]==land['center']
                if use_shapely:
                    poly=Polygon(land['outline']); assert poly.is_valid; polygons[land_id]=poly
                part=land['interior_partition']; res=part['resolution']; seen=set()
                for did,block in part['domains'].items():
                    n_domains+=1
                    assert h['domains'][did]['mainland']==land_id
                    assert points[did]==block['seed'] and inside(points[did],land['outline'])
                    cells={tuple(c) for c in block['cells']}
                    assert not cells&seen; seen|=cells; domain_cells+=len(cells)
                    if use_shapely:
                        region=unary_union([box(i/res,j/res,(i+1)/res,(j+1)/res) for i,j in cells]).intersection(poly)
                        assert region.difference(poly).area<1e-12
                        assert region.covers(Point(points[did]))
                    coords=set()
                    for mid in h['domains'][did]['modules']:
                        n_modules+=1
                        assert h['modules'][mid]['domain']==did
                        p=points[mid]
                        assert (floor(p[0]*res),floor(p[1]*res)) in cells and inside(p,land['outline'])
                        assert tuple(p) not in coords; coords.add(tuple(p))
                        if use_shapely:
                            assert poly.contains(Point(p)) and region.covers(Point(p))
                        if p!=old[m]['points'][mid]:
                            moved.append(mid)
                            prev=old[m]['points'][mid]
                            assert (floor(prev[0]*res),floor(prev[1]*res)) not in cells or not inside(prev,land['outline'])
                assert len(seen)==part['sampled_land_cells']-part['unassigned']
            assert n_domains==17 and n_modules==281
            assert sorted(moved)==sorted(info['old_outside_ids'])==sorted(info['relocated_ids'])
            assert set(w['display_interfaces'])=={key for key,row in rows.items() if row['relation_ids']}
            hits=0
            for key,r in w['display_interfaces'].items():
                a,b=key.split('|'); p,q=r['endpoints']
                assert set(r['relation_ids'])==set(rows[key]['relation_ids'])
                assert p==next(v['point'] for v in w['mainlands'][a]['ports'] if v['peer']==b)
                assert q==next(v['point'] for v in w['mainlands'][b]['ports'] if v['peer']==a)
                if r['third_mainlands']: hits+=1
                for land_id,land in w['mainlands'].items():
                    if use_shapely:
                        original_line=LineString([p,q])
                        intersection=original_line.intersection(polygons[land_id])
                        if land_id not in (a,b):
                            assert (intersection.length>1e-8)==(land_id in r['third_mainlands'])
                    for s,t in r['water_segments']:
                        assert not covered_intervals(s,t,land['outline'])
                        if use_shapely:
                            assert LineString([s,t]).intersection(polygons[land_id]).length<1e-8
                if use_shapely:
                    expected=LineString([p,q]).difference(unary_union(list(polygons.values()))).length
                    actual=sum(hypot(s[0]-t[0],s[1]-t[1]) for s,t in r['water_segments'])
                    assert abs(expected-actual)<1e-8
            assert hits==info['third_mainland_crossings']
            results.append(dict(model=m,coast=k,domains=n_domains,modules=n_modules,domain_cells=domain_cells,
                relocated=len(moved),interfaces=len(w['display_interfaces']),third_crossings=hits))
    # Independently recompute losses without calling the original objective helper.
    max_r=max(r['relation_strength'] or 0 for r in rows.values())
    max_s=max(r['s_gated'] or 0 for r in rows.values())
    for r in rows.values():
        terms=[(v/top,w) for v,top,w in [(r['relation_strength'],max_r,.65),(r['s_gated'],max_s,.35)] if v is not None and top]
        expected=sum(v*w for v,w in terms)/sum(w for _,w in terms) if terms else None
        assert (expected is None and r['affinity'] is None) or isclose(expected,r['affinity'],abs_tol=2e-8)
    for m,candidate in layout['candidates'].items():
        lands=candidate['mainlands']; anchors=layout['candidates']['fixed']['mainlands']
        for kind in ('affinity','balanced'):
            sums=dict(affinity=0.,breadth=0.,anchor=0.)
            for r in rows.values():
                a,b=r['region_ids']; p,q=lands[a]['center'],lands[b]['center']
                distance=hypot(p[0]-q[0],p[1]-q[1])
                aff=r['affinity']; broad=r['broad_score']
                if aff is not None:
                    sums['affinity']+=(.25+.75*aff)*(1 if kind=='affinity' else .35)*(distance-(.23+.51*(1-aff)))**2
                if kind=='balanced' and broad:
                    target=max(lands[a]['radius']+lands[b]['radius']+.016,.26-.10*broad)
                    sums['breadth']+=1.65*broad*max(0,distance-target)**2
            if kind=='balanced':
                for k,land in lands.items():
                    sums['anchor']+=.42*sum((a-b)**2 for a,b in zip(land['center'],anchors[k]['center']))
            recorded=data['audit274']['objective']['models'][m]['objectives'][kind]
            for k,v in sums.items(): assert isclose(v,recorded['parts'][k],abs_tol=2e-8)
            assert isclose(sum(sums.values()),recorded['total'],abs_tol=2e-8)
            if m==kind: assert isclose(sum(sums.values()),candidate['solver']['objective'],abs_tol=2e-8)
    result={'status':'pass','combinations':results,'shapely_independent_geometry':use_shapely,'authority_sha256':BASE}
    print(json.dumps(result,ensure_ascii=False))
    return result

if __name__=='__main__':
    ap=ArgumentParser();ap.add_argument('--out',type=Path);ap.add_argument('--shapely',action='store_true')
    args=ap.parse_args()
    if args.out: run(args.out,args.shapely)
    else:
        with tempfile.TemporaryDirectory() as tmp: run(Path(tmp),args.shapely)
