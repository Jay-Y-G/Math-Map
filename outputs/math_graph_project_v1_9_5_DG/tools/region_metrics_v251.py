"""Independent content and graph measurements for the fixed V2.4 snapshot."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations
from math import log, sqrt
from pathlib import Path
import argparse
import json
import re

BASE = "b4336eae89bdd47def7be2e12c160b33f6c3dad8105e0a486472d84fefd20dee"
RAW_TYPES = ("logical_dependency", "definition_dependency", "equivalence", "generalization",
             "structural_correspondence", "application", "analogy", "concept_prerequisite",
             "refinement", "counterexample_to")
ROLES = {"object": 1.0, "structure": 1.0, "property": 1.0, "method": 1.0}
FIELD_ROLES = {"name": ("title-core candidate", 1.0), "statement": ("statement mention", .55),
               "hypotheses": ("assumption", .24)}
# All terms in a row share one feature ID. Noncapturing groups express reviewed lexical variants.
VOCABULARY = """
object|set|集合|集合论用语，泛用降权
object|function|函数|函数通称，泛用降权
object|logic|逻辑|逻辑通称，泛用降权
object|real|实数|实数对象，泛用降权
object|matrix|矩阵|矩阵对象
object|vector|向量空间|向量空间
object|operator|线性算子|线性算子
object|map|线性映射|线性映射
object|manifold|流形|流形，包含不同正则版本
object|group|群同态|群同态
object|measure|可测集|可测集合
object|random|随机变量|随机变量
object|graph|(?:有限图|连通图|二分图|无向图|有向图)|组合/图论对象
object|numbers|(?:素数|质数)|素数
object|series|(?:数项级数|幂级数|函数项级数)|级数对象
object|scheme|(?:仿射簇|仿射概形|素谱)|代数几何对象
object|pde|(?:偏微分方程|椭圆方程|热方程|波动方程)|偏微分方程类型入口
object|ode|(?:常微分方程|初值ODE|自治ODE)|常微分方程
object|sequence|数列|数列对象
object|ordinal|序数|集合论序数
object|cardinal|基数|集合论基数候选
object|formula|(?:合式公式|一阶公式|命题公式)|逻辑公式
structure|space_norm|赋范空间|需有范数
structure|metric|度量空间|度量结构
structure|topology|(?:拓扑空间|诱导拓扑)|拓扑结构
structure|inner|(?:内积空间|内积)|内积结构
structure|hilbert|Hilbert\\s*空间|内积空间完备的专名
structure|banach|Banach\\s*空间|赋范空间完备的专名
structure|basis|(?:线性基|正交基|向量空间的基)|线性基，排除拓扑基
structure|ring|(?:交换环|多项式环|商环|整环)|环结构
structure|finite_group|(?:有限群|有限\\s*p\\s*群)|有限群
structure|module|(?:子模|模同态|有限生成模)|代数模，排除模长及模数
structure|field|(?:分裂域|有序域|数域|域扩张)|代数域，排除区域和向量场
structure|bundle|(?:向量丛|切丛|余切丛|线丛)|向量丛相关结构
structure|sigma|(?:σ-代数|σ\\s*代数|sigma-代数)|σ-代数变体
structure|complex|(?:链复形|上链复形)|同调复形
structure|convex|凸集|凸集合
structure|model|(?:一阶结构|一阶模型|\\bTarski\\b)|语义模型，排除统计或数值模型
structure|markov|(?:Markov\\s*链|马尔可夫链)|离散 Markov 链
property|continuity|(?:一致连续|连续映射|连续函数)|连续性具体用语
property|compact|(?:紧致|紧性)|紧致性质，排除紧支撑
property|complete_metric|(?:柯西完备|完备度量|完备空间)|空间完备，排除逻辑完备
property|complete_logic|(?:逻辑完备|一阶完备|不完备性)|逻辑与元理论语境
property|convergence|(?:一致收敛|局部一致收敛|均匀收敛)|一致收敛别名
property|ortho|正交|正交性质
property|invertible|(?:可逆|非奇异)[矩阵映射算子]*|可逆性候选
property|smooth|光滑|光滑性
property|holomorphic|全纯|复可微性语境
property|integrable|(?:可积性|可积函数|一致可积)|可积性用语
property|limitlaw|(?:大数定律|中心极限定理)|概率极限定理
property|stability|(?:向后稳定|误差界|条件数)|数值稳定性，排除动力系统稳定
property|ca|(?:绝对连续|绝对连续性)|绝对连续性，保留不同具体对象待审
method|fourier|(?:Fourier|傅里叶)|Fourier 方法
method|projection|(?:正交投影|Hilbert投影)|正交投影
method|chain|(?:链式法则|切映射复合)|导数复合
method|diagonal|(?:对角化|Jordan\\s*(?:标准形|链|块)|Schur\\s*(?:分解|标准形))|线性算子分解，排除 Hahn–Jordan
method|fixed|(?:不动点|压缩映射)|迭代收缩与不动点
method|integral|(?:Lebesgue\\s*积分|Riemann\\s*积分|黎曼积分|勒贝格积分)|积分方法标签
method|derivative|(?:全微分|Fréchet\\s*导数|切映射)|微分与切映射
method|rank|(?:秩定理|矩阵秩|常秩)|秩用语
method|diff_forms|(?:微分形式|外微分|de\\s*Rham)|微分形式与相关方法
method|homology|(?:奇异同调|奇异上同调|胞腔同调)|拓扑中的同调方法
method|duality|(?:对偶空间|对偶锥|对偶问题|强对偶)|对偶粗标签，细语境留在证据
method|localize|(?:环的局部化|局部化的素理想|局部化与泛性质)|交换代数局部化
method|partition|分片单位|几何局部至整体方法
method|estimate|(?:Gronwall|Grönwall|Cauchy.{0,2}估计|Sobolev\\s*不等式)|常见关键估计
method|moments|(?:矩估计|期望|方差)|概率统计量
method|conditioning|条件期望|概率条件化
method|count|(?:生成函数|容斥原理|鸽巢原理)|计数方法
method|inversion|(?:Möbius\\s*反演|Mobius\\s*反演|莫比乌斯反演)|反演术语变体
method|numerical|(?:共轭梯度|预条件|有限元|Galerkin)|数值算法
method|proof|(?:自然演绎|归纳法|反证法)|证明方法
""".strip()
GENERIC = {"set", "function", "logic", "real"}
# Distinct features with a recorded coarse-to-fine vocabulary rule, not knowledge-graph edges.
PARENTS = {"hilbert": "inner", "banach": "space_norm", "operator": "map", "projection": "ortho"}


def load(path):
    return json.loads(Path(path).read_bytes())


def write(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":"),
                                    allow_nan=False) + "\n", encoding="utf8", newline="\n")


def authoritative(path):
    raw = Path(path).read_bytes()
    if sha256(raw).hexdigest() != BASE:
        raise ValueError("This experiment is frozen to the V2.4 authority")
    return json.loads(raw)


def schema():
    return [{"axis":a,"id":i,"pattern":p,"scope":s,"generic":i in GENERIC,"parent":PARENTS.get(i)}
            for a,i,p,s in map(split_vocab,VOCABULARY.splitlines())]


def split_vocab(line):
    axis, key, tail = line.split("|", 2)
    pattern, scope = tail.rsplit("|", 1)
    return axis, key, pattern, scope


def extract(nodes, vocab):
    patterns = [(f, re.compile(f["pattern"], re.I)) for f in vocab]
    result = {}
    for node in nodes:
        hits = []
        fields = [("name",node["name"]),("statement",node.get("statement","")),
                  ("hypotheses","；".join(node.get("hypotheses",[])))]
        for field, body in fields:
            if not isinstance(body,str) or not body:
                continue
            for feature, pattern in patterns:
                match = pattern.search(body)
                if match:
                    hits.append([feature["id"],field,match.start(),match.group(),
                                 body[max(0,match.start()-8):match.end()+8]])
        if hits:
            result[node["id"]] = hits
    return result


def metric_jaccard(a,b):
    keys = a.keys() | b.keys()
    den = sum(max(a.get(k,0), b.get(k,0)) for k in sorted(keys))
    return sum(min(a.get(k,0), b.get(k,0)) for k in sorted(keys))/den if den else None


def cosine(a,b):
    den = sqrt(sum(v*v for v in a.values()) * sum(v*v for v in b.values()))
    return sum(a[k]*b[k] for k in sorted(a.keys() & b.keys()))/den if den else None


def round7(value):
    return round(value,7) if value is not None else None


def entropy(counts):
    total = sum(counts.values())
    p = [x/total for x in counts.values()]
    return [round7(-sum(x*log(x) for x in p)), round7(sum(x*x for x in p))]


def relation_class(edge):
    key = edge["type"]
    if key in {"logical_dependency","definition_dependency"} and not edge["strict_eligible"]:
        return key + ":ordinary"
    return key


def pair_key(a,b):
    return f"{a},{b}" if a<b else f"{b},{a}"


def measure_level(regions, home, authority, hits, located, vocab):
    bins = {row["id"]:[] for row in regions}
    for node in authority["nodes"]:
        bins[home[node["id"]]].append(node)
    ordered = {r["id"]:i for i,r in enumerate(regions)}
    vocab_keys = {v["id"]:v for v in vocab}
    freq, profiles, structural = Counter(), [], []
    graph_degree = [0] * len(regions)
    strict_use = [Counter() for _ in regions]
    cross = defaultdict(list)
    for edge in authority["relations"]:
        a,b = ordered[home[edge["source"]]], ordered[home[edge["target"]]]
        if edge["strict_eligible"] and a != b:
            strict_use[b][edge["source"]] += 1
        if a == b or edge["type"] not in RAW_TYPES:
            continue
        graph_degree[a] += 1
        graph_degree[b] += 1
        cross[pair_key(a,b)].append((a,b,edge))

    for region in regions:
        members = bins[region["id"]]
        raw = Counter()
        for node in members:
            local = {}
            for feature,field,*_ in hits.get(node["id"],()):
                local[feature] = max(local.get(feature,0),FIELD_ROLES[field][1])
            raw.update(local)
        freq.update(raw.keys())
        profiles.append(raw)
        nontrivial = sum(bool(n.get("statement")) and n["statement_status"] not in
                         {"label_only","needs_clarification"} for n in members)
        structural.append(dict(id=region["id"],name=region["name"],parent=region.get("parent_domain"),
            population=len(members),statement_records=nontrivial,
            feature_nodes=sum(n["id"] in hits for n in members),home_ids=[n["id"] for n in members]))

    scaled, tfidf, expanded = [], [], []
    for i, raw in enumerate(profiles):
        n = max(1,structural[i]["population"])
        normalized = {key: value/n * (.15 if key in GENERIC else 1) for key,value in raw.items()}
        scaled.append(normalized)
        tfidf.append({key: value * (1+log((len(regions)+1)/(freq[key]+1))) for key,value in normalized.items()})
        layers = dict(normalized)
        for k,p in PARENTS.items():
            if k in normalized:
                layers[p] = max(layers.get(p,0),normalized[k]*.35)
        expanded.append(layers)
        structural[i].update(weighted_features={k:round7(v) for k,v in normalized.items()},graph_degree=graph_degree[i])

    use_freq = Counter(k for region in strict_use for k in region)
    upstream = [{k:log(1+v)/(1+log(use_freq[k]))/use_freq[k] for k,v in source.items()}
                for source in strict_use]
    upstream = [{k: w for k,w in row.items() if use_freq[k] != len(regions)} for row in upstream]
    rows, links = [], {}
    for a,b in combinations(range(len(regions)),2):
        key = pair_key(a,b)
        if not profiles[a] or not profiles[b]:
            sv = [None] * 5
        else:
            sa,sb = set(profiles[a]),set(profiles[b])
            sv = [len(sa&sb)/len(sa|sb),metric_jaccard(scaled[a],scaled[b]),
                  cosine(scaled[a],scaled[b]),cosine(tfidf[a],tfidf[b]),metric_jaccard(expanded[a],expanded[b])]
        axes = []
        for axis in ROLES:
            parts = [{k:v for k,v in scaled[i].items() if vocab_keys[k]["axis"] == axis} for i in (a,b)]
            axes.append(metric_jaccard(*parts) if all(parts) else None)
        na,nb = structural[a]["population"],structural[b]["population"]
        strength = spread = None
        if recorded := cross.get(key):
            sides = (Counter(),Counter())
            types = defaultdict(lambda:[0,0,0])
            statuses = Counter()
            ids, strict_ids, loc = [], [], []
            for left,right,edge in recorded:
                si = int(left != a)
                sides[si][edge["source"]] += 1
                sides[1-si][edge["target"]] += 1
                types[relation_class(edge)][2 if edge["type"]=="equivalence" else si] += 1
                statuses[edge["verification_status"]] += 1
                ids.append(edge["id"])
                if edge["strict_eligible"]:
                    strict_ids.append(edge["id"])
                    if edge["id"] in located:
                        loc.append(edge["id"])
            m = [len(side) for side in sides]
            ratios = [m[0]/na,m[1]/nb]
            spread = sqrt(ratios[0]*ratios[1])
            strength = len(ids)/sqrt(graph_degree[a]*graph_degree[b])
            links[key] = dict(ids=ids,types=dict(types),counts=m,ratios=list(map(round7,ratios)),
                participation=[dict(side) for side in sides],concentration=[entropy(side) for side in sides],
                strict=strict_ids,located=loc,statuses=dict(statuses),density=round7(len(ids)/(na*nb)))
        common = cosine(upstream[a],upstream[b]) if all(upstream[i] for i in (a,b)) else None
        rows.append([a,b,*map(round7,sv),*map(round7,axes),round7(strength),round7(spread),round7(common)])
    return dict(regions=structural,pairs=rows,recorded_links=links,
                shared_strict_source_profiles=[{k:round7(v) for k,v in p.items()} for p in upstream])


def build(graph, located):
    vocab = schema()
    hits = extract(graph["nodes"],vocab)
    modules = sorted(graph["catalog"]["modules"],key=lambda m:m["id"])
    module_domain = {m["id"]:m["parent_domain"] for m in modules}
    domains = sorted((d for d in graph["catalog"]["domains"] if d["id"] in module_domain.values()),
                     key=lambda d:d["id"])
    home = {n["id"]:next((m for m in n["catalog_memberships"] if not m.startswith("INT:")),
                         n["catalog_memberships"][0]) for n in graph["nodes"]}
    return dict(formula_version="v251-observations-1",authority_sha256=BASE, feature_schema=vocab,
        field_roles=FIELD_ROLES, node_feature_evidence=hits, evidence_status={
            "null":"missing observations for this channel, no inference of mathematical absence",
            "zero":"observed vectors have no matched feature, or channel explicitly zero"},
        cross_type_columns=["left-to-right","right-to-left","symmetric"], included_types=RAW_TYPES,
        columns=["i","j","s_jaccard","s_weighted","s_cosine","s_tfidf","s_hierarchy",
                 *("s_"+k for k in ROLES),"r1_degree","r2_breadth","r4_source_cosine"],
        module=measure_level(modules,home,graph,hits,located,vocab),
        domain=measure_level(domains,{n:module_domain[m] for n,m in home.items()},graph,hits,located,vocab))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("authority",type=Path)
    p.add_argument("located",type=Path)
    p.add_argument("output",type=Path)
    args = p.parse_args()
    write(args.output,build(authoritative(args.authority),set(args.located.read_text(encoding="utf8").splitlines())))


if __name__ == "__main__":
    main()
