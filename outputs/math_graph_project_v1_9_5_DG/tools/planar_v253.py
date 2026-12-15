"""Experimental planar maps. Geographic keys never change the mathematical catalog."""
from collections import defaultdict
from math import cos, hypot, pi, sin, sqrt
from pathlib import Path
import argparse
import copy
import json
import random

from region_metrics_v251 import authoritative, build as measure, load, write
SEED = 25132026
# Fixed candidate anchors and reserved area, independent of current population.
CONTINENTS = {
    "foundation": ("基础",268,126,186,102,"#bba5d8"),
    "algebra": ("代数与结构",454,114,163,94,"#b6cc9c"),
    "number": ("数论",639,115,122,85,"#e2c183"),
    "space": ("空间与形状",159,275,202,157,"#9eced0"),
    "analysis": ("分析与变化",488,294,394,228,"#a9cfac"),
    "finite": ("组合与离散",794,236,139,110,"#d8b1a2"),
    "probability": ("概率与统计",776,390,173,107,"#bdc9eb"),
    "computation": ("数值与优化",324,471,242,105,"#ecc4a2"),
}
DOMAINS = {
    "dom:math":"foundation","dom:logic":"foundation",
    "dom:algebra":"algebra","dom:linear":"algebra","dom:number":"number",
    "dom:topology":"space","dom:geometry":"space","dom:combinatorics":"finite",
    "dom:probability":"probability","dom:numerical":"computation","dom:optimization":"computation",
    "dom:analysis":"analysis","dom:measure":"analysis","dom:complex":"analysis",
    "dom:ode":"analysis","dom:functional":"analysis","dom:harmonic":"analysis",
}
VARIANTS = ("A","B","C","D","C25","C75","B_no_r4","D_no_R2","D_no_R3")


def configs():
    return {"seed":SEED,"anchor":.72,"iterations":22,"facing_limit":.085,
            "variant_keys":VARIANTS,"continent_anchors":CONTINENTS,
            "synthetic":"a single duplicate feature profile in the sparsest eligible inhabited module, three test strict edges"}


def coast(cx,cy,w,h,seed):
    # The angular order and reserved radial gap give one coastline per continent.
    rng=random.Random(seed)
    outline=[]
    for i in range(26):
        t=2*pi*i/26
        q=.94+.04*cos(3*t)+.06*sin(5*t)+rng.uniform(-.025,.025)
        outline.append((cx+w*.5*q*cos(t),cy+h*.5*q*sin(t)))
    return outline


def clip(poly,nx,ny,c):
    result=[]
    if not poly:
        return result
    p=poly[-1]
    da=p[0]*nx+p[1]*ny-c
    for q in poly:
        db=q[0]*nx+q[1]*ny-c
        if (da<=0) != (db<=0):
            t=da/(da-db)
            result.append((p[0]+t*(q[0]-p[0]),p[1]+t*(q[1]-p[1])))
        if db<=0:
            result.append(q)
        p,da=q,db
    return result


def polygon_area(points):
    return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(points,points[1:]+points[:1])))/2


def cells(sites, radius, polygon):
    result=[]
    # Weighted Voronoi power distance shares one exact bisector per pair.
    for i,(x,y) in enumerate(sites):
        region=list(polygon)
        for j,(u,v) in enumerate(sites):
            if i!=j:
                c=(u*u+v*v-x*x-y*y+radius[i]-radius[j])/2
                region=clip(region,u-x,v-y,c)
        result.append(region)
    return result


def seeded(homes, frames):
    initial=[None]*len(homes)
    grouped=defaultdict(list)
    for i,key in enumerate(homes):
        grouped[key].append(i)
    for key,inds in grouped.items():
        _,cx,cy,w,h,_=frames[key]
        cols=max(1,int(sqrt(len(inds)*1.6)+.3))
        rows=(len(inds)+cols-1)//cols
        for ix,i in enumerate(inds):
            row,col=divmod(ix,cols)
            initial[i]=(cx+w*.61*((col+.5)/cols-.5),cy+h*.62*((row+.5)/rows-.5))
    return initial,grouped


def d_pair(row):
    return row[5] or 0,row[-2] or 0,row[-1] or 0


