/* Math graph view engine v1.2.1. Pure view data; never mutates the knowledge graph. */
(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.MathGraphView=api;})(typeof globalThis!=='undefined'?globalThis:this,function(){
'use strict';
const VERSION='2.2.8-INVERSE-MANIFOLD';
function hash(s){let h=2166136261;for(let i=0;i<s.length;i++){h^=s.charCodeAt(i);h=Math.imul(h,16777619);}return(h>>>0).toString(16).padStart(8,'0');}
function primary(n){return n.catalog_memberships.find(m=>!m.startsWith('INT:'))||n.catalog_memberships[0];}
function memberships(data,n){return [...new Set([...n.catalog_memberships,...(data.catalog.membership_overlays||[]).filter(r=>r.node_id===n.id).map(r=>r.module_id)])];}
function domainTags(data,n){return [...new Set([...n.domains,...(data.catalog.membership_overlays||[]).filter(r=>r.node_id===n.id).map(r=>r.domain_id)])];}
function buildModel(data){
 const nodes=new Map(data.nodes.map(n=>[n.id,n])),edges=new Map(data.relations.map(e=>[e.id,e])),modules=new Map(),domains=new Map(),groups=new Map(),nodeTheory=new Map(),nodeModule=new Map(),nodeDomain=new Map(),out=new Map(),inc=new Map();
 const domainNames=new Map(data.catalog.domains.map(d=>[d.id,d.name]));
 for(const m of data.catalog.modules){const id='view:module:'+m.id,did='view:domain:'+m.parent_domain;const g={id,level:2,kind:'module',name:m.name,source_module:m.id,parent_id:did,members:[],children:[],basis:'existing_catalog',evidence_ids:[],semantic_status:'display_only'};modules.set(m.id,g);groups.set(id,g);if(!domains.has(did)){const d={id:did,level:1,kind:'domain',name:domainNames.get(m.parent_domain)||m.parent_domain,source_domain:m.parent_domain,parent_id:null,members:[],children:[],basis:'existing_catalog_parent',evidence_ids:[],semantic_status:'display_only'};domains.set(did,d);groups.set(did,d);}domains.get(did).children.push(id);}
 for(const g of modules.values())g.reused_node_ids=(data.catalog.membership_overlays||[]).filter(r=>r.module_id===g.source_module).map(r=>r.node_id);
 for(const n of data.nodes){const mid=primary(n),m=modules.get(mid);if(!m)throw Error('Missing display module '+mid);m.members.push(n.id);domains.get(m.parent_id).members.push(n.id);nodeModule.set(n.id,m.id);nodeDomain.set(n.id,m.parent_id);}
 for(const e of data.relations){for(const [index,k]of [[out,e.source],[inc,e.target]]){if(!index.has(k))index.set(k,[]);index.get(k).push(e);}}
 // Display groups use only explicit outline/refinement/proof registration, never title similarity.
 const stars=new Map();for(const e of data.relations){if(e.type!=='topic_contains')continue;if(nodeModule.get(e.source)!==nodeModule.get(e.target))continue;if(!stars.has(e.source))stars.set(e.source,{members:new Set([e.source]),evidence:[]});stars.get(e.source).members.add(e.target);stars.get(e.source).evidence.push(e.id);}
 const candidates=[...stars].filter(([p,s])=>s.members.size>=3&&s.members.size<=Math.max(8,Math.ceil(groups.get(nodeModule.get(p)).members.length*.65))).sort((a,b)=>a[1].members.size-b[1].members.size||a[0].localeCompare(b[0]));
 function registerTheory(parent,members,basis,evidence,name){
  const m=groups.get(nodeModule.get(parent));members=[...members].filter(id=>!nodeTheory.has(id));if(members.length<2)return;
  // Retain the v1.2 primary membership and group ID. The anchor is a role, not ownership.
  const id='view:theory:'+hash(basis+':'+parent+':'+members.slice().sort().join('|')),owned=members.includes(parent);
  const g={id,level:3,kind:'theory',name,parent_id:m.id,members:members.slice().sort(),children:members.slice().sort(),basis,evidence_ids:evidence,semantic_status:'display_only',mathematical_equivalence_claim:false,
   core_node_id:parent,core_membership:owned?'member':'reference',
   collection_semantics:owned?(basis==='registered_proof_bundle'?'statement_and_proof':'core_and_contents'):'related_collection_with_referenced_core',
   display_name:owned?name:nodes.get(parent).name+' · 相关内容'};
  groups.set(id,g);m.children.push(id);for(const n of members)nodeTheory.set(n,id);
 }
 for(const [parent,s]of candidates)registerTheory(parent,s.members,'registered_outline',s.evidence,nodes.get(parent).name+' · 内容组');
 for(const n of data.nodes){if(!n.proofs?.length)continue;const proofNodes=n.proofs.map(p=>p.node_id).filter(id=>nodes.has(id)&&nodeModule.get(id)===nodeModule.get(n.id));if(!proofNodes.length)continue;registerTheory(n.id,[n.id,...proofNodes],'registered_proof_bundle',(inc.get(n.id)||[]).filter(e=>e.type==='proof_of').map(e=>e.id),n.name+' · 命题与证明');}
 for(const m of modules.values())for(const id of m.members)if(!nodeTheory.has(id))m.children.push(id);
 // Resolve references after all primary display owners are known. No virtual knowledge IDs.
 const nodeDisplayGroups=new Map();
 for(const g of groups.values())if(g.kind==='theory'){
  const evidenceNodes=new Set([g.core_node_id,...g.evidence_ids.flatMap(id=>{const e=edges.get(id);return[e.source,e.target];})]);
  g.reference_node_ids=[...evidenceNodes].filter(id=>!g.members.includes(id)).sort();
  g.references=g.reference_node_ids.map(id=>({node_id:id,role:id===g.core_node_id?'core':'related',owner_group_id:nodeTheory.get(id)||null,owner_module_id:nodeModule.get(id),evidence_ids:g.evidence_ids.filter(eid=>{const e=edges.get(eid);return e.source===id||e.target===id;}),reason:'primary_display_owner_elsewhere'}));
  for(const id of new Set([...g.members,...g.reference_node_ids,g.core_node_id])){
   if(!nodeDisplayGroups.has(id))nodeDisplayGroups.set(id,[]);
   nodeDisplayGroups.get(id).push({group_id:g.id,roles:[...(id===g.core_node_id?['core']:[]),...(g.members.includes(id)?['member']:['reference'])]});
  }
 }
 // Equivalence components are optional overlays, backed only by explicit equivalence relation IDs.
 const equivalenceGroups=[],contexts=new Map();
 for(const e of data.relations)if(e.type==='equivalence'){const key=e.equivalence_context||'legacy';if(!contexts.has(key))contexts.set(key,[]);contexts.get(key).push(e);}
 for(const [contextId,contextEdges]of contexts){
  const eqAdj=new Map();for(const e of contextEdges)for(const[a,b]of [[e.source,e.target],[e.target,e.source]]){if(!eqAdj.has(a))eqAdj.set(a,[]);eqAdj.get(a).push({id:b,edge:e.id});}
  const seen=new Set();for(const start of [...eqAdj.keys()].sort()){if(seen.has(start))continue;const queue=[start],members=[],eids=new Set();seen.add(start);for(let i=0;i<queue.length;i++){members.push(queue[i]);for(const r of eqAdj.get(queue[i])||[]){eids.add(r.edge);if(!seen.has(r.id)){seen.add(r.id);queue.push(r.id);}}}
   const evidence=[...eids].sort(),context=(data.equivalence_contexts||[]).find(c=>c.id===contextId),g={id:'view:equivalence:'+hash(evidence.join('|')),level:3,kind:'equivalence',name:context?.name||'已登记等价表述 · '+members.length+'项',parent_id:null,members:members.sort(),children:members.sort(),basis:'explicit_equivalence_relations',evidence_ids:evidence,conditions:context?.conditions||[...new Set(evidence.flatMap(id=>edges.get(id).conditions))],verification_statuses:[...new Set(evidence.map(id=>edges.get(id).verification_status))],semantic_status:'display_only',mathematical_equivalence_claim:'only_as_recorded_in_evidence',equivalence_context:contextId};groups.set(g.id,g);equivalenceGroups.push(g);
  }
 }

 const edgeOrder=new Map(data.relations.map((e,i)=>[e.id,i]));for(const g of groups.values()){const set=new Set(g.members),incident=new Set();for(const id of set)for(const e of [...(out.get(id)||[]),...(inc.get(id)||[])])incident.add(e.id);g.internal_relation_ids=[];g.external_relation_ids=[];for(const eid of [...incident].sort((a,b)=>edgeOrder.get(a)-edgeOrder.get(b))){const e=edges.get(eid),a=set.has(e.source),b=set.has(e.target);if(a&&b)g.internal_relation_ids.push(e.id);else if(a||b)g.external_relation_ids.push(e.id);}}
 const symmetric=new Map();for(const e of data.relations)if(isSymmetric(e))for(const id of new Set([e.source,e.target])){if(!symmetric.has(id))symmetric.set(id,[]);symmetric.get(id).push(e);}
 const model={version:VERSION,data,nodes,edges,modules,domains,groups,nodeTheory,nodeModule,nodeDomain,out,inc,symmetric,nodeDisplayGroups,equivalenceGroups};model.group_audit=validateGroups(model);return model;
}
// Direction is navigation metadata only; original relation records stay byte-for-byte intact.
const STRICT_TYPES=new Set(['logical_dependency','definition_dependency']);
const TYPE_DIRECTIONS=Object.freeze({logical_dependency:'directed',definition_dependency:'directed',equivalence:'symmetric',generalization:'directed',structural_membership:'directed',structural_correspondence:'directed',application:'directed',analogy:'directed',topic_contains:'directed',concept_prerequisite:'directed',source_reference:'directed',refinement:'directed',proof_of:'directed',counterexample_to:'directed'});
function isSymmetric(e){if(STRICT_TYPES.has(e.type))return false;return TYPE_DIRECTIONS[e.type]==='symmetric'||e.symmetric===true;}
function isStrict(e){return e.strict_eligible===true&&STRICT_TYPES.has(e.type)&&!isSymmetric(e);}
function traverse(model,start,direction='up',{accept=()=>true,transitive=true,mode='navigation'}={}){
 const nodes=new Set(),edges=new Set(),symmetricNodes=new Set(),symmetricEdges=new Set();if(!model.nodes.has(start))return{nodes,edges,symmetricNodes,symmetricEdges};
 const queue=[start];nodes.add(start);
 for(let i=0;i<queue.length;i++){
  const at=queue[i],steps=[];
  if(mode!=='symmetric')for(const e of (direction==='up'?model.inc:model.out).get(at)||[]){if(isSymmetric(e)||!accept(e)||(mode==='strict'&&!isStrict(e)))continue;steps.push({e,next:direction==='up'?e.source:e.target,symmetric:false});}
  if(mode!=='strict')for(const e of model.symmetric.get(at)||[]){if(accept(e))steps.push({e,next:e.source===at?e.target:e.source,symmetric:true});}
  for(const {e,next,symmetric}of steps){edges.add(e.id);if(symmetric){symmetricEdges.add(e.id);symmetricNodes.add(at);symmetricNodes.add(next);}if(!nodes.has(next)){nodes.add(next);if(transitive)queue.push(next);}}
 }
 return{nodes,edges,symmetricNodes,symmetricEdges};
}
function validateGroups(model){
 const issues=[],rows=[],owners=new Map(),add=(g,code,node_id=null)=>issues.push({group_id:g.id,code,node_id});
 for(const g of model.groups.values())if(g.kind==='theory'){
  const members=new Set(g.members),references=new Set(g.reference_node_ids),core=g.core_node_id;
  if(!model.nodes.has(core))add(g,'missing_core',core);
  if(members.size!==g.members.length)add(g,'duplicate_member');
  if(references.size!==g.reference_node_ids.length)add(g,'duplicate_reference');
  const expected=new Set([core]);
  for(const id of g.evidence_ids){const e=model.edges.get(id);if(!e){add(g,'missing_evidence',id);continue;}expected.add(e.source);expected.add(e.target);
   if(g.basis==='registered_outline'&&(e.type!=='topic_contains'||e.source!==core))add(g,'outline_core_evidence_mismatch',id);
   if(g.basis==='registered_proof_bundle'&&(e.type!=='proof_of'||e.target!==core))add(g,'proof_core_evidence_mismatch',id);
  }
  for(const id of members){if(!model.nodes.has(id))add(g,'missing_member',id);if(owners.has(id))add(g,'duplicate_primary_owner',id);owners.set(id,g.id);if(model.nodeTheory.get(id)!==g.id)add(g,'owner_index_mismatch',id);if(!expected.has(id))add(g,'member_without_evidence',id);}
  for(const id of expected)if(!members.has(id)&&!references.has(id))add(g,'unaccounted_evidence_endpoint',id);
  for(const id of references){if(!model.nodes.has(id))add(g,'missing_reference',id);if(members.has(id)||!expected.has(id))add(g,'invalid_reference_role',id);const ref=g.references.find(r=>r.node_id===id);if(!ref||ref.owner_group_id!==(model.nodeTheory.get(id)||null)||ref.owner_module_id!==model.nodeModule.get(id))add(g,'reference_owner_mismatch',id);if(ref&&ref.role!==(id===core?'core':'related'))add(g,'reference_core_role_mismatch',id);const expectedEvidence=g.evidence_ids.filter(eid=>{const e=model.edges.get(eid);return e&&(e.source===id||e.target===id);});if(ref&&JSON.stringify(ref.evidence_ids)!==JSON.stringify(expectedEvidence))add(g,'reference_evidence_mismatch',id);}
  if(g.core_membership!==(members.has(core)?'member':'reference'))add(g,'core_membership_mismatch',core);
  if(!members.has(core)&&g.collection_semantics!=='related_collection_with_referenced_core')add(g,'external_core_semantics_missing',core);
  rows.push({group_id:g.id,core_node_id:core,core_membership:g.core_membership,member_count:members.size,reference_count:references.size,collection_semantics:g.collection_semantics});
 }
 return{checked_groups:rows.length,external_core_groups:rows.filter(r=>r.core_membership==='reference').length,groups_with_references:rows.filter(r=>r.reference_count>0).length,issues,rows};
}
// One screen-space placement pass for region, group and entity labels; never moves nodes.
function placeLabels(candidates,nodeBoxes,width,height,previous=new Map()){
 const placed=[],hidden=[],choices=new Map(),overlaps=(a,b)=>a.x<b.x+b.w+3&&a.x+a.w+3>b.x&&a.y<b.y+b.h+3&&a.y+a.h+3>b.y;
 for(const c of candidates.slice().sort((a,b)=>a.priority-b.priority||a.id.localeCompare(b.id))){
  const order=c.options.map((_,i)=>i),old=previous.get(c.id);if(old<=3&&order.includes(old))order.splice(0,0,...order.splice(order.indexOf(old),1));let chosen=null;
  for(const i of order){const b={...c.options[i],w:c.w,h:c.h};if(b.x<5||b.y<5||b.x+b.w>width-5||b.y+b.h>height-5)continue;if(placed.some(p=>overlaps(b,p.box))||nodeBoxes.some(n=>overlaps(b,n)))continue;chosen={...c,box:b,option:i};break;}
  if(chosen){placed.push(chosen);choices.set(c.id,chosen.option);}else hidden.push(c.id);
 }
 return{placed,hidden,choices};
}
function neighborPairs(points,cell,fn){const bins=new Map();for(const p of points){const cx=Math.floor(p.x/cell),cy=Math.floor(p.y/cell);for(let dx=-1;dx<=1;dx++)for(let dy=-1;dy<=1;dy++)for(const q of bins.get((cx+dx)+','+(cy+dy))||[])fn(p,q);const key=cx+','+cy;if(!bins.has(key))bins.set(key,[]);bins.get(key).push(p);}}
function hull(points){const p=points.slice().sort((a,b)=>a.x-b.x||a.y-b.y);if(p.length<3)return p;const cross=(o,a,b)=>(a.x-o.x)*(b.y-o.y)-(a.y-o.y)*(b.x-o.x),lo=[],hi=[];for(const v of p){while(lo.length>1&&cross(lo.at(-2),lo.at(-1),v)<=0)lo.pop();lo.push(v);}for(let i=p.length-1;i>=0;i--){const v=p[i];while(hi.length>1&&cross(hi.at(-2),hi.at(-1),v)<=0)hi.pop();hi.push(v);}lo.pop();hi.pop();return lo.concat(hi);}
function bounds(points,pad=0){if(!points.length)return{x:0,y:0,w:1,h:1};const x=Math.min(...points.map(p=>p.x-(p.w||0)/2))-pad,y=Math.min(...points.map(p=>p.y-(p.h||0)/2))-pad,r=Math.max(...points.map(p=>p.x+(p.w||0)/2))+pad,b=Math.max(...points.map(p=>p.y+(p.h||0)/2))+pad;return{x,y,w:r-x,h:b-y};}
function computeLayout(model){
 const start=Date.now(),positions=new Map(),regions=new Map(),locals=new Map(),moduleList=[...model.modules.values()].sort((a,b)=>a.id.localeCompare(b.id));let collisionChecks=0;
 for(const m of moduleList){
  const ids=m.members.slice().sort(),set=new Set(ids),es=model.data.relations.filter(e=>set.has(e.source)&&set.has(e.target)),strict=es.filter(e=>e.strict_eligible),adj=new Map(ids.map(id=>[id,[]])),indeg=new Map(ids.map(id=>[id,0])),rank=new Map(ids.map(id=>[id,0])),neighbors=new Map(ids.map(id=>[id,[]]));
  for(const e of es){if(e.source===e.target)continue;neighbors.get(e.source).push(e.target);neighbors.get(e.target).push(e.source);if(e.strict_eligible){adj.get(e.source).push(e.target);indeg.set(e.target,indeg.get(e.target)+1);}}
  const queue=ids.filter(id=>!indeg.get(id));for(let i=0;i<queue.length;i++)for(const target of adj.get(queue[i])){rank.set(target,Math.max(rank.get(target),rank.get(queue[i])+1));indeg.set(target,indeg.get(target)-1);if(!indeg.get(target))queue.push(target);}
  // Strict rank is local diagram direction, never a claim about mathematical depth.
  const levels=new Map();for(const id of ids){const r=rank.get(id);if(!levels.has(r))levels.set(r,[]);levels.get(r).push(id);}
  const order=new Map();for(const arr of levels.values())arr.forEach((id,i)=>order.set(id,i));
  for(let sweep=0;sweep<6;sweep++){const lev=[...levels.keys()].sort((a,b)=>sweep%2?b-a:a-b);for(const l of lev){levels.get(l).sort((a,b)=>{const score=id=>{const ns=neighbors.get(id).filter(q=>rank.get(q)!==l);return ns.length?ns.reduce((s,q)=>s+order.get(q),0)/ns.length:order.get(id);};return score(a)-score(b)||a.localeCompare(b);});levels.get(l).forEach((id,i)=>order.set(id,i));}}
  const points=[];for(const [r,arr]of levels){const cols=Math.max(1,Math.ceil(Math.sqrt(arr.length/2.4)));arr.forEach((id,i)=>{const n=model.nodes.get(id),p={id,x:r*205+(i%cols)*147,y:Math.floor(i/cols)*80,w:Math.max(100,Math.min(142,n.name.length*7+18)),h:54,rank:r};points.push(p);});}
  // Spread disconnected rank-zero nodes rather than a single tall lane; linked ranks remain ordered.
  if(levels.size>1){const ranges=new Map();let cursor=0;for(const r of [...levels.keys()].sort((a,b)=>a-b)){const ps=points.filter(p=>p.rank===r),min=Math.min(...ps.map(p=>p.x-p.w/2)),max=Math.max(...ps.map(p=>p.x+p.w/2)),shift=cursor-min;for(const p of ps)p.x+=shift;ranges.set(r,{min:cursor,max:max+shift});cursor=max+shift+74;}}
  const anchor=new Map(points.map(p=>[p.id,{x:p.x,y:p.y}])),pm=new Map(points.map(p=>[p.id,p]));
  for(let tick=0;tick<36;tick++){
   const delta=new Map(points.map(p=>[p.id,{x:(anchor.get(p.id).x-p.x)*.13,y:(anchor.get(p.id).y-p.y)*.08}]));
   for(const e of es){const a=pm.get(e.source),b=pm.get(e.target),dy=b.y-a.y,w=e.strict_eligible?.026:e.type==='proof_of'?.018:.004;delta.get(a.id).y+=dy*w;delta.get(b.id).y-=dy*w;}
   neighborPairs(points,210,(a,b)=>{collisionChecks++;const ox=(a.w+b.w)/2+14-Math.abs(a.x-b.x),oy=(a.h+b.h)/2+16-Math.abs(a.y-b.y);if(ox<=0||oy<=0)return;if(oy<ox||a.rank!==b.rank){const sign=a.y===b.y?(a.id<b.id?-1:1):Math.sign(a.y-b.y);delta.get(a.id).y+=sign*oy*.53;delta.get(b.id).y-=sign*oy*.53;}else{const sign=a.x===b.x?(a.id<b.id?-1:1):Math.sign(a.x-b.x);delta.get(a.id).x+=sign*ox*.5;delta.get(b.id).x-=sign*ox*.5;}});
   for(const p of points){const v=delta.get(p.id);p.x+=Math.max(-12,Math.min(12,v.x));p.y+=Math.max(-14,Math.min(14,v.y));}
  }
  // Final deterministic rectangle separation; ranks with different x bands never swap.
  for(let pass=0;pass<28;pass++){let hits=0;neighborPairs(points,210,(a,b)=>{const ox=(a.w+b.w)/2+8-Math.abs(a.x-b.x),oy=(a.h+b.h)/2+10-Math.abs(a.y-b.y);if(ox>0&&oy>0){hits++;const sign=a.y===b.y?(a.id<b.id?-1:1):Math.sign(a.y-b.y);a.y+=sign*(oy/2+.05);b.y-=sign*(oy/2+.05);}});if(!hits)break;}
  const box=bounds(points,65),cx=box.x+box.w/2,cy=box.y+box.h/2;for(const p of points){p.x-=cx;p.y-=cy;}locals.set(m.id,points);regions.set(m.id,{id:m.id,module:m.source_module,w:box.w,h:box.h});
 }
 const domainIds=[...model.domains.keys()].sort(),centers=moduleList.map((m,i)=>{const g=regions.get(m.id),di=domainIds.indexOf(m.parent_id),angle=2*Math.PI*di/domainIds.length+(i%7)*.12,rr=800+Math.sqrt(i+1)*190;return{id:m.id,x:Math.cos(angle)*rr,y:Math.sin(angle)*rr,w:g.w+100,h:g.h+100,domain:m.parent_id};}),cm=new Map(centers.map(c=>[c.id,c])),links=new Map();
 for(const e of model.data.relations){const a=model.nodeModule.get(e.source),b=model.nodeModule.get(e.target);if(a===b)continue;const key=[a,b].sort().join('|');if(!links.has(key))links.set(key,{a,b,weight:0});links.get(key).weight+=e.strict_eligible?2:1;}
 const maxCell=Math.max(...centers.map(c=>Math.max(c.w,c.h)))+160;
 for(let tick=0;tick<180;tick++){
  const delta=new Map(centers.map(c=>[c.id,{x:-c.x*.0008,y:-c.y*.0008}]));
  for(const e of links.values()){const a=cm.get(e.a),b=cm.get(e.b),dx=b.x-a.x,dy=b.y-a.y,dist=Math.hypot(dx,dy)||1,w=.0015*Math.min(5,Math.sqrt(e.weight)),ideal=(Math.hypot(a.w,a.h)+Math.hypot(b.w,b.h))*.4+180,pull=(dist-ideal)*w;delta.get(a.id).x+=dx/dist*pull;delta.get(a.id).y+=dy/dist*pull;delta.get(b.id).x-=dx/dist*pull;delta.get(b.id).y-=dy/dist*pull;}
  const hubs=new Map();for(const c of centers){if(!hubs.has(c.domain))hubs.set(c.domain,[]);hubs.get(c.domain).push(c);}for(const group of hubs.values()){const x=group.reduce((s,c)=>s+c.x,0)/group.length,y=group.reduce((s,c)=>s+c.y,0)/group.length;for(const c of group){delta.get(c.id).x+=(x-c.x)*.001;delta.get(c.id).y+=(y-c.y)*.001;}}
  neighborPairs(centers,maxCell,(a,b)=>{collisionChecks++;const ox=(a.w+b.w)/2+65-Math.abs(a.x-b.x),oy=(a.h+b.h)/2+65-Math.abs(a.y-b.y);if(ox<=0||oy<=0)return;if(ox<oy*1.9){const sg=a.x===b.x?(a.id<b.id?-1:1):Math.sign(a.x-b.x);delta.get(a.id).x+=sg*ox*.46;delta.get(b.id).x-=sg*ox*.46;}else{const sg=a.y===b.y?(a.id<b.id?-1:1):Math.sign(a.y-b.y);delta.get(a.id).y+=sg*oy*.46;delta.get(b.id).y-=sg*oy*.46;}});
  for(const c of centers){const v=delta.get(c.id);c.x+=Math.max(-70,Math.min(70,v.x));c.y+=Math.max(-70,Math.min(70,v.y));}
 }
 for(let pass=0;pass<180;pass++){let hits=0;neighborPairs(centers,maxCell,(a,b)=>{const ox=(a.w+b.w)/2+45-Math.abs(a.x-b.x),oy=(a.h+b.h)/2+45-Math.abs(a.y-b.y);if(ox<=0||oy<=0)return;hits++;if(ox<oy*1.9){const sg=a.x===b.x?(a.id<b.id?-1:1):Math.sign(a.x-b.x);a.x+=sg*(ox/2+.1);b.x-=sg*(ox/2+.1);}else{const sg=a.y===b.y?(a.id<b.id?-1:1):Math.sign(a.y-b.y);a.y+=sg*(oy/2+.1);b.y-=sg*(oy/2+.1);}});if(!hits)break;}
 for(const m of moduleList){const c=cm.get(m.id),points=locals.get(m.id);for(const p of points)positions.set(p.id,{x:p.x+c.x,y:p.y+c.y,w:p.w,h:p.h,rank:p.rank,module:m.id});const r=regions.get(m.id);r.x=c.x-r.w/2;r.y=c.y-r.h/2;r.cx=c.x;r.cy=c.y;const corners=points.flatMap(p=>[{x:p.x+c.x-p.w/2-35,y:p.y+c.y-p.h/2-35},{x:p.x+c.x+p.w/2+35,y:p.y+c.y-p.h/2-35},{x:p.x+c.x+p.w/2+35,y:p.y+c.y+p.h/2+35},{x:p.x+c.x-p.w/2-35,y:p.y+c.y+p.h/2+35}]);r.hull=hull(corners);}
 const groupPositions=new Map();for(const g of model.groups.values()){const ps=g.members.map(id=>positions.get(id));groupPositions.set(g.id,{x:ps.reduce((s,p)=>s+p.x,0)/ps.length,y:ps.reduce((s,p)=>s+p.y,0)/ps.length,w:g.level===1?245:g.level===2?225:190,h:g.level===1?90:76});}
 return{version:VERSION,positions,regions,groupPositions,metrics:{elapsed_ms:Date.now()-start,collision_checks:collisionChecks,node_count:positions.size,module_count:regions.size},algorithm:'strict local DAG rank + barycentric ordering + spatial collision springs + relation-weighted region packing'};
}
function isOpen(model,state,id,tier,eligible){const g=model.groups.get(id);if(state.overrides?.[id])return state.overrides[id]==='open';if(g.level===1)return tier>=2;if(g.level===2)return tier>=3;return tier>=4;}
function project(model,nodeIds,edgeIds,state,tier=2){
 const eligible=new Set(nodeIds),originalEdges=edgeIds.map(id=>model.edges.get(id)),representatives=new Map(),views=new Map(),stats=new Map();
 function rep(id){const domain=model.nodeDomain.get(id),module=model.nodeModule.get(id),theory=model.nodeTheory.get(id);if(!isOpen(model,state,domain,tier,eligible))return domain;if(!isOpen(model,state,module,tier,eligible))return module;if(theory&&!isOpen(model,state,theory,tier,eligible))return theory;return id;}
 for(const id of nodeIds)representatives.set(id,rep(id));
 for(const gid of state.activeEquivalence||[]){const g=model.groups.get(gid);if(!g||state.overrides?.[gid]!=='closed')continue;const ids=g.members.filter(id=>eligible.has(id));if(ids.length<2||ids.some(id=>model.groups.get(representatives.get(id))?.level<3))continue;for(const id of ids)representatives.set(id,gid);}
 for(const [id,rid]of representatives){if(!views.has(rid)){const g=model.groups.get(rid);views.set(rid,{id:rid,group_id:g?rid:null,level:g?g.level:4,kind:g?.kind||'knowledge',name:g?.display_name||g?.name||model.nodes.get(rid).name,members:[],internal_relation_ids:[],external_relation_ids:[]});}views.get(rid).members.push(id);}
 const buckets=new Map();for(const e of originalEdges){let a=representatives.get(e.source),b=representatives.get(e.target);if(!a||!b)continue;if(a===b){views.get(a).internal_relation_ids.push(e.id);continue;}views.get(a).external_relation_ids.push(e.id);views.get(b).external_relation_ids.push(e.id);if(isSymmetric(e)&&a>b)[a,b]=[b,a];const key=[a,b,e.type,e.verification_status,e.strict_eligible?'strict':'not_strict',isSymmetric(e)?'symmetric':'directed'].join('|');if(!buckets.has(key))buckets.set(key,{id:'view:edge:'+hash(key),source:a,target:b,type:e.type,verification_status:e.verification_status,strict_eligible:e.strict_eligible,symmetric:isSymmetric(e),direction_semantics:isSymmetric(e)?'symmetric':'directed',original_relation_ids:[],display_only:true});buckets.get(key).original_relation_ids.push(e.id);}
 for(const v of views.values()){v.internal_relation_ids.sort();v.external_relation_ids.sort();v.members.sort();}for(const e of buckets.values())e.original_relation_ids.sort();
 return{nodes:[...views.values()],edges:[...buckets.values()],representatives,eligible_node_ids:nodeIds.slice(),original_relation_ids:edgeIds.slice(),internal_count:[...views.values()].reduce((s,v)=>s+v.internal_relation_ids.length,0)};
}
function segmentBlocked(a,b,rect){const eps=.02,x0=rect.x+eps,y0=rect.y+eps,x1=rect.x+rect.w-eps,y1=rect.y+rect.h-eps,dx=b.x-a.x,dy=b.y-a.y;let lo=0,hi=1;for(const [p,q]of [[-dx,a.x-x0],[dx,x1-a.x],[-dy,a.y-y0],[dy,y1-a.y]]){if(Math.abs(p)<1e-9){if(q<0)return false;}else{const t=q/p;if(p<0)lo=Math.max(lo,t);else hi=Math.min(hi,t);if(lo>hi)return false;}}return hi>=lo&&hi>0&&lo<1;}
function port(r,t){const dx=t.x-r.cx,dy=t.y-r.cy,k=1/Math.max(Math.abs(dx)/(r.w/2+34),Math.abs(dy)/(r.h/2+34),1e-9);return{x:r.cx+dx*k,y:r.cy+dy*k};}
function router(layout){const cache=new Map();return function route(a,b,sourceModule,targetModule){if(sourceModule===targetModule||!layout.regions.has(sourceModule)||!layout.regions.has(targetModule))return[a,b];const reverse=sourceModule>targetModule,key=[sourceModule,targetModule].sort().join('|');let path=cache.get(key);if(!path){const r1=layout.regions.get(reverse?targetModule:sourceModule),r2=layout.regions.get(reverse?sourceModule:targetModule),s=port(r1,{x:r2.cx,y:r2.cy}),t=port(r2,{x:r1.cx,y:r1.cy}),margin=30,rects=[...layout.regions.values()].filter(r=>r.id!==r1.id&&r.id!==r2.id).map(r=>({x:r.x-margin,y:r.y-margin,w:r.w+margin*2,h:r.h+margin*2}));if(!rects.some(r=>segmentBlocked(s,t,r)))path=[s,t];else{const xs=[s.x,t.x],ys=[s.y,t.y],near=rects.filter(r=>r.x+r.w>Math.min(...xs)-900&&r.x<Math.max(...xs)+900&&r.y+r.h>Math.min(...ys)-900&&r.y<Math.max(...ys)+900),points=[s,t,...near.flatMap(r=>[{x:r.x-1,y:r.y-1},{x:r.x+r.w+1,y:r.y-1},{x:r.x+r.w+1,y:r.y+r.h+1},{x:r.x-1,y:r.y+r.h+1}])],dist=points.map(()=>Infinity),prev=points.map(()=>-1),done=new Set();dist[0]=0;for(let round=0;round<points.length;round++){let u=-1;for(let i=0;i<points.length;i++)if(!done.has(i)&&(u<0||dist[i]<dist[u]))u=i;if(u<0||!isFinite(dist[u]))break;if(u===1)break;done.add(u);for(let v=0;v<points.length;v++){if(v===u||done.has(v)||near.some(r=>segmentBlocked(points[u],points[v],r)))continue;const nd=dist[u]+Math.hypot(points[v].x-points[u].x,points[v].y-points[u].y);if(nd<dist[v]){dist[v]=nd;prev[v]=u;}}}if(isFinite(dist[1])){path=[];for(let v=1;v>=0;v=prev[v]){path.push(points[v]);if(v===0)break;}path.reverse();}else path=[s,t];}cache.set(key,path);}return[a,...(reverse?path.slice().reverse():path),b];};}
function serializeModel(model){return{view_schema_version:VERSION,mathematical_facts:false,domain_policy:'existing module.parent_domain, unchanged',primary_membership_policy:'first existing non-INT module, same as v1.1',direction_semantics:TYPE_DIRECTIONS,group_consistency:model.group_audit,groups:[...model.groups.values()].map(g=>({...g})),grouping_note:'Content groups use existing topic_contains; proof bundles use registered proof IDs; equivalence overlays use only explicit equivalence IDs. Core anchors, primary members and cross-references are separate roles pointing to original IDs. No name similarity grouping.'};}
function serializeLayout(layout){return{view_schema_version:VERSION,mathematical_facts:false,algorithm:layout.algorithm,positions:Object.fromEntries(layout.positions),regions:[...layout.regions.values()],group_positions:Object.fromEntries(layout.groupPositions),metrics:layout.metrics};}
return{VERSION,memberships,domainTags,TYPE_DIRECTIONS,isSymmetric,isStrict,traverse,validateGroups,placeLabels,hash,primary,buildModel,computeLayout,project,isOpen,router,hull,bounds,segmentBlocked,serializeModel,serializeLayout};
});
