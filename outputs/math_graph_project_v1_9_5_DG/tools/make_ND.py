"""Generate the independent certificate corpus and the JSON-safe browser index."""
import hashlib
import json
from pathlib import Path

from logic_lab import parse
from nd_certificate import RULES, SYSTEM, VERSION, file_result

PROJECT = Path(__file__).resolve().parents[1]
SOURCE = "https://forallx.openlogicproject.org/bookml/A3.html"
DEFAULT_SCOPE = "指定形式判断的实例证书；知识节点的规则模式及一般性结论维持原审核等级。"


def ast(text):
    return json.loads(json.dumps(parse(text)))


def term(text):
    return ast(f"{text}={text}")[1]


def step(sid, rule, text, refs=(), scope=(), discharge=(), **params):
    return dict(step_id=sid, rule=rule, conclusion=ast(text), premises=list(refs), scope=list(scope),
                discharged_assumptions=list(discharge), variable_conditions=params,
                source_reference=SOURCE)


def fixtures():
    conn, eq, q = "FL-CONNECTIVES", "FL-EQUALITY", "FL-QUANTIFIER"

    def cert(name, alias, hypotheses, steps, target, note, constants=(), functions=None, relations=None):
        premises = [step(f"p{i}", "premise", f) for i, f in enumerate(hypotheses, 1)]
        return dict(schema_version="1.0", certificate_id=name, source_node_alias=alias,
                    target_statement=ast(target), logic_system=SYSTEM,
                    signature=dict(constants=list(constants), functions=functions or {}, relations=relations or {}),
                    assumptions={f"g{i}": ast(f) for i, f in enumerate(hypotheses, 1)},
                    derivation=premises + steps, root_step=steps[-1]["step_id"], checker_version=VERSION,
                    verification_scope=DEFAULT_SCOPE, written_route=note)

    yield cert("or-cases", conn, ["P|Q", "P->R", "Q->R"], [
        step("h1", "assume", "P", scope=["h1"]),
        step("l", "impE", "R", ["p2", "h1"], ["h1"]),
        step("h2", "assume", "Q", scope=["h2"]),
        step("r", "impE", "R", ["p3", "h2"], ["h2"]),
        step("out", "orE", "R", ["p1", "l", "r"], discharge=["h1", "h2"]),
    ], "R", "分别假设 P、Q，用各自的蕴含推出 R；∨E 同时撤销两个分支假设。", relations=dict.fromkeys("PQR", 0))

    yield cert("eq-predicate", eq, ["a=b", "P(a)"], [
        step("out", "eqE", "P(b)", ["p1", "p2"], direction="forward", positions=[[2, 0]]),
    ], "P(b)", "在 P(a) 的唯一参数位置由 a 替为 b。", ["a", "b"], relations={"P": 1})

    yield cert("eq-function", eq, ["a=b"], [
        step("reflexive", "eqI", "f(a)=f(a)"),
        step("out", "eqE", "f(a)=f(b)", ["p1", "reflexive"], direction="forward", positions=[[2, 2, 0]]),
    ], "f(a)=f(b)", "先反身得到 f(a)=f(a)，只替换等号右侧函数项内的参数。", ["a", "b"], {"f": 1})

    yield cert("eq-symmetry", eq, ["a=b"], [
        step("reflexive", "eqI", "a=a"),
        step("out", "eqE", "b=a", ["p1", "reflexive"], direction="forward", positions=[[1]]),
    ], "b=a", "从 a=a 选择左侧出现替换，显式导出对称实例。", ["a", "b"])

    yield cert("eq-rename", eq, ["a=y", "forall y. R(a,y)"], [
        step("out", "eqE", "forall z. R(y,z)", ["p1", "p2"], direction="forward", positions=[[2, 2, 0]]),
    ], "forall z. R(y,z)", "替换前改名内部绑定的 y，等式右侧的自由 y 仍然自由。", ["a"], relations={"R": 2})

    yield cert("forall-instance", q, ["forall x. P(x)"], [
        step("out", "forallE", "P(c)", ["p1"], term=term("c")),
    ], "P(c)", "用已声明常量 c 对全称命题实例化。", ["c"], relations={"P": 1})

    yield cert("forall-identity", q, [], [
        step("h", "assume", "P(k)", scope=["h"]),
        step("implication", "impI", "P(k)->P(k)", ["h"], discharge=["h"]),
        step("out", "forallI", "forall x. (P(x)->P(x))", ["implication"], parameter="k"),
    ], "forall x. (P(x)->P(x))", "先撤销 P(k)，再用不在外部前提与结论中的参数 k 全称化。", ["k"], relations={"P": 1})

    yield cert("exists-compose", q, ["exists x. P(x)", "forall x. (P(x)->Q(x))"], [
        step("h", "assume", "P(k)", scope=["h"]),
        step("specialize", "forallE", "P(k)->Q(k)", ["p2"], ["h"], term=term("k")),
        step("apply", "impE", "Q(k)", ["specialize", "h"], ["h"]),
        step("introduce", "existsI", "exists x. Q(x)", ["apply"], ["h"], term=term("k")),
        step("out", "existsE", "exists x. Q(x)", ["p1", "introduce"], discharge=["h"], parameter="k"),
    ], "exists x. Q(x)", "取局部见证 k，实例化全称蕴含并推出 Q(k)，用 ∃I 隐藏 k，再用 ∃E 撤销见证假设。", ["k"], relations={"P": 1, "Q": 1})

    yield cert("classical-excluded-middle", "FL-CLASSICAL", [], [
        step("h", "assume", "~(P|~P)", scope=["h"]),
        step("hp", "assume", "P", scope=["h", "hp"]),
        step("left", "orI", "P|~P", ["hp"], ["h", "hp"]),
        step("conflict", "notE", "bot", ["left", "h"], ["h", "hp"]),
        step("notp", "notI", "~P", ["conflict"], ["h"], ["hp"]),
        step("right", "orI", "P|~P", ["notp"], ["h"]),
        step("absurd", "notE", "bot", ["right", "h"], ["h"]),
        step("out", "RAA", "P|~P", ["absurd"], discharge=["h"]),
    ], "P|~P", "在 ¬(P∨¬P) 下由 P 得矛盾，撤销 P 得 ¬P，继而再得矛盾。最后用经典反证撤销外层假设。", relations={"P": 0})