def coordinate_layout(data, formulas, homes, frames, variant, scope):
    anchors,groups=seeded(homes,frames)
    positions=list(anchors)
    adjacency=[[] for _ in homes]
    for row,other in zip(data["pairs"],formulas["configs"].get(variant,formulas["configs"]["C"])["scores"]):
        a,b=row[:2]
        if variant.startswith("D"):
            content,breadth,_=d_pair(row)
            internal=homes[a]==homes[b]
            value=content if internal else (0 if variant=="D_no_R2" else breadth)
            link=data["recorded_links"].get(f"{a},{b}")
            sides=link["concentration"] if link and not internal and variant!="D_no_R3" else [[0,0],[0,0]]
            # The more diffuse end yields less toward a single gateway. Raw direction stays in the link.
            factors=[.6+.4*side[1] for side in sides] if not internal and variant!="D_no_R3" else [1,1]
        else:
            value=other[2]
            factors=[1,1]
        if value:
            adjacency[a].append((b,value*factors[0]))
            adjacency[b].append((a,value*factors[1]))
    choices=[sorted(rows,key=lambda p:(-p[1],p[0]))[:8] for rows in adjacency]
    for _ in range(22):
        updated=[]
        for i,(ax,ay) in enumerate(anchors):
            neighbors=choices[i]
            total=sum(w for _,w in neighbors)
            if not total:
                updated.append((ax,ay))
                continue
            _,cx,cy,w,h,_=frames[homes[i]]
            nx=sum(positions[j][0]*v for j,v in neighbors)/total
            ny=sum(positions[j][1]*v for j,v in neighbors)/total
            # Soft pull under a fixed anchor envelope prevents crowding and preserves territory.
            fraction=.085 if scope=="domain" else .028
            if scope=="domain":
                fraction/=max(1,sqrt(len(groups[homes[i]]))*.7)
            updated.append((ax+max(-w*fraction,min(w*fraction,(nx-ax)*.28)),
                            ay+max(-h*fraction,min(h*fraction,(ny-ay)*.28))))
        positions=updated
    return anchors,positions,groups


def make_map(data,formulas,homes,frames,variant,scope):
    anchors,sites,groups=coordinate_layout(data,formulas,homes,frames,variant,scope)
    polys=[None]*len(homes)
    outlines={}
    for c,indices in groups.items():
        name,x,y,w,h,color=frames[c]
        shore=coast(x,y,w,h,SEED+sum(map(ord,c)))
        outlines[c]={"polygon":shore,"label":name,"color":color,"anchor":[x,y]}
        local=[sites[i] for i in indices]
        power=[0]*len(indices)  # Equal weight. Geography is independent of node count.
        for i,poly in zip(indices,cells(local,power,shore)):
            if len(poly)<3 or polygon_area(poly)<1:
                raise ValueError(f"Lost territory {scope} {variant} {i}")
            polys[i]=poly
    return dict(homes=homes,anchors=anchors,sites=sites,polygons=polys,outlines=outlines)


def layout(m,x):
    dom=m["domain"]
    domain_homes=[DOMAINS[r["id"]] for r in dom["regions"]]
    modules=m["module"]
    module_homes=[r["parent"] for r in modules["regions"]]
    module_frames={}
    for i,region in enumerate(dom["regions"]):
        # Independent focus view magnifies the selected official domain and its
        # module geometry, preserving identity instead of reallocating modules.
        color=CONTINENTS[domain_homes[i]][-1]
        module_frames[region["id"]]=(region["name"],460,258,805,420,color)
    views={}
    for variant in VARIANTS:
        domain=make_map(dom,x["levels"]["domain"],domain_homes,CONTINENTS,variant,"domain")
        # The focus frames overlap by design, so apply only domain-local links and
        # include cross-domain influence through the world map.
        module_level={**modules,"pairs":[r for r in modules["pairs"] if module_homes[r[0]]==module_homes[r[1]]]}
        local_configs={k:{**v,"scores":[r for r in v["scores"] if module_homes[r[0]]==module_homes[r[1]]]}
                       for k,v in x["levels"]["module"]["configs"].items()
                       if k in VARIANTS or k=="C"}
        focus=make_map(module_level,{"configs":local_configs},module_homes,module_frames,variant,"module")
        views[variant]={"domain":domain,"module":focus}
    return views


def distances(reference,case,level):
    points=[hypot(a-c,b-d) for (a,b),(c,d) in zip(reference[level]["sites"],case[level]["sites"])]
    return {"mean":round(sum(points)/len(points),5),"max":round(max(points),5)}


