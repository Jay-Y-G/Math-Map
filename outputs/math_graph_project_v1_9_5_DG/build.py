"""Deterministic offline publication from one authoritative JSON. stdlib only."""
from pathlib import Path
import argparse,json,re,hashlib
ap=argparse.ArgumentParser();ap.add_argument('--project-root',type=Path,default=Path(__file__).resolve().parent);ap.add_argument('--data',type=Path);ap.add_argument('--cases',type=Path);ap.add_argument('--output',type=Path);a=ap.parse_args();P=a.project_root.resolve()
raw=(a.data or P/'data/math_knowledge_graph.json').read_bytes();d=json.loads(raw);assets=(P/'src/offline-katex.html').read_text(encoding='utf8');style=re.search(r'<style id="katex-style">.*?</style>',assets,re.S).group();script=re.search(r'<script id="katex-engine">.*?</script>',assets,re.S).group()
def payload(x):return json.dumps(x,ensure_ascii=False,separators=(',',':')).replace('</',r'<\/')
def esc(s):return s.replace('</',r'<\/')
# This sidecar is a derived compatibility artifact, never another write authority.
data_payload=payload(d)
if not a.data and not a.output:(P/'data/graph_data_payload.txt').write_text(data_payload,encoding='utf8')
casepath=a.cases or P/'representations/cases.json';cases=json.loads(casepath.read_bytes())if casepath.exists()else dict(schema_version='1.0',cases=[])
shell=(P/'src/template.html').read_text(encoding='utf8').replace('__KATEX_STYLE__',style).replace('__KATEX_SCRIPT__',script).replace('__VIEW_VERSION__',d['dataset_version']).replace('__DATA__',data_payload)
probe=(P/'src/performance_probe.js').read_text(encoding='utf8');shell=shell.replace('<head>','<head><script>'+esc(probe)+'</script>',1)
config={'view_schema_version':d['dataset_version'],'mathematical_facts':False,'knowledge_sha256':hashlib.sha256(raw).hexdigest(),'data_version':d['dataset_version'],'representation_schema':'1.0'}
macro=json.loads((P/'layout_v151/macro_plans.json').read_bytes());public={k:macro[k]for k in ['version','display_only','default_mode','selected','baseline_rectangles','selection_reason']};public['config']={'min_gap':macro['config']['min_gap']};public['overview']=json.loads((P/'view_fix_v1511/overview_plans.json').read_bytes());public['plans']={k:{'rectangles':v['rectangles'],'evaluations':v['evaluations'],'common_balanced_score':v['common_balanced_score']}for k,v in macro['plans'].items()}
# Keep historical placement plans and scores intact; add a display-only anchor.
overlay_path = 'audit_v190_NUM/layout_overlay.json'
overlay = json.loads((P/overlay_path).read_bytes())
domain = overlay['domain']
for key, rectangle in overlay['overview'].items():
    public['overview']['variants'][key]['rectangles'].append(dict(id=domain, **rectangle))
for plan in public['plans'].values():
    plan['rectangles'].append(dict(id=domain, **overlay['module_anchor']))
shell+='<script id="macro-positions" type="application/json">'+payload(public)+'</script><script id="math-cases" type="application/json">'+payload(cases)+'</script>'
import sys
sys.path.insert(0,str(P/'tools'))
from route_P0 import digest, validate
routes={'routes':{},'records':[]}
evidence_paths=[overlay_path,'tools/route_P0.py','tools/repair_P0.py']
if casepath.is_file() and casepath.resolve().is_relative_to(P):
    evidence_paths.append(casepath.resolve().relative_to(P).as_posix())
legacy_layers=('audit_v182_P0','audit_v183_RN','audit_v184_PID','audit_v190_NUM','audit_v191_TOP','audit_v192_SH','audit_v193_CELL','audit_v194_ATX','audit_v195_DG','audit_v196_GB','audit_v197_DR','audit_v198_DC','audit_v199_CUP','audit_v1910_VB','audit_v1911_EC','audit_v2_CORE','audit_v201_ANALYSIS','audit_v202_PDE','audit_v203_MART','audit_v204_ALG','audit_v205_TC','audit_v206_NI','audit_v207_OC','audit_v208_AN','audit_v209_CW','audit_v210_CT','audit_v211_CB','audit_v212_MU','audit_v213_SL','audit_v214_PT','audit_v215_TF','audit_v216_CO','audit_v217_AR','audit_v218_NS', 'audit_v219_NF','audit_v220_SA','audit_v221_MF','audit_v222_MI','audit_v223_BC','audit_v224_IC','audit_v225_FC','audit_v226_CM','audit_v227_OL','audit_v228_IM')
checkpoint_layers=('audit_v229_TM','audit_v2210_TG','audit_v2211_TO')
has_proof_scopes = any((n.get('proof_display') or {}).get('primary_scope') for n in d['nodes'])
registered_layers = {layer: entry['checkpoint_origin'] for layer, entry in d.items()
                     if layer.startswith('audit_') and isinstance(entry, dict) and 'checkpoint_origin' in entry}
