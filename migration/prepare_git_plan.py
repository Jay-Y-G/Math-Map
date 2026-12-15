"""Read-only explicit path plan, not a Git operation. M2 must separately approve old-tree mapping."""
import argparse,json
from pathlib import Path
from restore_public import read_manifest,verify_tree
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--manifest-sha',required=True);a=p.parse_args();d,rows,new=read_manifest(a.source/'migration/PUBLIC_MANIFEST.json',a.manifest_sha);allow={**{p:r for p,r in rows.items() if r['classification']=='public-git'},**new};verify_tree(a.source,allow);print(json.dumps({'status':'not approved; read-only','expected_old_main':'f2e5e6b1d1f1d5577b448803ebd31705585a6db9','suggested_branch':'migration/v3.0.9-g04','paths':sorted([*allow,'migration/PUBLIC_MANIFEST.json']),'manifest_sha256':a.manifest_sha,'legacy_paths':'keep old history; resolve path collisions by explicit approved mapping'},ensure_ascii=False,indent=2))