def perturb(m,graph,loc):
    graph=copy.deepcopy(graph)
    module=min((v for v in m["module"]["regions"] if v["feature_nodes"] and v["population"]>=3),
               key=lambda r:(r["population"],r["id"]))
    source=next(n for n in graph["nodes"] if n["id"] in module["home_ids"]
                and n["id"] in m["node_feature_evidence"])
    node={**source,"id":"simulation:node","display_id":"simulation:node","catalog_memberships":[module["id"]]}
    graph["nodes"].append(node)
    peers=[r for r in m["domain"]["regions"] if r["id"]!=module["parent"] and r["population"]][:3]
    for i,peer in enumerate(peers):
        graph["relations"].append({"id":f"simulation:edge:{i}","source":peer["home_ids"][0],
            "target":node["id"],"type":"logical_dependency","strict_eligible":True,"verification_status":"simulation"})
    return measure(graph,loc),{"module":module["id"],"clone":source["id"],"peer_domains":[r["id"] for r in peers],
                               "size_delta_nodes":1,"size_delta_edges":3,"fictional_fixture":True}


def render_payload(m,x,maps,graph):
    # Keep the browser artifact compact while retaining original endpoints.
    nodes={n["id"]:{"label":n["name"],"display":n["display_id"]} for n in graph["nodes"]}
    edges={e["id"]:{k:e[k] for k in ("source","target","type","strict_eligible","conditions","verification_status")}
           for e in graph["relations"]}
    levels={}
    feature_labels={v["id"]:v["scope"] for v in m["feature_schema"]}
    for label in ("domain","module"):
        level=m[label]
        models=x["levels"][label]["configs"]
        kept={i for link in level["recorded_links"].values() for i in link["ids"]}
        levels[label]={
            "regions":[{
                **{k:r[k] for k in ("id","name","parent","population","feature_nodes","statement_records","weighted_features")},
                "examples":{feature:[ident,field,token,context] for ident in reversed(r["home_ids"])
                    for feature,field,_,token,context in reversed(m["node_feature_evidence"].get(ident,[]))}
            } for r in level["regions"]],
            "pairs":level["pairs"],"links":level["recorded_links"],
            "scores":{model:[item[2] for item in models[model]["scores"]] for model in ("A","B","C","C25","C75","B_no_r4")}}
        if label=="domain": used=set(kept)
        else: used.update(kept)
    edge_slice={k:edges[k] for k in sorted(used)}
    node_slice=nodes
    return dict(authority=m["authority_sha256"],columns=m["columns"],levels=levels,maps=maps,
                edges=edge_slice,nodes=node_slice,examples=x["examples"],weights=x["r_weights"],feature_labels=feature_labels,
                formula=x["formula_version"],sensitivity=x["levels"]["module"]["sensitivity"],
                community_summary={k:len(p["groups"]) for k,p in x["community_runs"].items()},
                community_overlap=x["community_coassignment_vs_C6"])


def build(m,x,graph,located):
    maps=layout(m,x)
    altered,fixture=perturb(m,graph,located)
    # D reads the multichannel rows directly, so no combined scores are needed here.
    delta=coordinate_layout(altered["domain"],{"configs":{"C":{"scores":[None]*len(altered["domain"]["pairs"])}}},
           maps["D"]["domain"]["homes"],CONTINENTS,"D","domain")[1]
    added={"domain":{"sites":delta}}
    summary={"formula_version":"v253-planar-1","config":configs(),"fixture":fixture,
             "domain_displacement":{k:distances(maps["D"],v,"domain") for k,v in maps.items()},
             "module_displacement":{k:distances(maps["D"],v,"module") for k,v in maps.items()},
             "one_node_displacement":distances(maps["D"],added,"domain")}
    return summary,maps


def main():
    parser=argparse.ArgumentParser()
    for name in ("authority","measurements","experiments","located","layouts","html"):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    m,x=load(args.measurements),load(args.experiments)
    graph=authoritative(args.authority)
    summary,maps=build(m,x,graph,set(args.located.read_text(encoding="utf8").splitlines()))
    write(args.layouts,{"summary":summary,"maps":maps})
    payload=render_payload(m,x,maps,graph)
    payload["metrics"]=summary
    template=Path(__file__).with_suffix(".html.in").read_text(encoding="utf8")
    packed=json.dumps(payload,ensure_ascii=False,separators=(",",":"),allow_nan=False).replace("<","\\u003c")
    if template.count("%%DATA%%")!=1:
        raise ValueError("Invalid HTML template")
    args.html.write_text(template.replace("%%DATA%%",packed),encoding="utf8",newline="\n")


if __name__=="__main__":
    main()
