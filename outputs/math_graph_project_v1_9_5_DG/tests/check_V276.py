"""Independent reaggregation and evidence lineage tests for the V276 closing layer."""
import argparse,json,sys
from collections import Counter,defaultdict
from itertools import combinations
from pathlib import Path
P=Path(__file__).resolve().parents[1];sys.path.insert(0,str(P/'tools'))
from world_v276 import build,read,digest,html_data,verifier,historical_dispatch,RELATION,BASE

def run(out):
    g=read(P/'data/math_knowledge_graph.json'); edges={r['id']:r for r in g['relations']};nodes={n['id']:n for n in g['nodes']}
    data=build(P,out); old=html_data(P/'audit_v275_SD/world_experiment.html','payload')
    assert set(data)-set(old)=={'closure276','evidence276'} and all(data[k]==v for k,v in old.items())
    assert digest(P/'data/math_knowledge_graph.json')==BASE
    assert (len(nodes),len(edges),sum(e['strict_eligible'] for e in edges.values()),len(g['catalog']['modules']))==(2584,6176,3391,281)
    # Recompute directly from authority and fixed hierarchy, not the new discrepancy generator.
    from region_metrics_v251 import RAW_TYPES
    layout=read(P/'audit_v272_ML/layout_candidates.json');h=layout['hierarchy']
    actual=read(out/'D1_DISCREPANCIES.json');expected={}
    for level in ('module','domain','continent'):
        all_pairs=defaultdict(list); measured=defaultdict(list)
        def owner(n):
            m=h['nodes'][n]['module'];d=h['modules'][m]['domain'];return {'module':m,'domain':d,'continent':h['domains'][d]['mainland']}[level]
        for e in edges.values():
            a,b=owner(e['source']),owner(e['target']);key='|'.join(sorted([a,b]));all_pairs[key].append(e['id'])
            if a!=b and e['type'] in RAW_TYPES:measured[key].append(e['id'])
        assert data['all_pairs'][level]=={k:sorted(v) for k,v in all_pairs.items()}
        for key,row in data['pairs'][level].items():assert set(row['links'])==set(measured[key])
        gaps={k:sorted(set(v)-set(measured[k])) for k,v in all_pairs.items() if k.split('|')[0]!=k.split('|')[1] and set(v)-set(measured[k])}
        zero={k:sorted(v) for k,v in all_pairs.items() if k.split('|')[0]!=k.split('|')[1] and not measured[k]}
        assert actual[level]['diff_ids_by_pair']==gaps and actual[level]['zero_measured_pairs']==zero
        expected[level]=sum(map(len,gaps.values()))
    assert expected=={'module':84,'domain':18,'continent':16}
    assert len(actual['module']['zero_measured_pairs'])==20 and sum(map(len,actual['module']['zero_measured_pairs'].values()))==40
    assert len(actual['module']['zero_measured_pairs']['AN:D|AN:S2'])==3
    ev=read(out/'evidence_index.json');index=ev['by_relation'];canonical_hash,evidence_check=verifier(P)
    strict={i for i,e in edges.items() if e['strict_eligible']};loc=set((P/'audit_v266_KI/located_ids.txt').read_text().splitlines())
    assert set(index)==loc and len(loc)==2216 and len(strict-loc)==1175 and RELATION not in index
    assert ev==data['evidence276']; assert ev['total_relations']==6176
    source_books={n:read(P/n) for n in ev['original_source_sha256']}
    sources={n:{canonical_hash(r):r for r in b['records']} for n,b in source_books.items()}
    for n,expected_hash in ev['original_source_sha256'].items():assert digest(P/n)==expected_hash
    occurrences=0
    for i,records in index.items():
        for v in records:
            r=v['record'];e=edges[i];assert r['relation_id']==i and r['strict_eligible'] and e['strict_eligible']
            assert (e['source'],e['target'],e['conditions'])==(r['source_id'],r['target_id'],r['conditions'])
            assert canonical_hash(v['step']['text'])==r['step_text_hash'];assert r['step_id'] and v['original_paths']
            for n in v['original_paths']:
                assert sources[n][canonical_hash(r)]==r
                route=source_books[n]['routes'][r['route_id']];assert route['target_id']==e['target'] and route['content_hash']==v['route_content_hash'] and route['steps'][r['step_id']]==v['step']
            occurrences+=1
    assert occurrences==2284
    pub=html_data(P/'audit_v275_SD/math_graph_latest.html','p0-routes');pub_ids={r['relation_id'] for r in pub['records'] if r.get('step_id') and r['relation_id'] in strict}
    assert len(pub_ids)==2173
    extra=set()
    for layer,n in [('audit_v264_FG',29),('audit_v265_WS',14)]:
        b=source_books[layer+'/route_bindings.json'];ids={r['relation_id'] for r in b['records']};assert len(ids)==n and not ids&pub_ids and not ids&extra;assert evidence_check(g,{layer:b},ids)==n;extra|=ids
    assert pub_ids|extra==loc
    cat=Counter(e['located'] for e in data['edges'].values());assert cat=={True:271,False:389,None:5516}
    q=read(out/'RISK_QUEUE.json');parent=read(P/'audit_v273_CG/V2_FINAL_QUEUE.json');groups=defaultdict(list)
    for row in q['rows']:groups[row['group']].append(row)
    for group,field in [('missing_step_strict','missing_step_strict'),('proof_queue','proof_queue'),('current_issues','current_issues'),('extension_gaps','extension_gaps'),('references','registered_unresolved_references')]:assert [r['original'] for r in groups[group]]==parent[field]
    assert {r['key'] for r in groups['missing_step_strict']}==strict-loc
    assert groups['dirichlet'][0]['original']==parent['dirichlet'] and groups['history'][0]['original']==parent['AR_MASCHKE']
    assert len({(r['group'],r['key']) for r in q['rows']})==len(q['rows']) and q['counts']==dict(Counter(r['group'] for r in q['rows']))
    assert q['priority_counts']==dict(Counter(r['priority'] for r in q['rows']))
    assert sum(r['priority']=='P0' for r in q['rows'])==2 and all(r['group']=='engineering' for r in q['rows'] if r['priority']=='P0')
    side=read(P/'audit_v217_AR/route_bindings.json');r,=[x for x in side['records'] if x['relation_id']==RELATION];assert historical_dispatch(P,g,r,side)==read(out/'historical_dispatch.json')
    for wrong in [{**r,'actual_use':r['actual_use']+'!'},next(x for x in side['records'] if x['relation_id']!=RELATION)]:
        try: historical_dispatch(P,g,wrong,side)
        except ValueError:pass
        else:raise AssertionError('historical dispatch accepted nonmatching evidence')
    assert not edges[RELATION]['strict_eligible'] and not next(x for x in g['relations'] if x['id']==RELATION)['strict_eligible']
    dec=read(out/'decision_data.json');assert dec==old['decision275'];counts={}
    for budget in (.06,.12,.24):
        vs=[v for m in dec['mappings'].values() for v in m['variants'] if v['budget']==budget]
        counts[str(budget)]=[len(vs),sum(not v['base']['overlaps'] and not v['base']['outside'] for v in vs),sum(not v['growth50']['overlaps'] and not v['growth50']['outside'] for v in vs)]
    assert counts=={'0.06':[18,18,18],'0.12':[18,18,6],'0.24':[18,0,0]}
    assert digest(P/'data/math_knowledge_graph.json')==BASE
    result=dict(status='pass',unchanged_parent_payload_keys=len(old),relations=len(edges),cross_scope_differences=expected,zero_measured_pairs=20,zero_measured_relations=40,located_strict=len(loc),unlocated_strict=len(strict-loc),binding_records=occurrences,original_binding_files=len(source_books),risk_group_counts=q['counts'],risk_priority_counts=q['priority_counts'],historical_negative_controls=2,budget_counts=counts,artifact_hashes={p.name:digest(p) for p in sorted(out.iterdir()) if p.is_file()})
    print(json.dumps(result,ensure_ascii=False));return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True,type=Path);run(p.parse_args().out)
