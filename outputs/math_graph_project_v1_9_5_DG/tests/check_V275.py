"""V275 independent reaggregation, area/clearance and unchanged parent geometry checks."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from itertools import combinations
from pathlib import Path
from hashlib import sha256
from math import pi,sqrt,dist,isclose
import json,re,sys
from shapely.geometry import Polygon,box
from shapely.ops import unary_union
P=Path(__file__).resolve().parents[1];sys.path.insert(0,str(P/'tools'))
from world_v275 import build

def read(p):return json.loads(p.read_bytes())
def payload(p):return json.loads(re.search(r'<script id="payload" type="application/json">(.*?)</script>',p.read_text(encoding='utf8'),re.S).group(1))
def digest(p):return sha256(p.read_bytes()).hexdigest()
def close(a,b):assert isclose(a,b,abs_tol=1e-10,rel_tol=1e-10),(a,b)
def run(out):
 a=P/'data/math_knowledge_graph.json';g=read(a);l=read(P/'audit_v272_ML/layout_candidates.json');h=l['hierarchy'];
 assert digest(a)=='9d9ecd500d7d8bd163966db194e681c061a532355f2040ee2df554690256f936'
 assert (len(g['nodes']),len(g['relations']),sum(e['strict_eligible'] for e in g['relations']),len(h['modules']))==(2584,6176,3391,281)
 d=build(P,out);old=payload(P/'audit_v274_GD/world_experiment.html'); assert digest(P/'audit_v274_GD/world_experiment.html')=='3039e02985804f759183b5d7490031b71e3ae67a8eb9cede5e2e8d17ddc773c3'
 for k in ('worlds','positions','pairs','regions','levels','nodes','summary','stats','audit274'): assert d[k]==old[k],k
 graph_edges={e['id']:e for e in g['relations']};assert set(graph_edges)==set(d['edges'])
 for k,e in graph_edges.items():
  r=d['edges'][k];assert (r['source'],r['target'],r['strict'],r['type'])==(e['source'],e['target'],e['strict_eligible'],e['type'])
  assert r['directed']==(e.get('directed') is not False and e['type']!='equivalence')
  for field in ('conditions','references'):assert r[field]==e.get(field,[])
  for field in ('proof_id','verification_status','formal_verified','source_record'):assert r[field]==e.get(field)
 def node_owner(node,kind,owners):
  m=h['nodes'][node]['module'];domain=h['modules'][m]['domain'];return {'module':m,'domain':domain,'continent':owners[domain]}[kind]
 base={k:v['mainland'] for k,v in h['domains'].items()};report=d['decision275'];keys=sorted(set(base.values()))
 for kind,rows in d['all_pairs'].items():
  expected=defaultdict(list)
  for e in g['relations']:
   x,y=[node_owner(e[n],kind,base) for n in ('source','target')];expected['|'.join(sorted([x,y]))].append(e['id'])
  assert rows=={k:sorted(v) for k,v in expected.items()};assert sum(map(len,rows.values()))==6176
 # Use parent's actual type inclusion rather than assuming all relations are interface eligible.
 raw=set(report['raw_types']); baseline=l['pair_inputs'];assert all(set(row['relation_ids'])==set(report['mappings']['baseline']['pairs']['|'.join(row['region_ids'])]['ids']) for row in baseline)
 variants=0
 for name,c in report['mappings'].items():
  owners=c['owners'];assert owners==({**base,'dom:measure':'probability'} if name=='measure_probability' else base)
  assert sum(r['nodes'] for r in c['stats'].values())==2584;assert sum(r['module_count'] for r in c['stats'].values())==281;assert sum(r['domain_count'] for r in c['stats'].values())==17
  expected=defaultdict(list)
  for e in g['relations']:
   a,b=[node_owner(e[n],'continent',owners) for n in ('source','target')]
   if a!=b and e['type'] in raw:expected['|'.join(sorted([a,b]))].append(e['id'])
  for key,r in c['pairs'].items():
   assert r['ids']==sorted(expected[key]);assert r['strict']==sum(graph_edges[i]['strict_eligible'] for i in r['ids']);assert r['count']==len(r['ids'])
   prev=set(report['mappings']['baseline']['pairs'][key]['ids']);assert set(r['added_ids'])==set(r['ids'])-prev;assert set(r['removed_ids'])==prev-set(r['ids'])
  for k,s in c['stats'].items():
   assert s['nodes']==sum(node_owner(n['id'],'continent',owners)==k for n in g['nodes']);assert set(s['modules'])=={m for m,v in h['modules'].items() if owners[v['domain']]==k}
  for scheme,shares in c['shares'].items():
   close(sum(shares.values()),1)
   for k,v in shares.items():
    if scheme=='breadth': close(v,(c['stats'][k]['module_count']/281+c['stats'][k]['domain_count']/17)/2)
    if scheme=='equal':close(v,1/8)
  for v in c['variants']:
   variants+=1;centers=v['centers'];radii=v['radii'];assert centers=={k:l['candidates'][v['model']]['mainlands'][k]['center'] for k in keys};close(sum(pi*r*r for r in radii.values()),v['budget']);close(v['nominal_water']+v['nominal_area'],1)
   for k,r in radii.items():close(pi*r*r,v['budget']*c['shares'][v['scheme']][k])
   for key,factor in [('base',1),('growth50',sqrt(1.5))]:
    gaps={'|'.join((a,b)):dist(centers[a],centers[b])-factor*(radii[a]+radii[b]) for a,b in combinations(keys,2)}
    margins={k:min(centers[k][0],centers[k][1],1-centers[k][0],1-centers[k][1])-factor*radii[k] for k in keys}
    r=v[key];assert r['overlaps']==sorted(k for k,g in gaps.items() if g<0);assert r['outside']==sorted(k for k,g in margins.items() if g<0);assert r['water_gap_below_016']==sorted(k for k,g in gaps.items() if g<.016);close(r['min_gap'],min(gaps.values()));close(r['min_margin'],min(margins.values()))
   close(v['interface_distance_proxy'],sum(r['count']*dist(*[centers[k] for k in pair.split('|')]) for pair,r in c['pairs'].items()))
 for model,methods in old['worlds'].items():
  for coast,w in methods.items():
   area=missing=0
   for l in w['mainlands'].values():
    poly=Polygon(l['outline']);part=l['interior_partition'];res=part['resolution'];cells=[box(i/res,j/res,(i+1)/res,(j+1)/res) for r in part['domains'].values() for i,j in r['cells']]
    area+=poly.area;missing+=poly.area-poly.intersection(unary_union(cells)).area
   close(report['coast_gaps'][model][coast]['unassigned_fraction'],missing/area)
 assert variants==54
 result=dict(status='pass',authority_sha256=digest(P/"data/math_knowledge_graph.json"),all_relation_ids=len(d['edges']),pair_index_records_per_level=6176,decision_combinations=variants,unchanged_parent_sections=9,coast_gap_combinations=6,html_sha256=digest(out/'world_experiment.html'),decision_sha256=digest(out/'decision_data.json'))
 print(json.dumps(result,ensure_ascii=False));return result
if __name__=='__main__':
 p=ArgumentParser();p.add_argument('--out',type=Path,required=True);run(p.parse_args().out)
