"""Compare formula families and discover exploratory module communities."""
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
import argparse
import random

from region_metrics_v251 import authoritative, load, measure_level, write

DEFAULT = {"r1":.55,"r2":.30,"r4":.15}
CONFIG_VERSION = "v252-models-1"
SEED = 2512026
S_VARIANTS = ("jaccard","weighted","cosine","tfidf","hierarchy")


def scores(row, variant="tfidf", r_weights=DEFAULT):
    a,b,*_ = row
    s = row[2+S_VARIANTS.index(variant)]
    r_channels = dict(zip(DEFAULT,row[-3:]))
    # Null remains in the measurement layer. Zero is an explicit, conservative
    # attraction surrogate in this experiment, never an imputed fact.
    r = sum(w*(r_channels[k] or 0) for k,w in r_weights.items())
    return a,b,s or 0,r


def compare_models(level):
    configs = {"A":{"alpha":1},"B":{"alpha":0},"C":{"alpha":.5}}
    for alpha in (.25,.75):
        configs[f"C{int(100*alpha)}"] = {"alpha":alpha}
    for name in S_VARIANTS:
        if name != "tfidf":
            configs["A_"+name] = {"alpha":1,"variant":name}
    for k in DEFAULT:
        remain = 1-DEFAULT[k]
        configs["B_no_"+k] = {"alpha":0,"r_weights":{key:w/remain for key,w in DEFAULT.items() if key!=k}}
    outputs, neighbors = {}, {}
    n = len(level["regions"])
    for name, config in configs.items():
        alpha = config["alpha"]
        w = [[a,b,round(alpha*s+(1-alpha)*r,7)] for a,b,s,r in (
            scores(row,config.get("variant","tfidf"),config.get("r_weights",DEFAULT)) for row in level["pairs"])]
        adjacency = [[] for _ in range(n)]
        for a,b,x in w:
            if x > 0:
                adjacency[a].append((b,x)); adjacency[b].append((a,x))
        neighbors[name] = [[i for i,_ in sorted(lst,key=lambda q:(-q[1],q[0]))[:5]] for lst in adjacency]
        outputs[name] = {"config":config,"scores":w}
    sensitivity = {}
    for target, baseline in (("C25","C"),("C75","C"),
                             *((name,"A") for name in outputs if name.startswith("A_")),
                             *((name,"B") for name in outputs if name.startswith("B_no_"))):
        nb1,nb2 = neighbors[target],neighbors[baseline]
        unions = [len(set(a)|set(b)) for a,b in zip(nb1,nb2)]
        stable = [len(set(a)&set(b))/u for a,b,u in zip(nb1,nb2,unions) if u]
        sensitivity[target] = {"reference":baseline,"count":len(stable),
                               "mean_top5_jaccard":round(sum(stable)/len(stable),7) if stable else None}
    channels = [[row[0],row[1],row[5],row[-2],row[-1],
                 level["recorded_links"].get(f"{row[0]},{row[1]}",{}).get("concentration")]
                for row in level["pairs"]]
    return dict(configs=outputs, d_channels=channels, sensitivity=sensitivity,
                d_columns=["i","j","content_tfidf","breadth","common_prerequisite","interface_entropy_hhi"])


def discover(level, model, k, seed):
    """Weighted label propagation on the undirected k-nearest-neighbor union."""
    n = len(level["regions"])
    candidate = [[] for _ in range(n)]
    for a,b,w in model:
        if w:
            candidate[a].append((b,w)); candidate[b].append((a,w))
    adj = [dict() for _ in range(n)]
    for a,row in enumerate(candidate):
        for b,w in sorted(row,key=lambda x:(-x[1],x[0]))[:k]:
            adj[a][b] = adj[b][a] = w
    labels = list(range(n))
    rng = random.Random(seed)
    order = list(range(n))
    for attempt in range(60):
        rng.shuffle(order)
        changes = 0
        for i in order:
            votes = Counter()
            for j,w in adj[i].items():
                votes[labels[j]] += w
            if not votes:
                continue
            head = min(votes,key=lambda c:(-votes[c],c))
            if votes[head] > votes[labels[i]] + 1e-12:
                labels[i] = head
                changes += 1
        if not changes:
            break
    groups = defaultdict(list)
    for i,label in enumerate(labels):
        groups[label].append(i)
    return dict(k=k,seed=seed,iterations=attempt+1,converged=not changes,
                groups=sorted(groups.values(),key=lambda g:(-len(g),g[0])))


