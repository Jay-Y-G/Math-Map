"""Sandbox growth: actual nonempty mathematical statements, shared semantic references, strict edges; no authority mutation."""
from generate import *
from fractions import Fraction as F
from copy import deepcopy
import sys
HERE=Path(__file__).resolve().parent

def experiment(out):
 p=P/'data/math_knowledge_graph.json';base=sha(p);assert base==BASE
 D=read(HERE/'data/payload.json');G=read(p);N={n['id']:n for n in G['nodes']};src=next(n for n in N.values() if n['display_id']=='K-652A6FA381');sid=src['id'];M=read(PREV/'data/mapping.json');s=D['samples']['linear'];old_ids=s['selected'];assert sid in old_ids
 # Fixed authored research claims, not assertions of new authority nodes. Actual proof uses the source's orthogonal decomposition.
 additions=[{'id':'research-growth:projection-error-identity','name':'正交投影误差的平方分解（隔离样本）','statement':'若 U 是实内积空间 V 的有限维子空间，x∈V，u∈U，则 ‖x−u‖²=‖x−P_Ux‖²+‖P_Ux−u‖²。','hypotheses':['实内积空间 V','U有限维','x∈V,u∈U'],'proof':'由既有有限维正交分解与投影，x−P_Ux∈U⊥，P_Ux−u∈U。展开内积平方，交叉项为0，得等式。','shared_semantic':[{'concept_id':'mc:inner-product','role':'assumption','quote':'实内积空间'},{'concept_id':'mc:orthogonality','role':'proof_tool','quote':'U⊥'},{'concept_id':'mc:norm','role':'conclusion','quote':'‖x−u‖²'}]}, {'id':'research-growth:projection-error-gap','name':'正交投影误差差值的精确表达（隔离样本）','statement':'在上述条件下，‖x−u‖²−‖x−P_Ux‖²=‖P_Ux−u‖²≥0，等号当且仅当u=P_Ux。','hypotheses':['实内积空间 V','U有限维','x∈V,u∈U'],'proof':'由隔离样本的平方分解等式移项。正定范数的平方非负，且仅零向量时为0，得到等号条件。','shared_semantic':[{'concept_id':'mc:norm','role':'proof_tool','quote':'正定范数'}]}]
 catalog={c['id'] for c in read(P/'audit_v266_KI/concepts.json')};assert all(x['concept_id'] in catalog and x['quote'] in (n['statement']+n['proof']) for n in additions for x in n['shared_semantic'])
 edge=[{'id':'research-growth:edge1','source':sid,'target':additions[0]['id'],'strict_eligible':True,'type':'logical_dependency','conditions':additions[0]['hypotheses'],'evidence':'proof:第一句，x−P_Ux∈U⊥，P_Ux−u∈U。','scope':'sandbox only; explicit use, not sole sufficient premise'}, {'id':'research-growth:edge2','source':additions[0]['id'],'target':additions[1]['id'],'strict_eligible':True,'type':'logical_dependency','conditions':additions[1]['hypotheses'],'evidence':'proof:由隔离样本的平方分解等式移项。','scope':'sandbox only; explicit use'}]
 gm=deepcopy(M);main=M[sid]['main_entity'];
 for n in additions:gm[n['id']]={'math_id':n['id'],'main_entity':main,'main_entry':'entry:'+n['id']}
 beforeE,before=positions(old_ids,M);afterE,after=positions(old_ids+[n['id'] for n in additions],gm)
 assert all(before[x]==after[x] for x in before);assert len(set((v['x'],v['y']) for v in after.values()))==len(after)
 def area(es):return sum(x['w']*x['h'] for x in es)
 def topology(es):return {e['id'] for e in es}
 # Old graph edges are left unchanged in the sandbox. Strict acyclicity of extension follows old DAG and no back edge.
 oldr=set(s['internal_ids']);strict_old={r for r in oldr if D['relations'][r]['strict_eligible']};assert len({e['id'] for e in edge})==2 and all(e['target'] not in N for e in edge) and edge[1]['source']==edge[0]['target']
 sandbox=deepcopy(G);sandbox['nodes'].extend(additions);sandbox['relations'].extend(edge);new_ids={n['id'] for n in additions};newr={r['id']:r for r in sandbox['relations']};original={r['id']:r for r in G['relations']};assert all(newr[r]==original[r] for r in original);assert {r['id'] for r in sandbox['relations'] if r['source'] in set(old_ids) and r['target'] in set(old_ids)}==oldr;after_strict={r['id'] for r in sandbox['relations'] if r['source'] in set(old_ids) and r['target'] in set(old_ids) and r['strict_eligible']};assert after_strict==strict_old
 # Exact rational check of projection identity for 6-dimensional coordinate subspaces; illustrations not full proof.
 examples=0
 for dim in range(1,7):
  for k in range(dim+1):
   for t in range(-5,6):
    x=[F((i+1)*t,3+i) for i in range(dim)];u=[F((i+2)*(t+1),5+i) if i<k else F(0) for i in range(dim)];proj=[v if i<k else F(0) for i,v in enumerate(x)];sq=lambda z:sum(v*v for v in z);sub=lambda a,b:[v-w for v,w in zip(a,b)]
    lhs=sq(sub(x,u));r=sq(sub(x,proj));gap=sq(sub(proj,u));assert lhs==r+gap and lhs-r==gap and (gap==0)==(u==proj);examples+=1
 # Demonstrate capacity pressure separately (pure placeholder, never count as mathematical growth).
 target=next(e for e in afterE if e['id']==main);physical_area_pressure=target['w']*target['h']*1.5
 result={'authority_sha256_before':base,'authority_sha256_after':sha(p),'source_math_id':sid,'source_statement':src['statement'],'additions':additions,'new_strict_edges':edge,'new_node_count':2,'new_shared_semantic_bindings':sum(len(n['shared_semantic']) for n in additions),'new_strict_edge_count':2,'existing_positions_changed':sum(before[x]!=after[x] for x in before),'old_entries_changed':sum(before[x]['entry']!=after[x]['entry'] for x in before),'old_internal_relation_ids_changed':len(oldr^{r['id'] for r in sandbox['relations'] if r['source'] in set(old_ids) and r['target'] in set(old_ids)}),'old_strict_relation_ids_changed':len(strict_old^after_strict),'entity_set_changed':topology(beforeE)!=topology(afterE),'before_positions':before,'after_positions':after,'before_entities':beforeE,'after_entities':afterE,'before_area':area(beforeE),'after_area':area(afterE),'old_capacity':next(e['capacity'] for e in beforeE if e['id']==main),'new_capacity':target['capacity'],'exact_rational_example_count':examples,'separate_geometric_pressure':{'area_multiplier':1.5,'target_entity_area':physical_area_pressure,'not_math_growth':True},'limits':'2 appended exhibits in existing spare slots; no new continent/module; no arbitrary growth stability guarantee; area uses display units only. Strict and shared semantic claims are sandbox research, pending external review, not authority.'}
 assert result['authority_sha256_after']==BASE;dump(out,result);print(json.dumps({k:v for k,v in result.items() if k not in ['additions','new_strict_edges','before_positions','after_positions','before_entities','after_entities','source_statement']},ensure_ascii=False))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);experiment(p.parse_args().out)
