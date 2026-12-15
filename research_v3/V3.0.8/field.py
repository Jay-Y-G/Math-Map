"""Finite-support research surfaces over one frozen V305 layout; graph proxies, not math laws."""
from pathlib import Path
import argparse,json,math,hashlib,itertools,sys
import numpy as np
import importlib.util
from collections import Counter
H=Path(__file__).resolve().parent; R=H.parent; ROOT=H.parents[1]; AUTH=ROOT/'outputs/math_graph_project_v1_9_5_DG/data/math_knowledge_graph.json'; BASE='baseline/0.25/breadth/joint'
def read(p):return json.loads(p.read_text())
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n')
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def array(x):return [None if not np.isfinite(v) else round(float(v),7) for v in x]
def field(x,rg,anchors,regions,vals,method,rad):
 out=np.full(len(x),np.nan); count=np.zeros(len(x),int)
 for key in sorted(set(rg)):
  loc=np.where(rg==key)[0]; src=np.where((regions==key)&np.isfinite(vals))[0]
  if not len(src):continue
  for batch in np.array_split(loc,max(1,math.ceil(len(loc)/512))):
   if not len(batch):continue
   d2=((x[batch,None,:]-anchors[None,src,:])**2).sum(2); valid=d2<rad**2;count[batch]=valid.sum(1)
   if method=='nearest':
    j=d2.argmin(1); ok=valid[np.arange(len(batch)),j];out[batch[ok]]=vals[src[j[ok]]]
   else:
    w=np.maximum(0,1-d2/rad**2)**2;den=w.sum(1);ok=den>0;out[batch[ok]]=(w[ok]@vals[src])/den[ok]
 return out,count
def grid(regions,step,bounds=None):
 if bounds is None:
  bounds=[math.floor(min(r['center'][0]-r['radius'] for r in regions.values()))-3,math.floor(min(r['center'][1]-r['radius'] for r in regions.values()))-3,math.ceil(max(r['center'][0]+r['radius'] for r in regions.values()))+3,math.ceil(max(r['center'][1]+r['radius'] for r in regions.values()))+3]
 X=np.arange(bounds[0],bounds[2],step)+step/2;Y=np.arange(bounds[1],bounds[3],step)+step/2;xx,yy=np.meshgrid(X,Y);p=np.column_stack((xx.ravel(),yy.ravel()));g=np.full(len(p),'unknown',dtype='U64')
 for k,r in regions.items():
  mask=((p-r['center'])**2).sum(1)<=r['radius']**2;assert not np.any(mask&(g!='unknown'));g[mask]=k
 return p,g,[len(X),len(Y)],bounds

def assess(p,g,a,rg,v,method,rad,strict,step):
 f,c=field(p,g,a,rg,v,method,rad);at,ac=field(a,rg,a,rg,v,method,rad);mask=np.isfinite(v)&np.isfinite(at);d=at[mask]-v[mask]; pairs=[(i,j) for i,j in strict if np.isfinite(at[i]) and np.isfinite(at[j])];known=g!='unknown';return f,{'support_cells':int(np.isfinite(f).sum()),'support_area_estimate':float(np.isfinite(f).sum()*step**2),'known_footprint_cells':int(known.sum()),'unsupported_known_cells':int((known&~np.isfinite(f)).sum()),'unknown_cells':int((~known).sum()),'unknown_cells_with_value':int((~known&np.isfinite(f)).sum()),'anchor_observed':int(np.isfinite(v).sum()),'anchor_evaluated':int(mask.sum()),'unmeasured_anchor_with_neighbor_estimate':int((~np.isfinite(v)&np.isfinite(at)).sum()),'anchor_mae':float(abs(d).mean()) if len(d) else None,'anchor_max_error':float(abs(d).max()) if len(d) else None,'strict_pairs_evaluable':len(pairs),'strict_order_nonincreasing':sum(bool(at[i]>=at[j]) for i,j in pairs),'average_support_count':float(c[np.isfinite(f)].mean()) if np.isfinite(f).any() else None}

