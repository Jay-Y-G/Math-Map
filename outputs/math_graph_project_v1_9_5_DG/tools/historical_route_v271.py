"""Replay the retired Maschke binding without reviving it in the active graph."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import sys

RELATION='mg:f83c96a9-da73-5b1e-a916-77f242b8f19f'
AUTHORITY='9d9ecd500d7d8bd163966db194e681c061a532355f2040ee2df554690256f936'


def read(path):
    return json.loads(path.read_bytes())


def verifier(root):
    candidate=root/'verify_review.py'
    where=root if candidate.is_file() else root.parents[1]/'version_storage'
    sys.path.insert(0,str(where))
    from verify_review import canonical_hash,evidence_check
    return canonical_hash,evidence_check


def replay(root,authority):
    raw=authority.read_bytes()
    assert sha256(raw).hexdigest()==AUTHORITY
    graph=json.loads(raw)
    index={r['id']:r for r in graph['relations']}
    nodes={n['id']:n for n in graph['nodes']}
    current=index[RELATION]
    prior=graph['audit_v248_MS']['historical_proof_relations'][RELATION]
    archived=read(root/'audit_v217_AR/route_bindings.json')
    binding,=[r for r in archived['records'] if r['relation_id']==RELATION]
    canonical_hash,evidence_check=verifier(root)
    assert current['type']=='structural_correspondence' and current['strict_eligible'] is False
    assert current['relation_revision']['version']=='2.4.8-MASCHKE-SCOPE'
    assert canonical_hash(prior['previous'])==prior['previous_sha256']==current['relation_revision']['prior_hash']
    assert all(prior['previous'][k]==current[k] for k in ('source','target','id'))
    assert prior['previous']['strict_eligible'] is True
    assert {x['digest'] for x in prior['bindings']}=={canonical_hash(binding)}
    assert prior['bindings'][0]['step_id']==binding['step_id']
    route=nodes[current['target']]['proof_display']['primary_route_id']
    assert route=='audit_v248_MS:AR-MASCHKE'
    filtered={'legacy':{**archived,'records':[binding]}}
    try:
        evidence_check(graph,filtered,set())
    except AssertionError:
        old_generic_status='known_mismatch_on_active_graph'
    else:
        raise AssertionError('Historical diagnostic changed; re-evaluate the recorded limitation')
    isolated={**graph,'relations':[prior['previous'] if e['id']==RELATION else e for e in graph['relations']]}
    assert evidence_check(isolated,filtered,{RELATION})==1
    general=dict(relation_id=RELATION,authority_sha256=AUTHORITY,legacy_book='audit_v217_AR',
        historical_replay_matched=1,legacy_generic_status=old_generic_status,old_binding_digest=canonical_hash(binding),
        formal_revision=current['relation_revision'],active_type=current['type'],active_strict=False,
        active_primary_route=route,isolated_view_only=True,unified_verifier_follow_up='retained; current generic version dispatch excludes audit_v248_MS')
    assert authority.read_bytes()==raw
    return general


if __name__=='__main__':
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('root',type=Path)
    ap.add_argument('authority',type=Path)
    ap.add_argument('--out',type=Path)
    args=ap.parse_args()
    data=json.dumps(replay(args.root,args.authority),ensure_ascii=False,indent=2)+'\n'
    if args.out:
        args.out.write_text(data,encoding='utf8',newline='\n')
    else:
        print(data,end='')
