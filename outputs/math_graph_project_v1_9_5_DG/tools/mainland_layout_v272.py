"""Experimental mainland positions and traceable multiscale hierarchy on one frozen graph."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations
from math import cos, hypot, pi, sin, sqrt
from pathlib import Path
import json
import random
import sys

from models_v252 import discover
from planar_v253 import CONTINENTS, DOMAINS
from region_metrics_v251 import RAW_TYPES

VERSION = 'V2.7.2-mainland-v1'
BASE = '9d9ecd500d7d8bd163966db194e681c061a532355f2040ee2df554690256f936'
SEED = 27212026
MAP_KEYS = ('fixed', 'affinity', 'balanced')
MARGIN = .035
GAP = .016
MAX_SHIFT = .09
ISOLATION = .26
LAYOUT_PARAMS = dict(seed=SEED, max_balanced_shift=MAX_SHIFT, land_edge_margin=MARGIN,
                     physical_gap=GAP, alignment_gap=ISOLATION,
                     affinity_weight={'relation':.65, 's_gated':.35},
                     port_max_weight=.42,
                     balanced_objective={'affinity':.35, 'breadth':1.65, 'anchor':.42})


def q(x):
    return round(x, 9) or 0.0


def canonical(value):
    if isinstance(value, float):
        return q(value)
    if isinstance(value, dict):
        return {k:canonical(v) for k,v in value.items()}
    if isinstance(value, (list, tuple)):
        return [canonical(v) for v in value]
    return value


def read(path):
    return json.loads(Path(path).read_bytes())


def write(path, data):
    path = Path(path)
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(json.dumps(data, ensure_ascii=False, sort_keys=True,
                               separators=(',', ':'), allow_nan=False)+'\n', encoding='utf8', newline='\n')


def observed_mean(xs):
    values = [x for x in xs if x is not None]
    return sum(values)/len(values) if values else None


def pairkey(a, b):
    return tuple(sorted((a,b)))


def dist(left, right):
    return hypot(right[0]-left[0], right[1]-left[1])


def unit(x, y):
    m = hypot(x,y)
    if m <= 1e-12:
        return (0.0, 0.0)
    return x/m,y/m


def native_slot(key, bound=.78):
    """Stable slots independent of insertion order; local, relative to the parent radius."""
    raw = sha256(f'{VERSION}|{SEED}|{key}'.encode()).digest()
    theta = 2*pi*int.from_bytes(raw[:8], 'big')/2**64
    radius = bound*sqrt(int.from_bytes(raw[8:16], 'big')/2**64)
    return radius*cos(theta), radius*sin(theta)


def primary(node):
    return next((m for m in node['catalog_memberships'] if not m.startswith('INT:')), node['catalog_memberships'][0])


def indexes(graph):
    modules = {m['id']:m for m in graph['catalog']['modules'] if m['parent_domain'] in DOMAINS}
    domains = {d['id']:d for d in graph['catalog']['domains'] if d['id'] in DOMAINS}
    nodes = {n['id']:n for n in graph['nodes']}
    node_module = {k:primary(n) for k,n in nodes.items()}
    if any(m not in modules for m in node_module.values()):
        raise ValueError('New domain identities require a separate provisional-classification decision.')
    return nodes, modules, domains, node_module


def make_hierarchy(graph, measurement, history):
    nodes, modules, domains, node_module = indexes(graph)
    home_nodes = defaultdict(list)
    for node, module in sorted(node_module.items()):
        home_nodes[module].append(node)
    home_modules = defaultdict(list)
    for module, row in sorted(modules.items()):
        home_modules[row['parent_domain']].append(module)
    old_ids = [row['id'] for row in measurement['levels']['domain']['regions']]
    old_sites = dict(zip(old_ids, history['D']['domain']['sites'], strict=True))
    steps = {k:native_slot(k, .76) for k in modules}
    samples = defaultdict(list)
    mod_level = measurement['levels']['module']
    columns = {name:i for i,name in enumerate(mod_level['columns'])}
    for pair in mod_level['pairs']:
        i,j = pair[:2]
        a,b = (mod_level['regions'][i]['id'], mod_level['regions'][j]['id'])
        if modules[a]['parent_domain'] != modules[b]['parent_domain']:
            continue
        score = pair[columns['s_gated']]
        if score is not None and score > 0:
            samples[a].append((score,b))
            samples[b].append((score,a))
    local = {}
    for module,(x,y) in sorted(steps.items()):
        nearby = sorted(samples[module], key=lambda item:(-item[0],item[1]))[:4]
        total = sum(s for s,_ in nearby)
        if total:
            vx = sum(s*(steps[k][0]-x) for s,k in nearby)/total
            vy = sum(s*(steps[k][1]-y) for s,k in nearby)/total
            if hypot(vx,vy):
                pull = min(.17,.075/hypot(vx,vy))
                x,y = x+pull*vx,y+pull*vy
        local[module] = (x,y)
    d_rows = {}
    for key, row in sorted(domains.items()):
        home = DOMAINS[key]
        _,cx,cy,w,h,_ = CONTINENTS[home]
        x,y = old_sites[key]
        dx,dy = 2*(x-cx)/w,2*(y-cy)/h
        factor = min(1,.78/hypot(dx,dy)) if hypot(dx,dy) else 1
        d_rows[key] = dict(mainland=home, label=row['name'], modules=home_modules[key],
                           local=(dx*factor,dy*factor))
    return dict(
        domains=d_rows,
        modules={k:dict(mainland=DOMAINS[v['parent_domain']], domain=v['parent_domain'], label=v['name'],
                        node_ids=home_nodes[k], local=local[k], initial_local=steps[k])
                 for k,v in sorted(modules.items())},
        nodes={k:dict(module=node_module[k], label=n['name'], alias=n['display_id'],
                      local=native_slot(k, .80)) for k,n in sorted(nodes.items())})


def initial_mainlands(hierarchy):
    out = {}
    old = {k:(cx/960,(cy+150)/960) for k,(_,cx,cy,_,_,_) in CONTINENTS.items()}
    for key,(label,_,_,width,height,color) in sorted(CONTINENTS.items()):
        nearest = min(dist(old[key],xy) for other,xy in old.items() if other!=key)
        ds = [k for k,r in hierarchy['domains'].items() if r['mainland']==key]
        ms = [k for k,r in hierarchy['modules'].items() if r['mainland']==key]
        out[key] = dict(center=old[key], radius=min(min(width,height)*.46/960,nearest*.43),
                        mass=sum(len(hierarchy['modules'][k]['node_ids']) for k in ms),
                        territory_weight=width*height/(960*960), label=label, color=color,
                        domains=ds, modules=ms)
    return out


def aggregate(graph, measurement, hierarchy, mainlands, located):
    """Aggregate typed direct relations separately from field affinity."""
    owner = {k:r['mainland'] for k,r in hierarchy['modules'].items()}
    module_by_node = {k:r['module'] for k,r in hierarchy['nodes'].items()}
    links = defaultdict(list)
    rel_index = {}
    for e in graph['relations']:
        a,b = owner[module_by_node[e['source']]],owner[module_by_node[e['target']]]
        if a == b or e['type'] not in RAW_TYPES:
            continue
        links[pairkey(a,b)].append(e)
        rel_index[e['id']] = dict(source=e['source'],target=e['target'],type=e['type'],
                                  strict_eligible=e['strict_eligible'],
                                  directed=(e['type']!='equivalence' and e.get('directed') is not False),
                                  located=e['id'] in located,
                                  verification_status=e.get('verification_status'))
    degrees = Counter()
    for (a,b),edges in links.items():
        degrees[a] += len(edges)
        degrees[b] += len(edges)

    level = measurement['levels']['domain']
    ix = {name:i for i,name in enumerate(level['columns'])}
    channels = ('s_lexical', 's_governed', 's_gated', 'r_common')
    cross_observations = defaultdict(list)
    for row in level['pairs']:
        u,v = [level['regions'][i]['id'] for i in row[:2]]
        a,b = DOMAINS[u],DOMAINS[v]
        if a!=b:
            cross_observations[pairkey(a,b)].append([row[ix[name]] for name in channels])

    rows = []
    for a,b in combinations(mainlands,2):
        edges = sorted(links.get((a,b),()),key=lambda e:e['id'])
        endpoint_usage = {a:Counter(),b:Counter()}
        endpoint_nodes = {a:set(),b:set()}
        dirs = [0,0]
        nonoriented = 0
        for e in edges:
            u,v = [module_by_node[e[k]] for k in ('source','target')]
            p,z = owner[u],owner[v]
            endpoint_usage[p][u] += 1
            endpoint_usage[z][v] += 1
            endpoint_nodes[p].add(e['source'])
            endpoint_nodes[z].add(e['target'])
            if rel_index[e['id']]['directed']:
                dirs[int(p!=a)] += 1
            else:
                nonoriented += 1
        n=len(edges)
        raw_strength = n/sqrt(degrees[a]*degrees[b]) if n else None
        constituent = cross_observations.get((a,b),[])
        obs = {name:observed_mean(v[i] for v in constituent) for i,name in enumerate(channels)}
        nobs = {name:sum(v[i] is not None for v in constituent) for i,name in enumerate(channels)}
        module_spread = [len(endpoint_usage[k])/len(mainlands[k]['modules']) for k in (a,b)]
        node_spread = [len(endpoint_nodes[k])/max(1,mainlands[k]['mass']) for k in (a,b)]
        broad = sqrt(sqrt(module_spread[0]*module_spread[1]*node_spread[0]*node_spread[1])) if n else None
        # HHI reflects concentration of actual sources/endpoints at module scale.
        hhi = [sum((value/n)**2 for value in endpoint_usage[k].values()) for k in (a,b)] if n else None
        concentration = sqrt(hhi[0]*hhi[1]) if n else None
        rows.append(dict(region_ids=[a,b], **obs, observed_domains=nobs, domain_pair_count=len(constituent),
                         relation_strength=raw_strength, module_participation=module_spread if n else None,
                         node_participation=node_spread if n else None, r_concentration=hhi,
                         broad_score=broad, port_score=(raw_strength*concentration if n else None),
                         port_modules={k:dict(sorted(endpoint_usage[k].items(),key=lambda x:(-x[1],x[0])))
                                       for k in (a,b)},
                         direction=dirs, nonoriented=nonoriented,
                         evidence={'strict':sum(e['strict_eligible'] for e in edges),
                                   'located':sum(e['strict_eligible'] and e['id'] in located for e in edges)},
                         relation_ids=[e['id'] for e in edges],
                         strict_relation_ids=[e['id'] for e in edges if e['strict_eligible']]))
    highest_strength=max((r['relation_strength'] or 0 for r in rows), default=0)
    max_s=max((r['s_gated'] or 0 for r in rows), default=0)
    for r in rows:
        strengths = (r['relation_strength'],r['s_gated'])
        maxes = (highest_strength,max_s)
        parts=[(value/top,w) for value,top,w in zip(strengths,maxes,(.65,.35),strict=True)
               if value is not None and top]
        r['affinity'] = sum(v*w for v,w in parts)/sum(w for _,w in parts) if parts else None
    return rows,rel_index


def feasible(centers, keys, radii):
    return (all(radii[k]+MARGIN <= c <= 1-radii[k]-MARGIN for k,p in zip(keys,centers,strict=True)
                for c in p)
            and all(dist(centers[i],centers[j]) >= radii[a]+radii[b]+GAP-1e-10
                    for (i,a),(j,b) in combinations(enumerate(keys),2)))


def objective(centers, originals, keys, pairs, radii, key, slope=False):
    grad = [[0.,0.] for _ in keys]
    total = dict(affinity=0.,breadth=0.,anchor=0.)
    slots = {name:i for i,name in enumerate(keys)}
    for row in pairs:
        a,b = row['region_ids']
        i,j = slots[a],slots[b]
        x,y = centers[j][0]-centers[i][0],centers[j][1]-centers[i][1]
        distance = max(1e-10,hypot(x,y))
        affinity = row['affinity']
        if affinity is not None:
            target = .23+.51*(1-affinity)
            weight = (.25+.75*affinity) * (1 if key=='affinity' else .35)
            error = distance-target
            total['affinity'] += weight*error**2
            scale = 2*weight*error/distance
        else:
            scale = 0
        broad = row['broad_score']
        if key=='balanced' and broad not in (None,0):
            target = max(radii[a]+radii[b]+GAP,ISOLATION-.10*broad)
            error = max(0,distance-target)
            weight = 1.65*broad
            total['breadth'] += weight*error**2
            scale += 2*weight*error/distance
        grad[i][0] -= scale*x
        grad[i][1] -= scale*y
        grad[j][0] += scale*x
        grad[j][1] += scale*y
    if key=='balanced':
        for i,(p,q0) in enumerate(zip(centers,originals,strict=True)):
            x,y=p[0]-q0[0],p[1]-q0[1]
            total['anchor'] += .42*(x*x+y*y)
            grad[i][0] += .84*x
            grad[i][1] += .84*y
    return (sum(total.values()),grad,total) if slope else sum(total.values())


def candidate_layout(mainlands, pair_inputs, key):
    """Solve position candidates under one classification and hard separation."""
    if key not in MAP_KEYS:
        raise ValueError(f'Unknown configuration {key}')
    keys = list(mainlands)
    radii = {k:mainlands[k]['radius'] for k in keys}
    originals = [mainlands[k]['center'] for k in keys]
    if not feasible(originals,keys,radii):
        raise ValueError('Historical preview envelopes do not fit')
    if key=='fixed':
        return dict(zip(keys, originals, strict=True)),dict(iterations=0,seed=SEED,solved=False)
    if key=='balanced':
        starts = [originals]
    else:
        # Raw mathematical stress is fitted without an anchor target or displacement cap.
        count = len(keys)
        start_circle = [(.5+.33*cos(2*pi*i/count),.5+.33*sin(2*pi*i/count)) for i in range(count)]
        rng = random.Random(SEED)
        starts = []
        for _ in range(7):
            trial = list(start_circle)
            rng.shuffle(trial)
            if feasible(trial,keys,radii):
                starts.append(trial)
        if not starts:
            raise ValueError('No feasible relative-position seed.')
    solutions=[]
    for candidates in starts:
        working = list(candidates)
        progress = 0
        for _ in range(180):
            value,gradient,_ = objective(working,originals,keys,pair_inputs,radii,key,slope=True)
            changed=False
            for step in (.17,.084,.041,.02,.009,.004,.002,.001,.0004):
                trial=[]
                for i,((x,y),(gx,gy)) in enumerate(zip(working,gradient,strict=True)):
                    low=radii[keys[i]]+MARGIN
                    tx=max(low,min(1-low,x-step*gx))
                    ty=max(low,min(1-low,y-step*gy))
                    if key=='balanced':
                        ax,ay=originals[i]
                        shift=hypot(tx-ax,ty-ay)
                        if shift > MAX_SHIFT:
                            tx,ty=ax+MAX_SHIFT*(tx-ax)/shift,ay+MAX_SHIFT*(ty-ay)/shift
                    trial.append((tx,ty))
                if feasible(trial,keys,radii) and objective(trial,originals,keys,pair_inputs,radii,key)+1e-10<value:
                    working=trial
                    changed=True
                    progress+=1
                    break
            if not changed:
                break
        total,_,parts=objective(working,originals,keys,pair_inputs,radii,key,slope=True)
        solutions.append((total,working,progress,parts))
    value,centers,iterations,losses=min(solutions,key=lambda s:(s[0],s[1]))
    return dict(zip(keys,centers,strict=True)),dict(iterations=iterations, seed=SEED, solved=True,
                                                  tried_seeds=len(starts), objective=value, losses=losses)


def gabriel(positions):
    """Plane graph of empty closed diameter disks, excluding boundary degeneracies."""
    links=set()
    for a,b in combinations(positions,2):
        x,y=positions[a]
        u,v=positions[b]
        if all((px-x)*(px-u)+(py-y)*(py-v)>1e-10
               for c,(px,py) in positions.items() if c not in (a,b)):
            links.add((a,b))
    return links


def crosses(a,b,c,d):
    def side(o,p,q0):
        return (p[0]-o[0])*(q0[1]-o[1])-(p[1]-o[1])*(q0[0]-o[0])
    return side(a,b,c)*side(a,b,d)<-1e-13 and side(c,d,a)*side(c,d,b)<-1e-13


def diagnostics(mainlands, pairs, centers, key):
    observed=sorted((r for r in pairs if r['broad_score'] not in (None,0)),
                    key=lambda row:(-row['broad_score'],row['region_ids']))
    preferred={tuple(r['region_ids']) for r in observed}
    strong={tuple(r['region_ids']) for r in observed[:len(mainlands)]}
    adj=gabriel(centers)
    n=len(centers)
    impossible=max(0,len(preferred)-max(0,3*n-6))
    def covered(demand):
        return dict(requested=len(demand), realized=len(demand&adj), unmet=[list(p) for p in sorted(demand-adj)])
    crossed=[]
    for p,z in combinations(sorted(strong),2):
        a,b=p
        c,d=z
        if len({a,b,c,d})==4 and crosses(centers[a],centers[b],centers[c],centers[d]):
            crossed.append([list(p),list(z)])
    move={k:dist(mainlands[k]['center'],centers[k]) for k in centers}
    gaps={pairkey(a,b):dist(centers[a],centers[b])-mainlands[a]['radius']-mainlands[b]['radius']
          for a,b in combinations(mainlands,2)}
    sections=dict(plane_adjacency=[list(p) for p in sorted(adj)],
                  all_broad=covered(preferred), top_n_broad=covered(strong),
                  top_n_straight_crossings=crossed, graph_euler_lower_bound_unmet=impossible,
                  minimum_envelope_gap=min(gaps.values()), maximum_displacement=max(move.values()),
                  mean_displacement=sum(move.values())/len(move), displacement=move,
                  broad_gap=sum(gaps[tuple(r['region_ids'])]*r['broad_score'] for r in observed)/
                            max(1e-10,sum(r['broad_score'] for r in observed)))
    sections['affinity_stress'] = objective(list(centers.values()),[mainlands[k]['center'] for k in centers],
        list(centers),pairs,{k:r['radius'] for k,r in mainlands.items()},'affinity')
    return sections


def plot_interfaces(centers, rows, hierarchy):
    broad_cut=sorted(r['broad_score'] for r in rows if r['broad_score'] is not None)
    broad_cut=broad_cut[len(broad_cut)//2] if broad_cut else 1
    port_cut=sorted(r['port_score'] for r in rows if r['port_score'] is not None)
    port_cut=port_cut[len(port_cut)//2] if port_cut else 1
    output=[]
    for r in rows:
        if not r['relation_ids']:
            continue
        a,b=r['region_ids']
        p,z=centers[a],centers[b]
        nx,ny=unit(z[0]-p[0],z[1]-p[1])
        mode=('mixed' if r['broad_score']>=broad_cut and r['port_score']>=port_cut else
              'broad' if r['broad_score']>=broad_cut else 'concentrated' if r['port_score']>=port_cut else 'weak')
        vectors=[]
        for i,(home,base) in enumerate(zip((a,b),((nx,ny),(-nx,-ny)),strict=True)):
            modules = r['port_modules'][home]
            sum_weights = sum(modules.values())
            if not sum_weights:
                vectors.append(base)
                continue
            vx=vy=0.
            for mid,n in modules.items():
                m=hierarchy['modules'][mid]
                dx,dy=hierarchy['domains'][m['domain']]['local']
                mx,my=m['local']
                vx += n*(.7*dx+.3*mx)
                vy += n*(.7*dy+.3*my)
            weight=.42*r['r_concentration'][i]/sum_weights
            vectors.append(unit(base[0]+weight*vx,base[1]+weight*vy))
        output.append({**r,'port_vectors':vectors, 'mode':mode,
                       'distance':dist(p,z), 'status':'existing_registry_crossing'})
    return output


def communities(measurement, hierarchy):
    level=measurement['levels']['module']
    score=level['columns'].index('affinity_balanced')
    edges=[[r[0],r[1],r[score] or 0] for r in level['pairs']]
    groups=discover(level,edges,k=6,seed=SEED)
    ids=[m['id'] for m in level['regions']]
    mapped=[[ids[i] for i in group] for group in groups['groups']]
    return {**groups,'groups':mapped,
            'mixed_classification_groups':sum(len({hierarchy['modules'][m]['mainland'] for m in group})>1
                                             for group in mapped),
            'identity_effect':'none'}


def graph_path(project):
    return project/'data/math_knowledge_graph.json' if (project/'data/math_knowledge_graph.json').is_file() else project/'math_knowledge_graph.json'


def build(project, measurement, *, graph=None):
    project=Path(project)
    actual=graph_path(project).read_bytes()
    if sha256(actual).hexdigest()!=BASE:
        raise ValueError('Authority is not the frozen V2.6.6 data baseline.')
    if measurement.get('authority_sha256')!=BASE:
        raise ValueError('Measurement is not bound to the frozen authority.')
    override = graph is not None
    g=json.loads(actual) if graph is None else graph
    history=read(project/'audit_v256_SR/maps.json')
    located=set((project/'audit_v266_KI/located_ids.txt').read_text(encoding='utf8').splitlines())
    hierarchy=make_hierarchy(g,measurement,history)
    mainlands=initial_mainlands(hierarchy)
    rows,catalog=aggregate(g,measurement,hierarchy,mainlands,located)
    if not override:
        measured={rid for link in measurement['levels']['domain']['recorded_links'].values() for rid in link['ids']}
        if not catalog.keys()<=measured:
            raise ValueError('Layout trace includes non-measured relations.')
    computed={}
    for name in MAP_KEYS:
        centers,run=candidate_layout(mainlands,rows,name)
        computed[name]=dict(mainlands={k:{**r,'center':centers[k]} for k,r in mainlands.items()},
                            interfaces=plot_interfaces(centers,rows,hierarchy), diagnostics=diagnostics(mainlands,rows,centers,name),
                            solver=run)
    return canonical(dict(version=VERSION,authority_sha256=BASE, perturbation=override,
        parameters=LAYOUT_PARAMS,candidates=computed,hierarchy=hierarchy,relation_catalog=catalog,
        pair_inputs=rows, exploratory_communities=communities(measurement,hierarchy),
        scope='Inherited experimental identities; use coordinates for geography only.'))


if __name__ == '__main__':
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('project',type=Path)
    ap.add_argument('measurement',type=Path)
    ap.add_argument('output',type=Path)
    args=ap.parse_args()
    write(args.output,build(args.project,read(args.measurement)))
