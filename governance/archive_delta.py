"""Compare complete V275/V276 ZIP members without extraction."""
import hashlib
import json
import sys
import zipfile
from pathlib import Path
from official import PARENT, CHILD, rp

PINS = ('4293095f95f88a4713692d3ccfb6c686287faa9c4516cd3d1755edc9e1e216d7',
        '17fb2c731d6b728fc7941763ddecde612a1a62b604e75276d61e35eb1fcd717a')


def scan(path, expected):
    rp.require(rp.sha(path)==expected,'archive digest')
    items = {}
    with zipfile.ZipFile(path) as z:
        for entry in z.infolist():
            name = entry.filename
            rp.require(name not in items,'duplicate path')
            with z.open(entry) as f:
                items[name] = dict(bytes=entry.file_size,sha256=hashlib.file_digest(f,'sha256').hexdigest())
    return items


def compare(parent, child):
    a,b = scan(parent,PINS[0]),scan(child,PINS[1])
    old,new = 'CHECKPOINT_V275_MANIFEST.json','CHECKPOINT_V276_MANIFEST.json'
    rp.require(a[old]['sha256']==PARENT and b[new]['sha256']==CHILD,'manifest')
    with zipfile.ZipFile(child) as z:
        d = json.loads(z.read(new))
    rp.require(d['parent_zip_sha256']==PINS[0] and d['parent_manifest_sha256']==PARENT,'chain')
    rp.require(not a.keys()-b.keys(),'deleted')
    added = {k:b[k] for k in b.keys()-a.keys()-{new}}
    changed = {k:dict(before=v,after=b[k]) for k,v in a.items() if b[k]!=v}
    rp.require(added==d['added_files'] and changed==d['changed_files'],'unexpected delta')
    graph = str(rp.P/'data/math_knowledge_graph.json')
    rp.require(a[graph]==b[graph] and b[graph]['sha256']==rp.AUTH,'authority')
    return dict(parent=len(a),child=len(b),added=len(added),changed=len(changed),removed=0,manifest=1)


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:]))))