checkpoint_layers += tuple(registered_layers)
historical_rows = {
    (eid, binding['digest']): history
    for layer in registered_layers
    for eid, history in d[layer].get('historical_proof_relations', {}).items()
    for binding in history['bindings']
}
seen_historical_rows = set()
current_relations = {edge['id']: edge for edge in d['relations']}
if any(layer in d for layer in checkpoint_layers):
    from checkpoint_routes import validate_checkpoint_routes
    evidence_paths.append('tools/checkpoint_routes.py')
for layer in legacy_layers+checkpoint_layers:
    if layer not in d:
        continue
    rel=layer+'/route_bindings.json'
    evidence_paths.append(rel)
    sidecar=json.loads((P/rel).read_bytes())
    if historical_rows:
        active = []
        for record in sidecar['records']:
            eid = record['relation_id']
            key = (eid, digest(record))
            history = historical_rows.get(key)
            if history is None:
                active.append(record)
                continue
            previous = history['previous']
            current = current_relations[eid]
            if (digest(previous) != history['previous_sha256'] or
                    digest(previous) != current['relation_revision']['prior_hash'] or
                    any(previous[k] != current[k] for k in ('id','source','target'))):
                raise ValueError(f'Invalid historical relation lineage: {eid}')
            historical_view = {**d, 'relations': [previous if e['id'] == eid else e for e in d['relations']]}
            old_location = {**sidecar, 'records': [record], 'legacy_proof_links': {}}
            errors = validate(historical_view, old_location)
            if errors:
                raise ValueError(f'Invalid historical proof binding in {layer}: {errors}')
            seen_historical_rows.add(key)
        sidecar = {**sidecar, 'records': active}
    if layer in checkpoint_layers:
        validate_checkpoint_routes(d,layer,sidecar)
    else:
        errors=validate(d,sidecar)
        if errors:
            raise ValueError(f'Stale or invalid bindings in {layer}: {errors}')
    for route_id, incoming in sidecar['routes'].items():
        current = routes['routes'].get(route_id)
        if current is None:
            routes['routes'][route_id] = incoming
            continue
        if {k:v for k,v in current.items() if k!='steps'} != {k:v for k,v in incoming.items() if k!='steps'}:
            raise ValueError(f'Conflicting route metadata for {route_id} in {layer}')
        for step_id, step in incoming['steps'].items():
            if step_id in current['steps'] and current['steps'][step_id] != step:
                raise ValueError(f'Conflicting step {step_id} in {layer}')
            current['steps'][step_id] = step
    superseded={x['id'] for x in d.get('audit_v2_CORE',{}).get('p0_decisions',[])
                if x['decision'] in {'bound','retype','demote'}}
    p0=d.get('audit_v210_CT',{}).get('p0_resolution',{})
    if p0.get('status')=='resolved_written_proof':
        superseded.add(p0['relation_id'])
    routes['records'].extend(r for r in sidecar['records']
        if not any(r['relation_id'] in d.get(layer,{}).get('historical_proof_relations',{}) for layer in ('audit_v215_TF','audit_v217_AR','audit_v220_SA','audit_v221_MF','audit_v222_MI','audit_v223_BC'))
        and not (r['relation_id'] in superseded and r.get('verification_level')=='pending_step_review'))
if seen_historical_rows != historical_rows.keys():
    raise ValueError('A declared retired binding was not found in the frozen route sources.')
shell+='<script id="p0-routes" type="application/json">'+payload(routes)+'</script>'
from make_ND import index as certificate_index
cert_dir = P / 'formal_certificates'
formal = certificate_index(cert_dir, d, P)
evidence_paths += ['tools/make_ND.py','tools/nd_certificate.py','tools/logic_lab.py']
evidence_paths += ['formal_certificates/' + f.name for f in sorted(cert_dir.glob('*.json'))]
shell += '<script id="formal-certificates" type="application/json">' + payload(formal) + '</script>'
nav_path = 'audit_v194_ATX/space_index.json'
nav = json.loads((P/nav_path).read_bytes())
assert nav['display_only'] and all(d['registry']['alias_bindings'][link['alias']] == link['id']
    for space in nav['spaces'] for link in space['links'])