def community_overlap(a,b):
    def co_group(x):
        return {pair for row in x["groups"] for pair in combinations(row,2)}
    left,right = co_group(a),co_group(b)
    return round(len(left&right)/len(left|right),7) if left|right else None


COHORTS = (
    ("calculus","数学分析",lambda m,d:m.startswith("AN:") and d=="dom:analysis"),
    ("functional","泛函分析",lambda m,d:m.startswith("FA:")),
    ("linear","线性代数",lambda m,d:d=="dom:linear"),
    ("algebra","抽象代数",lambda m,d:d=="dom:algebra"),
    ("topology","拓扑学",lambda m,d:d=="dom:topology"),
    ("geometry","微分几何",lambda m,d:d=="dom:geometry"),
    ("fourier","Fourier 与调和分析",lambda m,d:m.startswith("HA:")),
    ("pde","偏微分方程",lambda m,d:m.startswith("PDE:")),
    ("measure","测度论",lambda m,d:d=="dom:measure"),
    ("probability","概率与统计",lambda m,d:d=="dom:probability"),
    ("set","公理化集合论",lambda m,d:m.startswith("SET:")),
    ("comb","组合与图论",lambda m,d:d=="dom:combinatorics"),
    ("number","数论",lambda m,d:d=="dom:number"),
    ("oda","其他正式区",lambda m,d:True),
)
EXAMPLES = (("calculus","functional"),("linear","algebra"),("linear","functional"),
            ("topology","geometry"),("fourier","pde"),("measure","probability"),
            ("set","topology"),("set","algebra"),("comb","number"))


def examples(data):
    regions = [{"id":key,"name":name} for key,name,_ in COHORTS]
    cohort_modules = {key:[] for key,_,_ in COHORTS}
    home = {}
    for module in data["module"]["regions"]:
        cohort = next(c for c,_,accept in COHORTS if accept(module["id"],module["parent"]))
        cohort_modules[cohort].append(module["id"])
        home.update({node:cohort for node in module["home_ids"]})
    # Full source locator set supplied separately; examples must include formerly internal module edges.
    return regions, home, cohort_modules


def build(data,graph,located):
    levels = {name:compare_models(data[name]) for name in ("module","domain")}
    module = levels["module"]["configs"]
    communities = {name:discover(data["module"],module[model]["scores"],k,seed)
                   for name,model,k,seed in (("C6","C",6,SEED),("C10","C",10,SEED),
                       ("A6","A",6,SEED),("B6","B",6,SEED),("C6_seed2","C",6,SEED+1))}
    coop = {name:community_overlap(communities["C6"],group) for name,group in communities.items()}
    regions, home, source_modules = examples(data)
    cohorts = measure_level(regions,home,graph,data["node_feature_evidence"],located,data["feature_schema"])
    names = {r["id"]:i for i,r in enumerate(cohorts["regions"])}
    keys = {tuple(sorted((names[a],names[b]))) for a,b in EXAMPLES}
    shown = []
    for row in cohorts["pairs"]:
        a,b = row[:2]
        if (a,b) in keys:
            ids = [regions[i]["id"] for i in (a,b)]
            link = cohorts["recorded_links"].get(f"{a},{b}")
            shown.append(dict(group=ids, names=[regions[i]["name"] for i in (a,b)],
                population=[cohorts["regions"][i]["population"] for i in (a,b)],
                modules=[source_modules[key] for key in ids], measurements=row, recorded_link=link))
    return dict(formula_version=CONFIG_VERSION,authority_sha256=data["authority_sha256"],seed=SEED,
        r_weights=DEFAULT, null_layout_surrogate=0,levels=levels,community_runs=communities,
        community_coassignment_vs_C6=coop,examples=shown)


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("authority",type=Path)
    p.add_argument("measurements",type=Path)
    p.add_argument("located",type=Path)
    p.add_argument("output",type=Path)
    args=p.parse_args()
    write(args.output,build(load(args.measurements),authoritative(args.authority),
                           set(args.located.read_text(encoding="utf8").splitlines())))
