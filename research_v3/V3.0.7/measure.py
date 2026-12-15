"""V307: reproducible graph proxies, not logical closure. No authority writes."""
from pathlib import Path
import json,hashlib,math,collections,itertools,sys,argparse,heapq,io,zipfile
import numpy as np
from scipy.stats import rankdata
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[1]; R=HERE.parent; P=ROOT/'outputs/math_graph_project_v1_9_5_DG'; AUTH=P/'data/math_knowledge_graph.json'; BASE='9d9ecd500d7d8bd163966db194e681c061a532355f2040ee2df554690256f936'
def read(p):return json.loads(Path(p).read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n',encoding='utf8')
def load():
 assert sha(AUTH.read_bytes())==BASE;g=read(AUTH); ns={n['id']:n for n in g['nodes']}; M=read(R/'V3.0.2/data/mapping.json'); E=read(R/'V3.0.2/data/entities.json'); mod={i:E[M[i]['main_entity']]['module'] for i in ns}; dom={i:E[M[i]['main_entity']]['domain'] for i in ns}; return g,ns,mod,dom

def graph_metrics(ids,edges,dom):
 idx={n:i for i,n in enumerate(ids)}; N=len(ids); a=[set() for _ in ids]; pre=[set() for _ in ids]
 for u,v in edges:a[idx[u]].add(idx[v]);pre[idx[v]].add(idx[u])
 deg=list(map(len,pre)); q=[i for i in range(N) if not deg[i]];heapq.heapify(q); H=np.zeros(N,dtype=np.int16);order=[]
 while q:
  i=heapq.heappop(q);order.append(i)
  for j in a[i]:
   H[j]=max(H[j],H[i]+1);deg[j]-=1
   if deg[j]==0:heapq.heappush(q,j)
 assert len(order)==N
 D=np.full((N,N),-1,dtype='<i2')
 for i in range(N):
  D[i,i]=0; queue=collections.deque([i])
  while queue:
   u=queue.popleft()
   for v in a[u]:
    if D[i,v]<0:D[i,v]=D[i,u]+1;queue.append(v)
 anc=(D>=0).sum(axis=0)-1; desc=(D>=0).sum(axis=1)-1; all_dom=sorted(set(dom.values())); B=[]
 for i,n in enumerate(ids):
  c=collections.Counter(dom[ids[j]] for j in np.flatnonzero(D[i]>0)); B.append(None if not desc[i] else -sum((x/int(desc[i]))*math.log(x/int(desc[i])) for x in c.values())/math.log(len(all_dom)))
 return D,[{'id':n,'H':int(H[i]),'P':int(anc[i]),'Q':int(desc[i]),'B':B[i],'primary_domain':dom[n]} for i,n in enumerate(ids)]

def correlations(rows,cols):
 out={}
 for a,b in itertools.combinations(cols,2):
  xy=np.array([(r[a],r[b]) for r in rows if r.get(a) is not None and r.get(b) is not None],float);n=len(xy)
  def corr(v):return None if n<2 or any(np.ptp(v[:,i])==0 for i in [0,1]) else float(np.corrcoef(v.T)[0,1])
  out[a+'|'+b]={'n':n,'pearson':corr(xy),'spearman':corr(np.column_stack([rankdata(xy[:,i]) for i in [0,1]])) if n else None}
 return out

def summary(rows,keys):
 ret={}
 for k in keys:
  xs=[r[k] for r in rows if r.get(k) is not None]; ret[k]={'n':len(xs),'missing':len(rows)-len(xs),'quantiles_0_25_50_75_100':[float(x) for x in np.quantile(xs,[0,.25,.5,.75,1])] if xs else None}
 return ret

def U(rows,regions,col,k):
 by=collections.defaultdict(list)
 for a,b,v in rows:
  if v is not None:by[a].append((v,b));by[b].append((v,a))
 return {a:{'value':1-sum(x[0] for x in s[:k])/k if len(s)>=k else None,'support':len(s),'top':s[:k],'k':k,'pool':len(regions)-1,'channel':col} for a in regions for s in [sorted(by[a],key=lambda x:(-x[0],x[1]))]}

def closure(seed,rules):
 s=set(seed)
 while True:
  t=s|{c for p,c in rules if set(p)<=s}
  if t==s:return s
  s=t

def semantic_correction(ns):
 add=read(R/'V3.0.6/data/addition_record.json'); claims={c['id']:c for c in add['new_nodes']}; bs=[]
 for row in add['new_semantic']:
  b=dict(row); c=claims[b['node_id']];text=c[b['field']];lo,hi=b['range'];assert text[lo:hi]==b['quote'] and sha(text.encode())==b['field_sha256'];b['previous_role']=b['role'];b['previous_range']=b['range'];b['previous_quote']=b['quote'];b['scope']=c['hypotheses'];b['review_status']='developer_reviewed_research_pending_external'
  if b['node_id'].endswith(':contraction') and b['concept_id']=='mc:norm':b['role']='proof_tool'
  if b['node_id'].endswith(':cellmean') and b['concept_id']=='mc:inner-product':b['role']='construction_tool'
  if b['node_id'].endswith(':normsplit') and b['concept_id']=='mc:orthogonal-projection':
   q='Px∈U、x−Px∈U⊥';i=text.index(q);b['quote']=q;b['range']=[i,i+len(q)];b['scope_note']='任意实内积空间的有限维U；不要求母空间完备，有限维正交基构造投影。与旧概念scope的扩充只限本研究实例。'
  assert text[b['range'][0]:b['range'][1]]==b['quote'];bs.append(b)
 return add,bs

def main(out):
 out.mkdir(parents=True,exist_ok=True);g,ns,mod,dom=load();ids=sorted(ns);edges=[(e['source'],e['target']) for e in g['relations'] if e['strict_eligible']];D,nrows=graph_metrics(ids,edges,dom);assert len(edges)==3391 and len(ids)==2584
 # deterministic .npy inside ZIP (no per-pair JSON). -1 means no registered path, not mathematically unrelated.
 buf=io.BytesIO();np.save(buf,D,allow_pickle=False);(out/'distance.npy').write_bytes(buf.getvalue());dump(out/'nodes.json',nrows)
 nr={r['id']:r for r in nrows}; report={'node_distributions':summary(nrows,['H','P','Q','B']),'node_correlations':correlations(nrows,['H','P','Q','B']),'log_transformed':correlations([{**r,'P':math.log1p(r['P']),'Q':math.log1p(r['Q'])} for r in nrows],['H','P','Q','B']),'by_domain':{k:{'summary':summary(rs,['H','P','Q','B']),'correlations':correlations(rs,['H','P','Q','B'])} for k in sorted(set(dom.values())) for rs in [[r for r in nrows if r['primary_domain']==k]]},'distance':{'shape':list(D.shape),'ordered_nonself':len(ids)*(len(ids)-1),'unordered_nonself':len(ids)*(len(ids)-1)//2,'reachable_nonself':int((D>0).sum()),'unreachable_registered':int((D<0).sum()),'dtype':'int16','missing_code':-1}}
 m=read(P/'audit_v271_SM/measurement.json');v272=read(P/'audit_v272_ML/layout_candidates.json');dec=read(P/'audit_v276_FC/decision_data.json');sem=read(R/'V3.0.1/data/inherited_witnesses.json');w=[x for x in sem if x['source_matches'] and x['review']=='accept' and x['polarity']=='affirmed' and x['role'] in ['assumption','proof_tool','core_object','conclusion']]; assert len(w)==107
 # preserve exact history, no recomputation using simplified formula. Full arrays inherited; index and missing summaries.
 historical={}; aggregate={}; all_levels={'module':mod,'domain':dom,**{k:{i:v['owners'][dom[i]] for i in ids} for k,v in dec['mappings'].items()}}
 for scale,home in all_levels.items():
  groups=sorted(set(home.values()));pop=collections.Counter(home.values());c=collections.defaultdict(set);covered=collections.defaultdict(set)
  for x in w:c[home[x['node_id']]].add(x['concept_id']);covered[home[x['node_id']]].add(x['node_id'])
  pairs=collections.defaultdict(list);inside=collections.defaultdict(set);inside_s=collections.defaultdict(set);outside=collections.Counter()
  for e in g['relations']:
   a,b=home[e['source']],home[e['target']]
   if a==b:
    if e['source']!=e['target']:
     inside[a].add((e['source'],e['target']));
     if e['strict_eligible']:inside_s[a].add((e['source'],e['target']))
   else:pairs[tuple(sorted((a,b)))].append(e);outside[a]+=1;outside[b]+=1
  rows=[]
  for a,b in itertools.combinations(groups,2):
   es=pairs[a,b];eab=sum(home[e['source']]==a and e['strict_eligible'] for e in es);eba=sum(home[e['source']]==b and e['strict_eligible'] for e in es);J=len(c[a]&c[b])/len(c[a]|c[b]) if c[a] and c[b] else None;count=len(es);strict=eab+eba;rows.append({'a':a,'b':b,'strict_AB':eab,'strict_BA':eba,'A_dep':(eab-eba)/strict if strict else None,'raw_ids':[e['id'] for e in es],'strict':strict,'all_count':count,'S_jaccard':J,'semantic_status':'missing' if J is None else 'observed_zero' if J==0 else 'observed_positive','coverage':[len(covered[a])/pop[a],len(covered[b])/pop[b]],'W305_original':2*strict+.4*(count-strict)+6*(J or 0),'W305_R_only':2*strict+.4*(count-strict),'W305_semantic_contribution':None if J is None else 6*J})
  rs=[{'id':a,'n':pop[a],'K_all':len(inside[a])/(pop[a]*(pop[a]-1)) if pop[a]>1 else None,'K_strict':len(inside_s[a])/(pop[a]*(pop[a]-1)) if pop[a]>1 else None,'inside_all_distinct':len(inside[a]),'inside_strict_distinct':len(inside_s[a]),'outside_raw_count':outside[a],'semantic_covered_nodes':len(covered[a])} for a in groups]
  agg={'regions':rs,'pairs':rows,'U_Jaccard':{str(k):U([(x['a'],x['b'],x['S_jaccard']) for x in rows],groups,'accepted witness set Jaccard',k) for k in [3,5,10]},'correlations':correlations(rows,['strict','all_count','A_dep','S_jaccard','W305_original']),'region_size_density':correlations(rs,['n','K_all','K_strict','outside_raw_count'])};aggregate[scale]=agg
  if scale in m['levels']:
   lev=m['levels'][scale];cols=lev['columns'];regs=[r['id'] for r in lev['regions']];assert set(regs)==set(groups);historical[scale]={'count':len(lev['pairs']),'channels':{col:{'observed':sum(row[i] is not None for row in lev['pairs']),'zero':sum(row[i]==0 for row in lev['pairs'])} for i,col in enumerate(cols) if i>=2},'U':{col:{str(k):U([(regs[row[0]],regs[row[1]],row[cols.index(col)]) for row in lev['pairs']],regs,col,k) for k in [3,5,10]} for col in ['s_gated','s_shared']}}
  report[scale]={'pairs':len(rows),'S_missing':sum(x['S_jaccard'] is None for x in rows),'S_zero':sum(x['S_jaccard']==0 for x in rows),'A_dep_missing':sum(x['A_dep'] is None for x in rows),'region_stats':summary(rs,['n','K_all','K_strict','outside_raw_count'])}
 historical['continent_V272']={'pair_count':len(v272['pair_inputs']),'source_sha':sha((P/'audit_v272_ML/layout_candidates.json').read_bytes()),'rows':v272['pair_inputs']};historical['V271_source_sha']=sha((P/'audit_v271_SM/measurement.json').read_bytes());historical['V271_definitions']=m['measurement_definitions'];historical['missing_policy']=m['missing_policy'];dump(out/'historical.json',historical);dump(out/'aggregate.json',aggregate)
 add,bs=semantic_correction(ns);dump(out/'corrected_bindings.json',bs)
 # frozen growth: reuse real 10 records/17 strict dependencies, preserve old node IDs, recompute proxies.
 newids=ids+[c['id'] for c in add['new_nodes']]; dm=dict(dom); E=read(R/'V3.0.2/data/entities.json'); md={e['module']:e['domain'] for e in E.values()};
 for c in add['new_nodes']:dm[c['id']]=md.get(c['module'],{'EXP:REFLECTION':'dom:linear','EXP:AFFINE':'dom:research306:affine'}.get(c['module']))
 gd,gr=graph_metrics(newids,edges+[(e['source_math_id'],e['target_math_id']) for e in add['new_routes']],dm);assert np.array_equal(D,gd[:len(ids),:len(ids)]);report['growth']={'new_nodes':10,'new_strict':17,'old_pair_D_changes':int((D!=gd[:len(ids),:len(ids)]).sum()),'old_H_changes':sum(r['H']!=s['H'] for r,s in zip(nrows,gr)),'old_P_changes':sum(r['P']!=s['P'] for r,s in zip(nrows,gr)),'old_Q_changes':sum(r['Q']!=s['Q'] for r,s in zip(nrows,gr)),'old_B_changes_with_changed_domain_count':sum(r['B']!=s['B'] for r,s in zip(nrows,gr)),'old_B_changes_same_normalizer':sum(r['B'] is not None and (s['B'] is None or abs(r['B']-s['B']*math.log(18)/math.log(17))>1e-12) or r['B'] is None and s['B'] is not None for r,s in zip(nrows,gr)),'B_denominators':[17,18],'binding_roles_changed':sum(b['role']!=b['previous_role'] for b in bs),'affinity_recompute':{}}
 for k in ['baseline','measure_probability']:
  owners={**dec['mappings'][k]['owners'],'dom:research306:affine':'research306:approximation'}; cs=collections.defaultdict(set);old=collections.defaultdict(set)
  for x in w:cs[owners[dom[x['node_id']]]].add(x['concept_id'])
  old={a:set(s) for a,s in cs.items()}
  for b in bs:cs[owners[dm[b['node_id']]]].add(b['concept_id'])
  report['growth']['affinity_recompute'][k]={'old':{a:sorted(s) for a,s in old.items()},'new':{a:sorted(s) for a,s in cs.items()},'role_correction_concept_set_change':False,'affected_pair_scores':[{ 'pair':[a,b], 'S_before':len(old.get(a,set())&old.get(b,set()))/len(old.get(a,set())|old.get(b,set())) if old.get(a) and old.get(b) else None,'S_after':len(cs[a]&cs[b])/len(cs[a]|cs[b]) if cs[a] and cs[b] else None} for a,b in itertools.combinations(sorted(set(owners.values())),2)],'note':'role-only and context correction retain concept IDs; no new authority claims'}
 # explicit rules, not graph reachability. Scope atoms represent a fixed real sequence.
 rules=[(['real_sequence','monotone','bounded','real_completeness'],'convergent'),(['eventually_constant','real_sequence'],'convergent')];X={'real_sequence','monotone','real_completeness'};Y={'bounded'};cl=lambda s:closure(s,rules); assert 'convergent' not in cl(X) and 'convergent' in cl(X|Y);assert cl(cl(X|Y))==cl(X|Y);dump(out/'formal_rules.json',{'rules':rules,'scope':'fixed real sequence, complete premise conjunction; second rule elementary alternate proof','X':sorted(X),'Y':sorted(Y),'ClX':sorted(cl(X)),'ClY':sorted(cl(Y)),'ClUnion':sorted(cl(X|Y)),'delta':len(cl(X|Y)-(cl(X)|cl(Y))),'source_display':'K-0A1823AC20','not_full_graph':True})
 report['counterexamples']={'deep_narrow_vs_shallow_broad':{'chain_6':{'H_end':5,'Q_root':5},'star_6':{'H_leaf':1,'Q_root':5}},'broad_vs_concentrated':{'equal_edges':4,'HHI_one_endpoint':1,'HHI_four_endpoints':.25},'similar_no_edge_vs_edge_missing_semantics':'S and R independently recorded; no relation inferred from S; no missing treated as dissimilarity'}
 report['separate_geometry_pressure']=read(R/'V3.0.6/data/results.json')['separate_geometry_pressure'];dump(out/'report.json',report)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);main(p.parse_args().out)
