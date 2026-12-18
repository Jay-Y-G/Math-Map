"""Stage only pre-screened report inputs. No network, commits or credentials."""
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
import reports as r


def prepare(previous, task, title, execution, review, body, evidence):
    r.require(re.fullmatch('[A-Za-z0-9_-]+',task), 'invalid id')
    files = dict(previous)
    index = r.parse(files[r.I])
    record = dict(id=task,title=title,execution=execution,review=review,
                  date_utc=datetime.now(timezone.utc).date().isoformat(),baseline=r.approved_baseline())

    def add(path, data):
        r.require(path not in files, 'already recorded')
        files[path] = data
        return dict(path=path,bytes=len(data),sha256=r.digest(data))
    r.require(body.decode().strip() and isinstance(r.parse(evidence),dict), 'empty report or invalid evidence')
    record['report'] = add(f'reports/history/{task}.md',body)
    record['evidence'] = [add(f'reports/evidence/{task}/checks.json',evidence)]
    index['records'].append(record)
    index['latest_id'] = task
    files[r.L] = body
    files[r.I] = (json.dumps(index,indent=2,ensure_ascii=False)+'\n').encode()
    r.verify(files,previous)
    return {k:v for k,v in files.items() if previous.get(k)!=v}


if __name__=='__main__':
    parent,task,title,status,review,body,evidence,dest = sys.argv[1:]
    changes = prepare(r.snapshot(r.resolve(parent)),task,title,status,review,
                      Path(body).read_bytes(),Path(evidence).read_bytes())
    out = Path(dest)
    out.mkdir(mode=0o700)
    for name,data in changes.items():
        p = out/name
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(data)
