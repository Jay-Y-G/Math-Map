"""Validate stage proof ledgers without changing the historical audit validator."""

from repair_P0 import digest
from route_P0 import content_hash, proof_links


def validate_checkpoint_routes(graph, layer, evidence):
    nodes = {node["id"]: node for node in graph["nodes"]}
    edges = {edge["id"]: edge for edge in graph["relations"]}
    references = {ref["id"] for ref in graph["references"]}
    reviews = {review["id"]: review for review in graph[layer]["records"]}
    assert evidence["schema_version"] == "1.0"
    assert evidence["baseline_sha256"] == graph[layer]["baseline_sha256"]
    steps = {}
    for route_id, route in evidence["routes"].items():
        target = nodes[route["target_id"]]
        for step_id, step in route["steps"].items():
            path = step["path"]
            if path == ["statement"]:
                text = target["statement"]
            else:
                location, proof_index, field = path
                assert location == "proofs" and field == "text" and proof_index >= 0, path
                proof = target["proofs"][proof_index]
                assert proof["route_id"] == route_id, route_id
                text = proof["text"]
            assert digest(text) == route["content_hash"], route_id
            offset = step["offset"]
            excerpt = step["text"]
            assert excerpt and offset >= 0 and text[offset:offset + len(excerpt)] == excerpt, step_id
            steps[route_id, step_id] = (target["id"], path, digest(excerpt))

    for record in evidence["records"]:
        eid = record["relation_id"]
        edge = edges[eid]
        source = nodes[edge["source"]]
        target = nodes[edge["target"]]
        assert (edge["source"], edge["target"], edge["strict_eligible"], edge["conditions"]) == (
            record["source_id"], record["target_id"], record["strict_eligible"], record["conditions"]
        ), eid
        assert record["source_version_id"] == source["id"] + "@" + content_hash(source), eid
        assert record["target_statement_hash"] == content_hash(target), eid
        assert eid in reviews[record["review_id"]]["entity_ids"], eid
        assert set(record["evidence_refs"]) <= references, eid
        if record["step_id"] is None:
            assert record["route_id"] is record["locator_kind"] is record["step_text_hash"] is None, eid
            status = "pending_step_review" if edge["strict_eligible"] else "non_strict_comparison"
            assert record["verification_level"] == status, eid
            continue
        step_target, path, step_hash = steps[record["route_id"], record["step_id"]]
        assert step_target == target["id"] and step_hash == record["step_text_hash"], eid
        assert edge["strict_eligible"] is True and edge.get("directed") is not False, eid
        if path == ["statement"]:
            assert edge["type"] == "definition_dependency" and record["locator_kind"] == "definition_clause", eid
        else:
            assert edge["type"] == "logical_dependency", eid
            assert record["locator_kind"] in {"proof_step", "assumed_axiom", "alternative_route"}, eid

    for eid, link in evidence["legacy_proof_links"].items():
        assert link and proof_links(graph, edges[eid]) == link, eid
