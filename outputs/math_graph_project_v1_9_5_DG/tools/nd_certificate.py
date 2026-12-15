"""Executable FL natural-deduction subset. Uses the original FL tuple AST."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from logic_lab import alpha, constants, fv, substitute, variables

VERSION = "1.0.0"
SYSTEM = "classical-fol-nd-fl-subset"
RULES = {
    "premise": (0, ()), "assume": (0, ()),
    "andI": (2, ()), "andE": (1, ()), "orI": (1, ()), "orE": (3, ()),
    "impI": (1, ()), "impE": (2, ()), "notI": (1, ()), "notE": (2, ()),
    "RAA": (1, ()), "botE": (1, ()), "eqI": (0, ()),
    "eqE": (2, ("direction", "positions")),
    "forallE": (1, ("term",)), "existsI": (1, ("term",)),
    "forallI": (1, ("parameter",)), "existsE": (2, ("parameter",)),
}
DISCHARGE = {"impI": 1, "notI": 1, "RAA": 1, "orE": 2, "existsE": 1}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def identifier(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z_][A-Za-z_0-9-]{0,79}", value)


def signature(raw):
    require(isinstance(raw, dict) and set(raw) == {"constants", "functions", "relations"}, "invalid signature")
    cs = raw["constants"]
    require(isinstance(cs, list) and all(identifier(c) for c in cs) and len(set(cs)) == len(cs), "invalid constants")
    for key, minimum in (("functions", 1), ("relations", 0)):
        table = raw[key]
        require(isinstance(table, dict), "invalid symbol table")
        require(all(identifier(k) and type(n) is int and minimum <= n <= 32 for k, n in table.items()), "invalid symbol arity")
    require(not set(cs) & raw["functions"].keys(), "constant and function symbols overlap")
    return raw


def ast(value, sig, sort="formula", depth=0):
    """Validate the JSON spelling and the term/formula sorts before using FL helpers."""
    require(depth <= 48, "AST nesting limit")
    require(isinstance(value, list) and value and isinstance(value[0], str), "expected tagged AST array")
    tag = value[0]

    def children(*sorts):
        require(len(value) == 1 + len(sorts), "wrong AST arity")
        return tuple(ast(child, sig, s, depth + 1) for child, s in zip(value[1:], sorts))

    if sort == "term" and tag in ("var", "const"):
        require(len(value) == 2 and identifier(value[1]), "invalid variable or constant")
        require(tag == "var" or value[1] in sig["constants"], "undeclared constant")
        return tuple(value)
    if (sort, tag) in (("term", "fun"), ("formula", "pred")):
        require(len(value) == 3 and identifier(value[1]) and isinstance(value[2], list), "invalid symbol application")
        table = sig["functions" if tag == "fun" else "relations"]
        require(table.get(value[1]) == len(value[2]), "undeclared symbol or wrong arity")
        return tag, value[1], tuple(ast(t, sig, "term", depth + 1) for t in value[2])
    if sort == "formula":
        if tag in ("forall", "exists"):
            require(len(value) == 3 and identifier(value[1]), "invalid binder")
            return tag, value[1], ast(value[2], sig, depth=depth + 1)
        shapes = {"bot": (), "eq": ("term", "term"), "not": ("formula",),
                  "and": ("formula", "formula"), "or": ("formula", "formula"),
                  "imp": ("formula", "formula")}
        if tag in shapes:
            return tag, *children(*shapes[tag])
    raise ValueError("invalid " + sort + " constructor: " + tag)


def equal(a, b):
    return alpha(a) == alpha(b)


def instance(formula, term):
    return substitute(formula[2], formula[1], term)


def equality_instance(formula, source, target, positions):
    """Abstract selected free occurrences as a single fresh variable, then substitute."""
    require(isinstance(positions, list) and positions, "eqE requires selected term positions")
    require(all(isinstance(p, list) and p and all(type(i) is int and i >= 0 for i in p)
                for p in positions), "invalid eqE position")
    selected = {tuple(p) for p in positions}
    require(len(selected) == len(positions), "duplicate eqE positions")
    used = variables(formula) | variables(source) | variables(target)
    k = 0
    while f"x{k}" in used:
        k += 1
    placeholder = f"x{k}"
    visited = set()

    def term(t, path, bound):
        if path in selected:
            require(t == source, "selected term does not match equality source")
            require(not fv(t) & bound, "selected term depends on a bound variable")
            visited.add(path)
            return ("var", placeholder)
        if t[0] == "fun":
            return t[0], t[1], tuple(term(x, path + (2, i), bound) for i, x in enumerate(t[2]))
        return t

    def walk(f, path=(), bound=frozenset()):
        tag = f[0]
        if tag == "pred":
            return tag, f[1], tuple(term(t, path + (2, i), bound) for i, t in enumerate(f[2]))
        if tag == "eq":
            return tag, term(f[1], path + (1,), bound), term(f[2], path + (2,), bound)
        if tag in ("forall", "exists"):
            return tag, f[1], walk(f[2], path + (2,), bound | {f[1]})
        return tag, *(walk(child, path + (i,), bound) for i, child in enumerate(f[1:], 1))

    pattern = walk(formula)
    require(visited == selected, "position missing, overlapping, or outside a term")
    return substitute(pattern, placeholder, target)


def verify(cert):
    """Verify the derivation against the declared sequent. Ignore stored result claims."""
    require(isinstance(cert, dict) and cert.get("schema_version") == "1.0", "unsupported schema")
    require(cert["checker_version"] == VERSION and cert["logic_system"] == SYSTEM, "checker version or logic system mismatch")
    require(identifier(cert["certificate_id"]), "invalid certificate ID")
    sig = signature(cert["signature"])
    target = ast(cert["target_statement"], sig)
    require(isinstance(cert["assumptions"], dict) and all(identifier(k) for k in cert["assumptions"]), "invalid global assumptions")
    assumptions = {k: ast(v, sig) for k, v in cert["assumptions"].items()}
    steps = cert["derivation"]
    require(isinstance(steps, list) and 0 < len(steps) <= 1000, "invalid derivation length")
    known = {}

    for step in steps:
        require(isinstance(step, dict), "invalid proof step")
        sid = step["step_id"]
        try:
            require(identifier(sid) and sid not in known and sid not in assumptions, "invalid or duplicate step ID")
            rule = step["rule"]
            require(isinstance(rule, str) and rule in RULES, "unsupported rule " + str(rule))
            arity, keys = RULES[rule]
            params = step["variable_conditions"]
            require(isinstance(params, dict) and set(params) == set(keys), "wrong rule parameters")
            conclusion = ast(step["conclusion"], sig)
            refs, scope, discharge = (step[k] for k in ("premises", "scope", "discharged_assumptions"))
            for items in (refs, scope, discharge):
                require(isinstance(items, list) and all(identifier(x) for x in items), "invalid reference list")
            require(len(refs) == arity, "wrong premise count")
            require(len(discharge) == DISCHARGE.get(rule, 0) and len(set(discharge)) == len(discharge), "wrong discharge count or repeated label")
            require(all(r in known for r in refs), "unknown, forward, or cyclic premise reference")
            require(len(scope) <= 80, "scope nesting limit")
            scope = tuple(scope)
            if rule == "assume":
                require(scope and scope[-1] == sid, "local assumption must introduce its own scope")
                outer = scope[:-1]
            else:
                outer = scope
            for i, label in enumerate(outer):
                require(label in known and known[label][2] == "assume" and known[label][1] == outer[:i + 1],
                        "invalid lexical assumption scope")
            premises = [known[r] for r in refs]
            formulas = [p[0] for p in premises]
            branch_count = len(discharge)
            direct = premises[:arity - branch_count]
            branches = premises[arity - branch_count:]
            require(all(scope[:len(s)] == s for _, s, _ in direct), "premise outside lexical scope")
            for label, (_, branch_scope, _) in zip(discharge, branches):
                require(label in known and known[label][2] == "assume" and branch_scope == scope + (label,),
                        "discharge must cite a direct child branch conclusion")
            hypotheses = [known[d][0] for d in discharge]

            def expect(condition, message="premise or conclusion does not match rule"):
                require(condition, message)

            def fresh(parameter, *excluded):
                expect(identifier(parameter) and parameter in sig["constants"], "parameter must be a declared constant")
                context = [*assumptions.values(), *(known[label][0] for label in outer), *excluded]
                expect(all(parameter not in constants(f) for f in context), "eigenparameter not fresh in exterior assumptions, major premise, or conclusion")
                return ("const", parameter)

            a = conclusion
            if rule == "premise":
                expect(any(equal(a, f) for f in assumptions.values()), "premise absent from declared global assumptions")
            elif rule == "andI":
                expect(a[0] == "and" and equal(a[1], formulas[0]) and equal(a[2], formulas[1]))
            elif rule == "andE":
                expect(formulas[0][0] == "and" and any(equal(a, f) for f in formulas[0][1:]))
            elif rule == "orI":
                expect(a[0] == "or" and any(equal(f, formulas[0]) for f in a[1:]))
            elif rule == "orE":
                major, left, right = formulas
                expect(major[0] == "or" and all(equal(h, f) for h, f in zip(hypotheses, major[1:])),
                       "orE branch assumptions do not match the disjuncts")
                expect(equal(left, a) and equal(right, a), "orE branch conclusions differ")
            elif rule == "impI":
                expect(a[0] == "imp" and equal(a[1], hypotheses[0]) and equal(a[2], formulas[0]))
            elif rule == "impE":
                arrow, arg = formulas
                expect(arrow[0] == "imp" and equal(arrow[1], arg) and equal(arrow[2], a))
            elif rule == "notI":
                expect(a[0] == "not" and equal(a[1], hypotheses[0]) and formulas[0] == ("bot",))
            elif rule == "notE":
                expect(a == ("bot",) and equal(formulas[1], ("not", formulas[0])))
            elif rule == "RAA":
                expect(formulas[0] == ("bot",) and equal(hypotheses[0], ("not", a)))
            elif rule == "botE":
                expect(formulas[0] == ("bot",))
            elif rule == "eqI":
                expect(a[0] == "eq" and a[1] == a[2])
            elif rule == "eqE":
                eqn, formula = formulas
                direction = params["direction"]
                expect(eqn[0] == "eq" and direction in ("forward", "reverse"), "eqE requires an equality and explicit direction")
                s, t = eqn[1:] if direction == "forward" else eqn[:0:-1]
                expect(equal(a, equality_instance(formula, s, t, params["positions"])),
                       "eqE result differs from the capture-avoiding replacement")
            elif rule in ("forallE", "existsI"):
                quantified, result = (formulas[0], a) if rule == "forallE" else (a, formulas[0])
                expect(quantified[0] == ("forall" if rule == "forallE" else "exists") and
                       equal(result, instance(quantified, ast(params["term"], sig, "term"))),
                       "quantifier instance differs from capture-avoiding substitution")
            elif rule == "forallI":
                term = fresh(params["parameter"], a)
                expect(a[0] == "forall" and equal(formulas[0], instance(a, term)), "invalid universal introduction instance")
            elif rule == "existsE":
                major, branch = formulas
                term = fresh(params["parameter"], major, a)
                expect(major[0] == "exists" and equal(hypotheses[0], instance(major, term)), "invalid existential witness hypothesis")
                expect(equal(branch, a), "existential branch conclusion differs")
            known[sid] = conclusion, scope, rule
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"{sid}: {exc}") from exc

    root = cert["root_step"]
    require(root == steps[-1]["step_id"], "root must be the final step")
    actual, scope, _ = known[root]
    require(not scope, "root retains a local assumption")
    require(equal(actual, target), "root does not prove the declared target")
    return {"status": "certificate_checked", "checker_version": VERSION, "logic_system": SYSTEM,
            "step_count": len(steps), "rules_used": sorted({s["rule"] for s in steps})}


def file_result(path):
    raw = Path(path).read_bytes()
    try:
        require(len(raw) <= 1_000_000, "input size limit")
        result = verify(json.loads(raw, object_pairs_hook=unique_object))
    except (ValueError, TypeError, KeyError, RecursionError) as exc:
        result = {"status": "rejected", "error": str(exc)}
    return {**result, "sha256": hashlib.sha256(raw).hexdigest()}


def unique_object(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate JSON key")
    return obj


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("certificate", nargs="+", type=Path)
    results = [{"file": str(p), **file_result(p)} for p in parser.parse_args().certificate]
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return int(any(r["status"] != "certificate_checked" for r in results))


if __name__ == "__main__":
    sys.exit(main())
