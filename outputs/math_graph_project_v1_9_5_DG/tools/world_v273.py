"""Assemble the read-only offline geography interface from three reproducible artifacts."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json

BASE = '9d9ecd500d7d8bd163966db194e681c061a532355f2040ee2df554690256f936'
COLS = {'lexical':'s_lexical', 'mixed':'s_governed', 'gated':'s_gated',
        'affinity':'affinity_balanced', 'relation':'affinity_relation',
        'strength':'r_strength', 'breadth':'r_breadth', 'common':'r_common',
        'concentration':'r_concentration', 'adjacency':'adjacency_demand', 'attachment':'interface_demand'}


def read(path):
    return json.loads(Path(path).read_bytes())


def stable(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',',':'), allow_nan=False)+'\n').encode()


def pair_key(a,b):
    return '|'.join(sorted([a,b]))


def average(nums):
    present=[x for x in nums if x is not None]
    return round(sum(present)/len(present),9) if present else None


def display_rows(measurement):
    by_level={}
    for kind,level in measurement['levels'].items():
        regions=level['regions']
        index={col:i for i,col in enumerate(level['columns'])}
        output={}
        for row in level['pairs']:
            i,j=row[:2]
            a,b=[regions[k]['id'] for k in (i,j)]
            by_code={col:row[index[name]] for col,name in COLS.items()}
            links=level['recorded_links'].get(f'{i},{j}',{})
            output[pair_key(a,b)]={**{k:by_code[k] for k in ('breadth','concentration','strength','common','adjacency','attachment')},
                'scores':{k:by_code[k] for k in ('lexical','mixed','gated','affinity','relation')},
                'links':links.get('ids',[])}
        by_level[kind]=output
    return by_level


def positions(layout):
    result={}
    for kind,model in layout['candidates'].items():
        land=model['mainlands']
        points={i:row['center'] for i,row in land.items()}
        scale={}
        for i,row in layout['hierarchy']['domains'].items():
            area=land[row['mainland']]
            scale[i]=area['radius']
            points[i]=[round(v+.58*scale[i]*dx,9) for v,dx in zip(area['center'],row['local'])]
        for i,row in layout['hierarchy']['modules'].items():
            domain=row['domain']
            points[i]=[round(v+.17*scale[domain]*dx,9) for v,dx in zip(points[domain],row['local'])]
        result[kind]={'mainlands':{i:{k:r[k] for k in ('color','center','radius')} for i,r in land.items()},
                      'points':points,'diagnostics':model['diagnostics']}
    return result


def build_payload(authority, measurement, layout, contours):
    if sha256(authority.read_bytes()).hexdigest()!=BASE:
        raise ValueError('The experiment only accepts the authorized mathematical authority.')
    graph=read(authority)
    assert all(d['authority_sha256']==BASE for d in (measurement,layout,contours))
    node_lookup={n['id']:n for n in graph['nodes']}
    edge_lookup={e['id']:e for e in graph['relations']}
    h=layout['hierarchy']
    land=layout['candidates']['fixed']['mainlands']
    regions={}
    levels={}
    for kind,rows in (('continent',land),('domain',h['domains']),('module',h['modules'])):
        levels[kind]=list(rows)
        for i,row in rows.items():
            if kind=='module':
                mids=[i]
            elif kind=='continent':
                mids=row['modules']
            else:
                mids=row['modules']
            regions[i]=dict(id=i,label=row['label'],kind=kind,modules=len(mids),
                population=sum(len(h['modules'][m]['node_ids']) for m in mids))
    p=display_rows(measurement)
    concepts=p['domain']
    p['continent']={}
    for row in layout['pair_inputs']:
        a,b=row['region_ids']
        pairs=[concepts[pair_key(i,j)] for i in land[a]['domains'] for j in land[b]['domains']
               if pair_key(i,j) in concepts]
        score={k:average([x['scores'][k] for x in pairs]) for k in ('lexical','mixed','gated','affinity','relation')}
        p['continent'][pair_key(a,b)]={'scores':score,'breadth':row.get('broad_score'),
            'concentration':average([x['concentration'] for x in pairs]),
            'strength':average([x['strength'] for x in pairs]),'common':average([x['common'] for x in pairs]),
            'adjacency':row.get('broad_score'),'attachment':row.get('port_score'),'links':row['relation_ids']}
    ids={key for by_pair in p.values() for pair in by_pair.values() for key in pair['links']}
    edges={i:dict(source=e['source'],target=e['target'],strict=e['strict_eligible'],type=e['type'],
                  directed=e.get('directed') is not False and e['type']!='equivalence',
                  reason=e.get('reason','')) for i,e in edge_lookup.items() if i in ids}
    assert len(edges)==len(ids)
    nodes=[dict(id=i,label=node_lookup[i]['name'],alias=node_lookup[i]['display_id'],module=row['module'])
           for i,row in h['nodes'].items()]
    worlds=contours['models']
    summary=dict(endToEnd=contours.get('growth_end_to_end'), holdout=measurement['holdout'],
                 queue_note='权威、公式批准状态和数学证明任务独立管理。')
    return dict(regions=regions, levels=levels, positions=positions(layout), worlds=worlds,
                pairs=p, edges=edges,nodes=nodes, summary=summary,
                stats=dict(continents=len(land),nodes=len(nodes),relations=len(graph['relations'])))


def build(authority, measurement, layout, contours, out):
    data=build_payload(authority,read(measurement),read(layout),read(contours))
    template=Path(__file__).with_suffix('.html.in').read_text(encoding='utf8')
    assert template.count('__PAYLOAD__')==1
    raw=stable(data).decode('utf8').rstrip().replace('</','<\\/')
    out.write_text(template.replace('__PAYLOAD__',raw),encoding='utf8',newline='\n')
    return sha256(out.read_bytes()).hexdigest()


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    for name in ('authority','measurement','layout','contours','out'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    print(build(args.authority,args.measurement,args.layout,args.contours,args.out))
