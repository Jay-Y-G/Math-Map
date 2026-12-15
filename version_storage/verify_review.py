"""Standalone checks for the lightweight review kit. Python 3.11+, no extra dependencies."""
import argparse
from collections import defaultdict, deque
import hashlib
import json
from pathlib import Path

def canonical_hash(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,
                                    separators=(",",":")).encode("utf8")).hexdigest()

def file_hash(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file,"sha256").hexdigest()

def load(path):
    return json.loads(path.read_bytes())

def index(rows):
    result={r["id"]:r for r in rows}
    if len(result)!=len(rows):
        raise ValueError("Duplicate stable ID")
    return result

def strict(rows):
    return {r["id"]:r for r in rows if r.get("strict_eligible") is True}

def closures(node_ids,relations):
    ancestors={i:(set(),set()) for i in node_ids}
    indegree=dict.fromkeys(node_ids,0)
    children=defaultdict(list)
    for e in relations.values():
        s,t=e["source"],e["target"]
        if s not in indegree or t not in indegree:
            raise ValueError(f"Missing strict endpoint: {e['id']}")
        indegree[t]+=1
        children[s].append((t,e["id"]))
    queue=deque(i for i in indegree if not indegree[i])
    seen=0
    while queue:
        i=queue.popleft()
        seen+=1
        for j,r in children[i]:
            ancestors[j][0].update(ancestors[i][0]|{i})
            ancestors[j][1].update(ancestors[i][1]|{r})
            indegree[j]-=1
            if not indegree[j]:
                queue.append(j)
    if seen!=len(node_ids):
        raise ValueError("Strict dependency cycle")
    return ancestors

def closure_changes(old_nodes,new_nodes,old_edges,new_edges):
    before=closures(old_nodes,old_edges)
    after=closures(new_nodes,new_edges)
    result={}
    for i in sorted(old_nodes&new_nodes):
        a,b=before[i],after[i]
        if a!=b:
            result[i]=dict(nodes_added=sorted(b[0]-a[0]),nodes_removed=sorted(a[0]-b[0]),
                           relations_added=sorted(b[1]-a[1]),relations_removed=sorted(a[1]-b[1]))
    return result

def fingerprints(graph):
    return {k:{i:canonical_hash(r) for i,r in sorted(index(graph[k]).items())} for k in ("nodes","relations")}

def diff_hashes(old,new):
    changes={}
    for key in ("nodes","relations"):
        a,b=old[key],new[key]
        changes[key]=dict(added=sorted(b.keys()-a.keys()),deleted=sorted(a.keys()-b.keys()),
                          modified=sorted(i for i in a.keys()&b.keys() if a[i]!=b[i]))
    return changes

def evidence_check(graph,items,required):
    nodes=index(graph["nodes"])
    edges=index(graph["relations"])
    refs={r["id"] for r in graph.get("references",[])}
    reviews={r["id"]:r for k,a in graph.items() if k.startswith("audit_") and isinstance(a,dict)
             for r in a.get("records",[]) if isinstance(r,dict) and "id" in r}
    bound=set()
    def statement_hash(n):
        return canonical_hash({key:n[key] for key in ("statement","hypotheses")})
    def statement_version(node, claimed_hash):
        if claimed_hash==statement_hash(node):
            return node
        entry=graph.get("audit_v216_CO",{}).get("editorial_statement_history",{}).get(node["id"])
        if entry is None and node.get("display_id")=="PR-CS":
            entry=graph.get("audit_v223_BC",{}).get("statement_corrections",{}).get(node["id"])
            assert entry and entry["kind"]=="equality_scope_correction"
        else:
            assert entry and entry["kind"]=="editorial_scope_only"
        previous=entry["previous"]
        assert entry["current_sha256"]==statement_hash(node) and previous["hypotheses"]==node["hypotheses"]
        assert claimed_hash==entry["previous_sha256"]==statement_hash(previous)
        return {**node,**previous}
    for item in items.values():
        for record in item["records"]:
            e=edges[record["relation_id"]]
            history=graph.get("audit_v2_CORE",{}).get("historical_pending_relation_versions",{}).get(e["id"])
            if history and record.get("step_id") is None and record.get("verification_level")=="pending_step_review":
                assert (history["id"],history["source"],history["target"])==(e["id"],e["source"],e["target"])
                assert canonical_hash(history)==e["relation_revision"]["prior_hash"]
                e=history
            historical=next((h[e["id"]] for layer in ("audit_v215_TF","audit_v217_AR","audit_v220_SA")
                             if e["id"] in (h:=graph.get(layer,{}).get("historical_proof_relations",{}))),None)
            obsolete=historical and any(x["digest"]==canonical_hash(record) for x in historical["bindings"])
            if obsolete:
                prior=historical["previous"]
                assert canonical_hash(prior)==historical["previous_sha256"]==e["relation_revision"]["prior_hash"]
                assert all(prior[k]==e[k] for k in ("id","source","target"))
                e=prior
            assert (e["source"],e["target"],e["strict_eligible"],e["conditions"]) == (
                    record["source_id"],record["target_id"],record["strict_eligible"],record["conditions"])
            assert e["id"] in reviews[record["review_id"]]["entity_ids"]
            assert set(record["evidence_refs"])<=refs
            target=statement_version(nodes[e["target"]],record["target_statement_hash"])
            source_id,sep,source_hash=record["source_version_id"].partition("@")
            assert sep and source_id==e["source"]
            statement_version(nodes[e["source"]],source_hash)
            if record.get("step_id") is None:
                continue
            route=item["routes"][record["route_id"]]
            step=route["steps"][record["step_id"]]
            value=target
            assert route["target_id"]==e["target"]
            if step["path"][0]=="proofs":
                assert value["proofs"][step["path"][1]]["route_id"]==record["route_id"]
                assert e["type"]=="logical_dependency"
            else:
                assert step["path"]==["statement"] and e["type"]=="definition_dependency"
            for part in step["path"]:
                value=value[part]
            assert canonical_hash(value)==route["content_hash"]
            start=step["offset"]
            assert value[start:start+len(step["text"])]==step["text"]
            assert canonical_hash(step["text"])==record["step_text_hash"]
            if not obsolete:
                bound.add(e["id"])
    if required-bound:
        raise ValueError(f"Strict change without concrete evidence: {sorted(required-bound)}")
    return len(bound)

