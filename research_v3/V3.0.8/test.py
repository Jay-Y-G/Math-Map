from pathlib import Path
import json,math,hashlib,sys
import numpy as np
from templates import validate,render
from field import field,read,H,AUTH
D=read(H/'data/fields.json');assert D['authority_sha256']==hashlib.sha256(AUTH.read_bytes()).hexdigest();assert len(D['anchors'])==2584 and len(D['surfaces'])==24
for k,v in D['surfaces'].items():
 assert len(v)==math.prod(D['shape']) and all(x is None for x,r in zip(v,D['grid_regions']) if r=='unknown');m=D['metrics'][k];assert m['support_cells']==sum(x is not None for x in v) and m['unknown_cells_with_value']==0
for bad in [('unknown','smooth',{}),('continuity_profile','unknown',{}),('continuity_profile','smooth',{'x_range':[-2,2]}),('fourier_modal_profile','fourier',{'plot_x':[-1,10]}),('continuity_profile','smooth',{'samples':True}),('continuity_profile','smooth',{'samples':float('inf')}),('continuity_profile','smooth',{'samples':-1}),('decomposition_vectors','projection',{'origin':[True,0]}),('decomposition_vectors','oblique',{}),('order_nested','powerset',{}),('order_nested','nonlaminar',{}),('order_nested','nested',{}),('continuity_profile','smooth',{'unknown':2})]:assert validate(*bad)['status']=='fallback',bad
assert validate('continuity_profile','smooth',{'x_range':[-1,1]},[-3,3])['status']=='candidate_checked_input'
r=render('continuity_profile','smooth',{'samples':11,'x_range':[-.5,.5],'y_scale':2});assert len(r['math_points'])==11 and r['math_points'][0]==[-.5,-.25] and r['display_points'][0]==[-.5,-.5]
r=render('fourier_modal_profile','fourier',{'sampling':19,'plot_x':[0,math.pi]});assert len(r['math_points'])==19 and abs(r['math_points'][-1][1])<1e-14
r=render('decomposition_vectors','projection',{'vector_scale':2,'origin':[1,2]});assert r['display_vectors'][0]==[7,6]
r=render('order_dag','powerset',{});assert len(r['covers'])==4 and [] in r['sets']
for s in D['samples'].values():assert len(set(s['ids']))==len(s['ids']) and len(s['ids'])+s['excluded']==2584
# exact neighborhood fixture: missing is not zero; no support outside; positive support stays in region.
a=np.array([[0.,0.],[1.,0.],[.5,0.]]);g=np.array(['A','A','B']);v=np.array([0.,2.,9.]);f,c=field(np.array([[0.,0.],[.5,0.],[10,0.],[.5,0.]]),np.array(['A','A','A','unknown']),a,g,v,'kernel',1.1);assert f[0]>0 and f[1]==1 and math.isnan(f[2]) and math.isnan(f[3]);print('PASS 24 surface masks, 13 invalid template cases, 5 positive scope/parameter cases, source identities and bounded support fixture')
assert len(D['local_rules'])==4 and all(r['source_id'] in D['anchors'] for r in D['local_rules'].values())
assert any(x['overlap'] for x in D['local_transition'])
assert all(x['neutral']['math_value'] is None and x['neutral']['rule'] is None for x in D['local_transition'] if x['overlap'])
assert all(x['neutral']['math_value'] is None for x in D['local_transition'] if not any(y is not None for y in x['independent'].values()))
assert D['growth']['old_coordinate_max_displacement']<1e-7 and len(D['growth']['field_sensitivity'])==4
assert validate('fourier_modal_profile','fourier',{'plot_y':[-2,2]})['status']=='fallback'
assert render('fourier_modal_profile','fourier',{},time=-1)['status']=='fallback'
print('PASS overlap/neutral mask, isolated growth field comparison, unrendered parameter and invalid mathematical time rejection')
