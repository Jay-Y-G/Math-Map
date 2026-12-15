from measure import *
import random
G,N,M,Dom=load(); rows=read(HERE/'data/nodes.json');ids=[r['id'] for r in rows]; ix={i:k for k,i in enumerate(ids)};D=np.load(HERE/'data/distance.npy',allow_pickle=False);Rr=read(HERE/'data/report.json');assert D.shape==(2584,2584) and np.all(D.diagonal()==0)
# independent reachability sets via graph walk; shortest via layer BFS; H via recurrence.
pre=collections.defaultdict(set);nxt=collections.defaultdict(set)
for e in G['relations']:
 if e['strict_eligible']:pre[e['target']].add(e['source']);nxt[e['source']].add(e['target']);assert D[ix[e['source']],ix[e['target']]]==1;assert rows[ix[e['source']]]['H']<rows[ix[e['target']]]['H']
for i,r in enumerate(rows):
 n=r['id'];assert r['H']==max((rows[ix[p]]['H']+1 for p in pre[n]),default=0); seen={n:0};front=[n]
 while front:
  nextfront=set().union(*(nxt[u] for u in front))-seen.keys();
  for u in nextfront:seen[u]=seen[front[0]]+1
  front=list(nextfront)
 assert {ids[j]:int(D[i,j]) for j in np.flatnonzero(D[i]>=0)}==seen
 assert r['Q']==len(seen)-1 and r['P']==int((D[:,i]>0).sum()); assert (r['B'] is None)==(r['Q']==0)
 if r['Q']:
  c=collections.Counter(Dom[u] for u in seen if u!=n); assert abs(r['B']+sum((v/r['Q'])*math.log(v/r['Q']) for v in c.values())/math.log(17))<1e-12
assert int((D>0).sum())==43686
ag=read(HERE/'data/aggregate.json'); assert [len(ag[k]['pairs']) for k in ['module','domain','baseline','measure_probability']]==[39340,136,28,28]
for a in ag.values():
 for x in a['pairs']:
  assert (x['S_jaccard'] is None)==(x['semantic_status']=='missing'); assert (x['A_dep'] is None)==(not x['strict']);assert len(x['raw_ids'])==x['all_count'];assert x['strict_AB']+x['strict_BA']==x['strict'];assert x['W305_R_only']<=x['W305_original']+1e-10
 for r in a['regions']:
  assert r['n']<2 and r['K_all'] is None or r['n']>=2 and 0<=r['K_strict']<=r['K_all']<=1
f=read(HERE/'data/formal_rules.json');rules=f['rules']; atoms=sorted(set(sum([p+[c] for p,c in rules],[])));sets=[set(a for i,a in enumerate(atoms) if m>>i&1) for m in range(2**len(atoms))];closures=[closure(s,rules) for s in sets];assert all(s<=c and closure(c,rules)==c for s,c in zip(sets,closures)); assert all(not a<=b or c<=d for a,c in zip(sets,closures) for b,d in zip(sets,closures));assert f['delta']==1 and 'convergent' not in f['ClX'] and 'convergent' in f['ClUnion'];assert 'convergent' in closure({'eventually_constant','real_sequence'},rules)
for s in read(HERE/'data/semantic_labels.json'):
 n=N[s['node_id']];assert s['statement']==n['statement'] and sha(s['statement'].encode())==s['field_sha256'];assert s['confirmation'].startswith('developer_') if s['expected'] else s['confirmation'].startswith('target_')
add,b=semantic_correction(N);assert len(b)==21 and len(add['new_nodes'])==10 and len(add['new_routes'])==17;assert b==read(HERE/'data/corrected_bindings.json');assert Rr['growth']['old_pair_D_changes']==0 and Rr['growth']['binding_roles_changed']==2
print('PASS independent all 2584 directed BFS / H / P Q B; aggregate constraints; explicit closure lattice; 21 binding offsets; authority hash')
