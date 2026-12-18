"""Offline release admission rehearsal. External commit and manifest pins required."""
import json
import re
import subprocess
import sys
from pathlib import Path
from frozen import rp, save


def restore(repo, parts, directory, commit, anchor):
    rp.require(re.fullmatch('[0-9a-f]{40}',commit), 'full commit required')
    directory.mkdir(mode=0o700)
    root = directory/'restored'
    receipt = directory/'r3.json'
    result = dict(commit=commit, manifest=anchor, status='INCOMPLETE')
    save(receipt,result)

    def read(path):
        return subprocess.check_output(['git','--no-replace-objects','-C',str(repo),'show',commit+':'+path])

    try:
        manifest = root/'migration/PUBLIC_MANIFEST.json'
        manifest.parent.mkdir(parents=True)
        manifest.write_bytes(read('migration/PUBLIC_MANIFEST.json'))
        d,rows,new = rp.read_manifest(manifest,anchor)
        for k,r in {**{p:v for p,v in rows.items() if v['classification']=='public-git'},**new}.items():
            p = root/k
            p.parent.mkdir(exist_ok=True,parents=True)
            with p.open('xb') as f:
                f.write(read(k))
            rp.verify_file(p,r)
        for kind in ('seed','generated'):
            desc = d['assets'][kind]
            rp.restore_asset(desc,parts,root)
            result[kind] = dict(sha256=desc['sha256'], parts=len(desc['parts']))
        rp.verify_tree(root,rows)
        rp.verify_tree(root,new)
        result.update(status='PASS',original=len(rows),additional=len(new))
    except BaseException as exc:
        result.update(status='FAIL',reason=str(exc))
        raise
    finally:
        save(receipt,result)


if __name__=='__main__':
    restore(*map(Path,sys.argv[1:4]),*sys.argv[4:])
