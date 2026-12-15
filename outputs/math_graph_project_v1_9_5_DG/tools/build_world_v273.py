"""Integrate two coastline algorithms, end-to-end growth and the V2 open queue."""
from hashlib import sha256
from pathlib import Path
from argparse import ArgumentParser
import json
import sys

from contours_v273 import build as coastline, serial
from growth_v273 import build as growth
from world_v273 import build as world, BASE


def read(p):
    return json.loads(p.read_bytes())


def write(p,data):
    p.write_bytes((json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode())


def authority(root):
    p=root/'data/math_knowledge_graph.json'
    return p if p.is_file() else root/'math_knowledge_graph.json'


def queue(root, source):
    raw=source.read_bytes()
    assert sha256(raw).hexdigest()==BASE
    fact=json.loads(raw)
    located=set((root/'audit_v266_KI/located_ids.txt').read_text(encoding='utf8').splitlines())
    not_located=[dict(id=e['id'],source=e['source'],target=e['target'],status=e.get('verification_status'))
                 for e in fact['relations'] if e['strict_eligible'] and e['id'] not in located]
    historical=read(root/'audit_v271_SM/history_replay.json')
    special=read(root/'audit_v266_KI/coverage_disposition.json')
    d=next(r for r in special['tasks'] if r['id']=='DIRICHLET-PROVENANCE')
    proof_state=('written_proof_reviewed',)
    keywords={'定理','命题','引理','推论'}
    proof=[dict(id=n['id'],alias=n['display_id'],status=n.get('proof_completeness'))
           for n in fact['nodes'] if set(n['kinds'])&keywords and n.get('proof_completeness') not in proof_state]
    assert len(not_located)==1175 and historical['active_strict'] is False
    return dict(authority_sha256=BASE,missing_step_count=len(not_located),missing_step_strict=not_located,
                proof_queue=proof,proof_queue_policy='定理类状态非书面已审核的记录供验收复查；含外部前提或有意分期，不等于数学错误。',
                current_issues=fact['issues'],extension_gaps=fact['extension_gaps'],
                registered_unresolved_references=fact['unresolved_references'],dirichlet=d,AR_MASCHKE=historical,
                other_math_scope='B/C 仅保留既有任务。未自动扩充。',V3_release='requires_external_review_and_user_selection')


def build(root,out):
    source=authority(root)
    raw=source.read_bytes()
    assert sha256(raw).hexdigest()==BASE
    metrics=root/'audit_v271_SM/measurement.json'
    positions=root/'audit_v272_ML/layout_candidates.json'
    m,l=read(metrics),read(positions)
    contours=coastline(l)
    contours['growth_end_to_end']=growth(root,m,l,contours)
    out.mkdir(exist_ok=True,parents=True)
    target=out/'contours.json'
    target.write_bytes(serial(contours))
    write(out/'V2_FINAL_QUEUE.json',queue(root,source))
    world(source,metrics,positions,target,out/'world_experiment.html')
    manifest={n:sha256((out/n).read_bytes()).hexdigest() for n in ('contours.json','V2_FINAL_QUEUE.json','world_experiment.html')}
    assert source.read_bytes()==raw
    return contours,manifest


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('out',type=Path)
    a=p.parse_args(); data,hashes=build(a.root,a.out)
    print(hashes)
    for model,row in data['growth_end_to_end']['model_results'].items():
        print(model,row['max_center_shift'],{k:v['max_sampled_coast_distance'] for k,v in row['methods'].items()})