def write_json(path, data):
    path.write_bytes((json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def index(directory, data, project=PROJECT):
    """Recheck the bytes used at publication and resolve links against the authority."""
    aliases = data["registry"]["alias_bindings"]
    nodes = {n["id"] for n in data["nodes"]}
    manifest = json.loads((directory / "manifest.json").read_bytes())
    checker_files = {name: digest(project / name) for name in ("tools/nd_certificate.py", "tools/logic_lab.py")}
    if (manifest["logic_system"] != SYSTEM or manifest["checker_version"] != VERSION
            or manifest["checker_files"] != checker_files or manifest["rules"] != sorted(RULES)):
        raise ValueError("stale checker provenance")
    entries = []
    for entry in manifest["certificates"]:
        name = entry["certificate_id"]
        if entry["file"] != name + ".json" or not name.replace("-", "").isalnum():
            raise ValueError("invalid certificate file name")
        path = directory / entry["file"]
        result = file_result(path)
        if result != entry["checker_result"] or result["status"] != "certificate_checked":
            raise ValueError(f"stale or rejected certificate {name}: {result}")
        cert = json.loads(path.read_bytes())
        node = cert["source_node_id"]
        if (cert["certificate_id"] != name or aliases.get(cert["source_node_alias"]) != node
                or node not in nodes or cert["verification_scope"] != DEFAULT_SCOPE):
            raise ValueError(f"invalid certificate attachment {name}")
        entries.append({**cert, "checker_result": result})
    if len({c["certificate_id"] for c in entries}) != len(entries):
        raise ValueError("duplicate certificate IDs")
    return dict(checker_version=VERSION, logic_system=SYSTEM, certificates=entries)


def main():
    folder = PROJECT / "formal_certificates"
    data = json.loads((PROJECT / "data/math_knowledge_graph.json").read_bytes())
    aliases = data["registry"]["alias_bindings"]
    entries = []
    for cert in fixtures():
        name = cert["certificate_id"]
        cert["source_node_id"] = aliases[cert["source_node_alias"]]
        path = folder / (name + ".json")
        write_json(path, cert)
        result = file_result(path)
        if result["status"] != "certificate_checked":
            raise ValueError(f"{name}: {result}")
        entries.append(dict(certificate_id=name, file=path.name, checker_result=result))
    write_json(folder / "manifest.json", dict(schema_version="1.0", logic_system=SYSTEM, checker_version=VERSION,
        rules=sorted(RULES), checker_files={name: digest(PROJECT / name) for name in ("tools/nd_certificate.py", "tools/logic_lab.py")},
        certificates=entries))
    index(folder, data)


if __name__ == "__main__":
    main()
