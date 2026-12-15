"""Scoped template adapter; never accepts an unverified caller's assumptions."""
from pathlib import Path
import importlib.util,json,math
H=Path(__file__).resolve().parent;P=H.parent/'V3.0.4';s=importlib.util.spec_from_file_location('old304',P/'generate.py');M=importlib.util.module_from_spec(s);s.loader.exec_module(M)
REG=json.loads((P/'data/template_registry.json').read_text());EX=json.loads((P/'data/template_examples.json').read_text())
def validate(t,e,params,viewport=None):
 def fail(reason,template='neutral_text'):return {'status':'fallback','template':template,'requested_template':t,'example':e,'reason':reason}
 if not isinstance(t,str) or t not in REG:return fail('unknown template')
 if not isinstance(e,str) or e not in EX:return fail('unknown example')
 if not isinstance(params,dict):return fail('invalid parameter object')
 if viewport is not None and (not isinstance(viewport,list) or len(viewport)!=2 or any(type(x) not in (int,float) or not math.isfinite(x) or abs(x)>1e6 for x in viewport) or viewport[0]>=viewport[1]):return fail('invalid display viewport')
 result=M.validate_template(t,e,params,EX,REG)
 if result['status']=='fallback':return result
 if t=='order_nested':
  if any(not x for x in EX[e]['sets']):return fail('empty set is symbolic; use DAG rather than nonempty nested region','order_dag')
  if any(not(set(a)<=set(b) or set(b)<=set(a)) for a in EX[e]['sets'] for b in EX[e]['sets']):return fail('incomparable subsets; use DAG','order_dag')
 domain={'smooth':[-1,1],'fourier':[0,math.pi]}.get(e)
 for k in ('x_range','plot_x'):
  if k in params and domain and not(domain[0]<=params[k][0]<params[k][1]<=domain[1]):return fail('evaluation outside frozen example domain; viewport is separate')
 supported={'continuity_profile':{'x_range','samples','y_scale'},'fourier_modal_profile':{'plot_x','sampling'},'decomposition_vectors':{'vector_scale','origin'},'order_dag':set()}
 if t in supported and set(params)-supported[t]:return fail('parameter not rendered by new adapter')
 if t not in supported and params:return fail('parameter unsupported by new adapter')
 result['evaluation_domain']=domain;result['viewport']=viewport;result['note']='Frozen example only; no global math claim';return result

def render(t,e,p,viewport=None,time=.2):
 r=validate(t,e,p,viewport)
 if r['status']=='fallback':return r
 if t in ('continuity_profile','fourier_modal_profile'):
  if e=='fourier' and (type(time) not in (float,int) or not math.isfinite(time) or not 0<=time<=10):return {**r,'status':'fallback','template':'neutral_text','reason':'time outside validated nonnegative range [0,10]'}
  lo,hi=p.get('x_range',p.get('plot_x',r['evaluation_domain']));n=p.get('samples',p.get('sampling',81));
  if n<2:return {**r,'status':'fallback','template':'neutral_text','reason':'need >=2 samples'}
  x=[lo+(hi-lo)*i/(n-1) for i in range(n)]; y=[a*abs(a) if e=='smooth' else math.exp(-time)*math.sin(a)+.5*math.exp(-4*time)*math.sin(2*a) for a in x];r['math_points']=list(map(list,zip(x,y)));r['display_points']=[[a,b*p.get('y_scale',1)] for a,b in zip(x,y)];r['math_time']=time if e=='fourier' else None
 if t=='decomposition_vectors':
  x,pv,q=EX[e]['vectors']; scale=p.get('vector_scale',1);o=p.get('origin',[0,0]);r['math_vectors']=[x,pv,q];r['display_vectors']=[[o[0]+scale*a,o[1]+scale*b] for a,b in [x,pv,q]]
 if t=='order_dag':
  sets=[set(x) for x in EX[e]['sets']];r['covers']=[[i,j] for i,a in enumerate(sets) for j,b in enumerate(sets) if a<b and not any(a<c<b for c in sets)];r['sets']=EX[e]['sets']
 return r
