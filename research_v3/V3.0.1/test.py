from generate import *
from tempfile import TemporaryDirectory
s=read(HERE/'data/summary.json');assert s['scanned']['node']==2584 and s['scanned']['relation']==6176
assert not s['inherited_witness_mismatch'];assert s['missing_statements']==6
assert sha(HERE/'holdout.json')==(HERE/'holdout.sha256').read_text().split()[0]
g=read(P/'data/math_knowledge_graph.json');N={n['id']:n for n in g['nodes']};R={r['id']:r for r in g['relations']}
for row in read(HERE/'data/candidates.json'):
 t=resolve((N if row['record_type']=='node' else R)[row['id']],row['field']);lo,hi=row['range'];assert t[lo:hi]==row['quote'] and hash_bytes(t.encode())==row['field_sha256'];assert row['status']=='candidate_unreviewed'
I=read(HERE/'data/instances.json');assert len({i['id'] for i in I})==len(I)
for i in I:
 t=N[i['node_id']]['statement'];assert i['evidence']['quote']==t and i['conditions']==N[i['node_id']]['hypotheses'];assert i['status']=='developer_curated_pending_external'
assert all(r['id'] in R and r['strict_eligible']==R[r['id']]['strict_eligible'] for r in read(HERE/'data/relations.json'))
assert all(r['state']=='not_identified_not_absent' for r in read(HERE/'data/unidentified.json'))
with TemporaryDirectory() as t:
 p=Path(t)/'out';generate(p);assert {f.name:sha(f) for f in p.iterdir()}=={f.name:sha(f) for f in (HERE/'data').iterdir()}
print('PASS: frozen input; exact all spans; missing/unknown; inherited witnesses; deterministic output; no inferred edges')