shell += '<script id="atx-space-index" type="application/json">' + payload(nav) + '</script>'
evidence_paths.append(nav_path)
dashboard_path='audit_v2010_REGAUDIT/dashboard.json'
if (P/dashboard_path).is_file() and not a.data:
    dashboard=json.loads((P/dashboard_path).read_bytes())
    if dashboard['authority_sha256']==config['knowledge_sha256'] or d.get('audit_v210_CT',{}).get('baseline_sha256')==dashboard['authority_sha256']:
        shell+='<script id="reaudit-data" type="application/json">'+payload(dashboard)+'</script>'
        evidence_paths.append(dashboard_path)
html=shell+'\n<script id="view-config" type="application/json">'+payload(config)+'</script>\n'
files=['view_engine.js','container_layout.js','channel_router.js','render_policy.js','search.js','macro_layout.js','math_objects.js','representation_view.js','formal_certificates.js','atx_navigation.js','app.js','reaudit_dashboard.js']
for f in files:
    source=(P/'src'/f).read_text(encoding='utf8')
    if f=='view_engine.js':
        # The embedded engine and its exports follow the authority for this build.
        version=d['dataset_version']
        version_marker=r"""(?m)^(const VERSION=)(["'])([0-9A-Za-z.-]+)\2;$"""
        source,count=re.subn(
            version_marker,
            lambda m: m[0] if m[3]==version else m[1]+json.dumps(version,ensure_ascii=True)+';',
            source,
        )
        if count!=1:
            raise ValueError('Expected one VERSION declaration in src/view_engine.js')
    if f=='app.js' and 'audit_v2210_TG' in d:
        # Route the new proof origin through the existing level-aware caption.
        caption_origins="(['IM228','OL227','CM226'"
        if source.count(caption_origins)!=1:
            raise ValueError('Expected one proof-caption origin list in src/app.js')
        source=source.replace(caption_origins,"(['TG2210','IM228','OL227','CM226'")
    if f=='app.js' and 'audit_v2211_TO' in d:
        caption_origins="'IM228','OL227','CM226'"
        caption_prefix="p.route_id===mainRoute?'当前主证明 · ':'历史证明／纲要 · '"
        if source.count(caption_origins)!=1 or source.count(caption_prefix)!=1:
            raise ValueError('Expected one proof-caption origin list and prefix in src/app.js')
        source=source.replace(caption_origins,"'TO2211',"+caption_origins)
        source=source.replace(caption_prefix,"p.route_id===mainRoute?'当前主证明 · ':"
                              "p.route_id==='TO2211:VB-THOM-GENERAL'?'局部补证 · ':'历史证明／纲要 · '")
    if f=='app.js' and registered_layers:
        marker="(['"
        origin_list="(['IM228'" if 'audit_v2210_TG' not in d else "(['TG2210'"
        if source.count(origin_list)!=1:
            raise ValueError('Expected one list of level-aware proof origins')
        joined=", ".join(json.dumps(code, ensure_ascii=True) for code in registered_layers.values())
        source=source.replace(origin_list, "([" + joined + ", " + origin_list[len(marker)-1:], 1)
    if f=='app.js' and has_proof_scopes:
        marker = "if(n.hypotheses.length){el('h3','前提与范围');for(const h of n.hypotheses)el('p','• '+h)}"
        if source.count(marker) != 1:
            raise ValueError('Expected one hypotheses section in src/app.js')
        section = """const scope=n.proof_display?.primary_scope||[];
if(n.hypotheses.length||scope.length){
  el('h3','前提与范围');
  for(const h of n.hypotheses)el('p','• '+h);
  for(const note of scope)el('p','• '+note,info,'proof-scope');
}"""
        source = source.replace(marker, section, 1)
    html+='<script>\n'+esc(source)+'\n</script>\n'
html+='</body></html>\n';out=a.output or P/'math_graph_explorer.html';out.write_bytes(html.encode('utf8'))
assert json.loads(re.search(r'<script id="graph-data" type="application/json">(.*?)</script>',html,re.S).group(1))==d
assert json.loads(re.search(r'<script id="math-cases" type="application/json">(.*?)</script>',html,re.S).group(1))==cases
manifest=dict(view_version=d['dataset_version'],knowledge_sha256=hashlib.sha256(raw).hexdigest(),cases_sha256=hashlib.sha256(casepath.read_bytes()).hexdigest()if casepath.exists()else None,html_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),inputs={f:hashlib.sha256((P/f).read_bytes()).hexdigest()for f in ['build.py','src/template.html','src/performance_probe.js','src/offline-katex.html','layout_v151/macro_plans.json','view_fix_v1511/overview_plans.json']+evidence_paths+['src/'+f for f in files]})
if not a.output:(P/'build_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(dict(output=str(out),bytes=out.stat().st_size,knowledge_sha256=manifest['knowledge_sha256'],html_sha256=manifest['html_sha256'])))
