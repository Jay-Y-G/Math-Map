"""V2.7.5 candidate decision layer; V274 geometry and authority remain frozen."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from itertools import combinations
from math import hypot, pi, sqrt
from pathlib import Path
from hashlib import sha256
from world_v274 import build_payload_274, read, stable, BASE, pair_key
from region_metrics_v251 import RAW_TYPES
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

VERSION='2.7.5-SPACE-DECISION'
AREA_BUDGETS=(.06,.12,.24) # independent illustrative design choices, unit square
AREA_SCHEMES=('inherited','breadth','equal')

def normalized(xs):
    s=sum(xs.values()); assert s>0
    return {k:v/s for k,v in xs.items()}

def decision(graph, layout, data):
    h=layout['hierarchy']; base={d:r['mainland'] for d,r in h['domains'].items()}
    alternative={**base,'dom:measure':'probability'}
    keys=sorted(layout['candidates']['fixed']['mainlands'])
    nd={n:h['modules'][r['module']]['domain'] for n,r in h['nodes'].items()}
    relations=graph['relations']; edges={e['id']:e for e in relations}
    mappings={}; baseline_pairs={pair_key(*r['region_ids']):set(r['relation_ids']) for r in layout['pair_inputs']}
    for name,owners in [('baseline',base),('measure_probability',alternative)]:
        stats={k:dict(domains=sorted(d for d,v in owners.items() if v==k),modules=[],nodes=0,endpoint_modules=set()) for k in keys}
        for m,r in h['modules'].items(): stats[owners[r['domain']]]['modules'].append(m)
        for d in nd.values(): stats[owners[d]]['nodes']+=1
        pairs={pair_key(a,b):[] for a,b in combinations(keys,2)}
        for e in relations:
            a,b=owners[nd[e['source']]],owners[nd[e['target']]]
            if a!=b and e['type'] in RAW_TYPES:
                pairs[pair_key(a,b)].append(e['id'])
                for n,k in [(e['source'],a),(e['target'],b)]: stats[k]['endpoint_modules'].add(h['nodes'][n]['module'])
        if name=='baseline': assert all(set(v)==baseline_pairs[k] for k,v in pairs.items())
        # Modules are catalog identities; nodes are records, not deduplicated theorem identities.
        for k,s in stats.items():
            s['modules'].sort(); s['module_count']=len(s['modules']); s['domain_count']=len(s['domains']);s['interface_module_count']=len(s.pop('endpoint_modules'))
        shares={
            'inherited':normalized({k:data['worlds']['fixed']['frontier']['mainlands'][k]['area'] for k in keys}),
            'breadth':{k:.5*stats[k]['module_count']/len(h['modules'])+.5*stats[k]['domain_count']/len(h['domains']) for k in keys},
            'equal':{k:1/len(keys) for k in keys}}
        pair_rows={}
        for k,ids in pairs.items():
            ids.sort(); old=baseline_pairs[k]
            pair_rows[k]=dict(ids=ids,count=len(ids),strict=sum(edges[i]['strict_eligible'] for i in ids),added_ids=sorted(set(ids)-old),removed_ids=sorted(old-set(ids)))
        variants=[]
        for model,c in layout['candidates'].items():
            centers={k:c['mainlands'][k]['center'] for k in keys}
            # Distance-weighted interface length proxy. Not a route or original optimization loss.
            lengths=sum(r['count']*hypot(*(a-b for a,b in zip(centers[k.split('|')[0]],centers[k.split('|')[1]]))) for k,r in pair_rows.items())
            for scheme,sh in shares.items():
                for budget in AREA_BUDGETS:
                    radii={k:sqrt(budget*sh[k]/pi) for k in keys}
                    def clearance(factor):
                        gap={pair_key(a,b):hypot(*(x-y for x,y in zip(centers[a],centers[b])))-factor*(radii[a]+radii[b]) for a,b in combinations(keys,2)}
                        margin={k:min(*centers[k],*(1-x for x in centers[k]))-factor*radii[k] for k in keys}
                        return dict(min_gap=min(gap.values()),min_margin=min(margin.values()),overlaps=sorted(k for k,v in gap.items() if v<0),water_gap_below_016=sorted(k for k,v in gap.items() if v<.016),outside=sorted(k for k,v in margin.items() if v<0))
                    # Uniform area growth +50%: radius grows sqrt(1.5), no relocation.
                    variants.append(dict(model=model,scheme=scheme,budget=budget,centers=centers,radii=radii,nominal_area=budget,nominal_water=1-budget,base=clearance(1),growth50=clearance(sqrt(1.5)),interface_distance_proxy=lengths))
        mappings[name]=dict(owners=owners,changed_domains=[d for d in sorted(base) if owners[d]!=base[d]],changed_modules=sorted(m for m,r in h['modules'].items() if owners[r['domain']]!=base[r['domain']]),changed_nodes=sorted(n for n,d in nd.items() if owners[d]!=base[d]),stats=stats,shares=shares,pairs=pair_rows,variants=variants)
    gaps={}
    for m,methods in data['worlds'].items():
        gaps[m]={}
        for coast,w in methods.items():
            land_area=0;unassigned=0
            for land in w['mainlands'].values():
                poly=Polygon(land['outline']); res=land['interior_partition']['resolution'];cells=[box(i/res,j/res,(i+1)/res,(j+1)/res) for b in land['interior_partition']['domains'].values() for i,j in b['cells']]
                land_area+=poly.area;unassigned+=poly.difference(unary_union(cells)).area
            gaps[m][coast]=dict(area=land_area,unassigned_area=unassigned,unassigned_fraction=unassigned/land_area)
    return dict(version=VERSION,authority_sha256=BASE,mappings=mappings,coast_gaps=gaps,area_budgets=AREA_BUDGETS,scope='circle budget proxy; fixed parent centers; no alternative coastline or solver run; nominal water excludes overlap/outside correction',raw_types=sorted(RAW_TYPES))

def build(project,out):
    authority=project/'data/math_knowledge_graph.json'; graph=read(authority);layout=read(project/'audit_v272_ML/layout_candidates.json')
    data=build_payload_274(authority,read(project/'audit_v271_SM/measurement.json'),layout,read(project/'audit_v273_CG/contours.json'))
    data['decision275']=decision(graph,layout,data)
    data['parents']={**{k:r['mainland'] for k,r in layout['hierarchy']['domains'].items()},**{k:r['domain'] for k,r in layout['hierarchy']['modules'].items()}}
    # Every raw authoritative edge, not only measurement-linked edges. Keep raw direction semantics and provenance.
    located={k for k,v in layout['relation_catalog'].items() if isinstance(v,dict) and v.get('located')}
    for e in graph['relations']:
        i=e['id'];data['edges'][i]=dict(source=e['source'],target=e['target'],strict=e['strict_eligible'],type=e['type'],directed=e.get('directed') is not False and e['type']!='equivalence',reason=e.get('reason',''),conditions=e.get('conditions',[]),verification_status=e.get('verification_status'),proof_id=e.get('proof_id'),formal_verified=e.get('formal_verified'),references=e.get('references',[]),source_record=e.get('source_record'),located=(i in located if i in layout['relation_catalog'] else None))
    # Additional all-record pair index, separately labelled; never changes original measurement counts.
    by_node={n['id']:n['module'] for n in data['nodes']}; all_pairs={k:defaultdict(list) for k in ('continent','domain','module')}
    for e in graph['relations']:
        a,b=by_node[e['source']],by_node[e['target']]
        for kind in ('module','domain','continent'):
            if kind!='module': a,b=data['parents'][a],data['parents'][b]
            all_pairs[kind][pair_key(a,b)].append(e['id'])
    data['all_pairs']={k:{p:sorted(ids) for p,ids in v.items()} for k,v in all_pairs.items()}
    out.mkdir(parents=True,exist_ok=True)
    template=Path(__file__).with_suffix('.html.in').read_text(encoding='utf8');assert template.count('__PAYLOAD__')==1
    (out/'world_experiment.html').write_text(template.replace('__PAYLOAD__',stable(data).decode().rstrip().replace('</','<\\/')),encoding='utf8',newline='\n')
    (out/'decision_data.json').write_bytes(stable(data['decision275']))
    assert sha256(authority.read_bytes()).hexdigest()==BASE
    return data
if __name__=='__main__':
    p=ArgumentParser();p.add_argument('project',type=Path);p.add_argument('out',type=Path);a=p.parse_args();build(a.project,a.out)