def build(out):
 out.mkdir(exist_ok=True,parents=True); graph=read(AUTH);layout=read(R/'V3.0.5/data/layouts.json')['variants'][BASE]; nodes=read(R/'V3.0.7/data/nodes.json');ids=[n['id'] for n in nodes];lookup={id:i for i,id in enumerate(ids)}; nlookup={n['id']:n for n in graph['nodes']};pos=layout['entries'];a=np.array([[pos[i]['x'],pos[i]['y']] for i in ids]); rg=np.array([pos[i]['region'] for i in ids]);regions=layout['regions'];p,g,shape,bounds=grid(regions,1.5);p2,g2,_,_=grid(regions,0.75,bounds); strict=[(lookup[e['source']],lookup[e['target']]) for e in graph['relations'] if e['strict_eligible']];assert len(strict)==3391
 metrics={};surfaces={};sensitivity={}; rng=np.random.default_rng(308);jitter=a+rng.uniform(-.25,.25,a.shape)
 for attr in ['H','P','Q','B']:
  v=np.array([float(n[attr]) if n[attr] is not None else np.nan for n in nodes]);
  for method,rad in itertools.product(['nearest','kernel'],[2,5,10]):
   key=f'{attr}/{method}/{rad}';f,met=assess(p,g,a,rg,v,method,rad,strict,1.5);fine,_=field(p2,g2,a,rg,v,method,rad);met['fine_support_area_estimate']=float(np.isfinite(fine).sum()*.75**2);met['fine_area_abs_diff']=abs(met['fine_support_area_estimate']-met['support_area_estimate']);metrics[key]=met;surfaces[key]=array(f)
  f0,_=field(p,g,a,rg,v,'kernel',5);fj,_=field(p,g,jitter,rg,v,'kernel',5);mf=np.isfinite(f0)&np.isfinite(fj);scaled=a.copy();larger={k:{**r,'radius':r['radius']*math.sqrt(1.5)} for k,r in regions.items()};# do not assert overlapping scaled circles are valid; test physical overlap separately
  collisions=[(x,y) for x,y in itertools.combinations(larger,2) if math.dist(larger[x]['center'],larger[y]['center'])<larger[x]['radius']+larger[y]['radius']]
  # Growth comparison: V306 actual 10 nodes and 17 strict edges recompute H/P/Q/B under fixed 17 domains only where valid.
  sensitivity[attr]={'jitter_amplitude':.25,'common_grid_samples':int(mf.sum()),'mean_absolute_difference':float(abs(f0[mf]-fj[mf]).mean()) if mf.any() else None,'mask_changes':int((np.isfinite(f0)!=np.isfinite(fj)).sum()),'area_x1_5_overlap_pairs':collisions,'area_pressure_not_knowledge_growth':True}
 growth=read(R/'V3.0.7/data/report.json'); # source growth report contains exact graph comparisons; use V306 snapshot for coordinate comparison
 snap=read(R/'V3.0.6/data/snapshots.json')['baseline/0.25/breadth/joint|anchor_first|affinity_change'];oldmove=max(math.dist([pos[i]['x'],pos[i]['y']],[snap['entries'][i]['x'],snap['entries'][i]['y']]) for i in ids)
 # Recompute field changes under real sandbox growth, separating unchanged coordinates from attribute change.
 spec=importlib.util.spec_from_file_location('measure307',R/'V3.0.7/measure.py');M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M);add=read(R/'V3.0.6/data/addition_record.json');_,_,_,dom=M.load();old_domains=dict(dom);allids=ids+[c['id'] for c in add['new_nodes']];E=read(R/'V3.0.2/data/entities.json');md={e['module']:e['domain'] for e in E.values()};
 for c in add['new_nodes']:dom[c['id']]=md.get(c['module'],{'EXP:REFLECTION':'dom:linear','EXP:AFFINE':'dom:research306:affine'}.get(c['module']));assert dom[c['id']] is not None
 ne=[(e['source'],e['target']) for e in graph['relations'] if e['strict_eligible']]+[(e['source_math_id'],e['target_math_id']) for e in add['new_routes']];dn,newrows=M.graph_metrics(allids,ne,dom);newcoords=np.array([[snap['entries'][i]['x'],snap['entries'][i]['y']] for i in allids]);newreg=np.array([snap['entries'][i]['region'] for i in allids]);newp,newg,_,_=grid(snap['regions'],1.5,bounds);assert np.array_equal(p,newp)
 # B uses original denominator only for like-for-like sensitivity; new classification has 18 domains.
 newden=math.log(len(set(dom.values())));oldden=math.log(len(set(old_domains.values())));growthfields={}
 for attr in ['H','P','Q','B']:
  v=np.array([n[attr] if n[attr] is not None else np.nan for n in nodes]);nv=np.array([n[attr] if n[attr] is not None else np.nan for n in newrows]);
  if attr=='B':nv*=newden/oldden
  f0,_=field(p,g,a,rg,v,'kernel',5);f1,_=field(p,g,a,rg,nv[:len(ids)],'kernel',5);f2,_=field(p,newg,newcoords,newreg,nv,'kernel',5)
  def diff(x,y):
   mask=np.isfinite(x)&np.isfinite(y);return {'common':int(mask.sum()),'MAE':float(abs(x[mask]-y[mask]).mean()) if mask.any() else None,'max_abs':float(abs(x[mask]-y[mask]).max()) if mask.any() else None,'support_mask_change':int((np.isfinite(x)!=np.isfinite(y)).sum())}
  growthfields[attr]={'old_anchors_remeasured':diff(f0,f1),'new_anchors_and_footprint':diff(f0,f2),'new_anchor_only_given_new_values':diff(f1,f2),'fixed_B_normalization':17 if attr=='B' else None,'note':'fixed old viewport; new patch outside viewport may be excluded'}
 payload=read(R/'V3.0.4/data/payload.json');samples={k:{'ids':s['selected'],'excluded':2584-len(s['selected']),'scope':s['scope_note']} for k,s in payload['samples'].items() if k!='direction_fixture'}
 # add exact probability/functional sources where not present, explicit IDs
 display={n['display_id']:n['id'] for n in graph['nodes']};extra=['PR-PROJECTION','FA-QUOTBANACH','FA-BALLFINITE'];samples['fourier_pde']['ids']+= [display[extra[0]]] if display[extra[0]] not in samples['fourier_pde']['ids'] else [];samples['linear']['ids']+= [display[d] for d in extra[1:] if display[d] not in samples['linear']['ids']]
 for s in samples.values():s['excluded']=2584-len(s['ids']);s['records']=[{k:nlookup[i].get(k) for k in ['id','display_id','name','statement','hypotheses']} for i in s['ids']]
 # Local rules are object-specific, not continent-wide: one source per panel, no blend across incomparable units.
 local={'smoothness':{'rule':'f(x)=x|x|','domain':[-1,1],'unit':'function value, real coordinate','source_id':display['K-239CC55EB3'], 'kind':'object_profile'},'linear':{'rule':'x=(3,2), P=(3,0), Q=(0,2)','domain':[0,1],'unit':'Euclidean coordinate pair','source_id':display['K-652A6FA381'],'kind':'object_vector'},'logic_set':{'rule':'P({a,b}) inclusion covers','domain':None,'unit':None,'source_id':display['V14-SET-order'],'kind':'qualitative_DAG'},'fourier_pde':{'rule':'exp(-t)sin x+0.5exp(-4t)sin2x','domain':[0,math.pi],'unit':'finite mode amplitude','source_id':display['COV-HEATMODES'],'kind':'finite_mode'}}
 for rule in local.values():rule['source_role']='related authority entry; numerical example separately constructed and checked, not quoted from authority'
 # explicit overlap/neutral cross-section: overlapping footprints have separate chart readings, no aggregate math value.
 local_test=[]
 for x in np.linspace(-2,2,81):
  left=-1.5<=x<=.3;right=-.3<=x<=1.5;lv=(x+.6)*abs(x+.6) if left and abs(x+.6)<=1 else None;rv=[3*(x+.3)/1.8,2*(x+.3)/1.8] if right else None
  local_test.append({'x':float(x),'neutral':{'math_value':lv if lv is not None and not right else rv if rv is not None and not left else None,'rule':'smoothness' if lv is not None and not right else 'linear' if rv is not None and not left else None},'independent':{'smoothness':lv,'linear':rv},'overlap':bool(left and right),'environment_only':True})
 sources={n['id']:{k:n.get(k) for k in ['id','display_id','name','statement','hypotheses']} for n in graph['nodes']}
 data={'version':'V3.0.8','authority_sha256':sha(AUTH),'layout':BASE,'layout_source_sha256':sha(R/'V3.0.5/data/layouts.json'),'attribute_source_sha256':sha(R/'V3.0.7/data/nodes.json'),'bounds':bounds,'step':1.5,'shape':shape,'regions':{k:{'center':r['center'],'radius':r['radius']} for k,r in regions.items()},'grid_regions':g.tolist(),'surfaces':surfaces,'metrics':metrics,'sensitivity':sensitivity,'growth':{'parent_snapshot_key':'baseline/0.25/breadth/joint|anchor_first|affinity_change','old_coordinate_max_displacement':oldmove,'source':str((R/'V3.0.7/data/report.json').relative_to(ROOT)),'source_growth_data':growth.get('growth',growth.get('stability',{})),'field_sensitivity':growthfields,'note':'new graph H/P/Q/B comparison from V307; no semantic ground truth for interpolation'},'samples':samples,'local_rules':local,'local_transition':local_test,'anchors':{i:{**pos[i],**nodes[lookup[i]]} for i in ids},'sources':sources,'meaning':'All H/P/Q/B are registered graph proxies. Null is unknown; neighborhood estimate is not the anchor observation. Strict order test is meaningful for H only. No formal geography.'}
 dump(out/'fields.json',data);dump(out/'metrics.json',{'metrics':metrics,'sensitivity':sensitivity,'growth':data['growth'],'samples':{k:{'ids':s['ids'],'excluded':s['excluded']} for k,s in samples.items()},'local_rules':local,'local_transition':local_test})
 template=(H/'map.html').read_text();(out/'attribute_map.html').write_text(template.replace('__PAYLOAD__',json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('</','<\\/')));print('V308',len(ids),len(metrics),shape,'H nearest/kernel scale5',metrics['H/nearest/5'],metrics['H/kernel/5'])
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=H/'data');build(p.parse_args().out)