def verify(root,parent=None):
    manifest=load(root/"manifest.json")
    for name,expected in manifest["files"].items():
        file=root/name
        if not file.is_file() or file_hash(file)!=expected:
            raise ValueError(f"Review file integrity failed: {name}")
    authority=root/"math_knowledge_graph.json"
    assert file_hash(authority)==manifest["math_data_hash"]
    data=load(authority)
    if manifest.get("release_kind")=="audit":
        assert data["dataset_version"]==manifest["dataset_version"]
        assert manifest["math_data_hash"]==manifest["parent_math_data_hash"]
    diff=load(root/"math_diff.json")
    old=load(root/"parent_fingerprints.json")
    now=fingerprints(data)
    assert diff_hashes(old["records"],now)==diff["stable_ids"]
    assert old["math_data_hash"]==manifest["parent_math_data_hash"]
    for key in ("nodes","relations"):
        records=index(diff["before_modified_deleted_records"][key])
        assert sorted(records)==sorted(diff["stable_ids"][key]["modified"]+diff["stable_ids"][key]["deleted"])
        assert all(canonical_hash(row)==old["records"][key][i] for i,row in records.items())
    current_strict=strict(data["relations"])
    old_strict={i:e for i,e in current_strict.items() if i not in diff["strict"]["added"] and i not in diff["strict"]["modified"]}
    old_strict.update({e["id"]:e for e in diff["strict"]["parent_changed_records"]})
    assert all(canonical_hash(e)==old["records"]["relations"][i] for i,e in old_strict.items())
    assert sorted(old_strict)==old["strict_ids"]
    assert closure_changes(set(old["records"]["nodes"]),set(now["nodes"]),old_strict,current_strict)==diff["old_upstream_changes"]
    if parent:
        assert file_hash(parent)==manifest["parent_math_data_hash"]
        loaded=load(parent)
        assert fingerprints(loaded)==old["records"] and sorted(strict(loaded["relations"]))==old["strict_ids"]
    ids=set(now["nodes"])
    refs={r["id"] for r in data.get("references",[])}
    assert all(e["source"] in ids and e["target"] in ids and set(e.get("references",[]))<=refs for e in data["relations"])
    assert all(set(n.get("references",[]))<=refs for n in data["nodes"])
    required=set(diff["strict"]["added"]+diff["strict"]["modified"])
    bound=evidence_check(data,load(root/"evidence/route_bindings.json"),required)
    for layer,filename in (("audit_v215_TF","historical_PDE_bindings.json"),
                           ("audit_v217_AR","historical_ODE_binding.json"),
                           ("audit_v220_SA","historical_FEM_binding.json")):
        retired=root/layer/filename
        if retired.is_file():
            archived=load(retired)
            history=data[layer]["historical_proof_relations"]
            hashes={r["relation_id"]:canonical_hash(r) for r in archived["records"]}
            assert hashes=={eid:entry["bindings"][0]["digest"] for eid,entry in history.items()}
            assert all(entry["previous"]==index(diff["before_modified_deleted_records"]["relations"])[eid]
                       for eid,entry in history.items())
            assert evidence_check(data,{"archived":archived},set())==0
    return dict(nodes=len(ids),relations=len(data["relations"]),modules=len(data["catalog"]["modules"]),
                strict=len(current_strict),changed_old_closures=len(diff["old_upstream_changes"]),
                proof_bindings=bound,parent_byte_hash_checked=bool(parent))

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--parent",type=Path,help="Optional full parent authority for independent byte-hash verification")
    a=cli.parse_args()
    print(json.dumps(verify(Path(__file__).resolve().parent,a.parent),ensure_ascii=False))

