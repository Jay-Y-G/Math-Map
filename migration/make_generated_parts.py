"""Pack verified generated assets with deterministic ZIP metadata; fail if exact descriptor differs."""
import argparse,hashlib,json,stat,zipfile,tempfile
from pathlib import Path
from restore_public import read_manifest,verify_tree,require,sha
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--manifest-sha',required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();d,rows,new=read_manifest(a.root/'migration/PUBLIC_MANIFEST.json',a.manifest_sha);verify_tree(a.root,rows);verify_tree(a.root,new);desc=d['assets']['generated'];require(not a.out.exists(),'output exists');a.out.mkdir(parents=True)
with tempfile.TemporaryDirectory() as td:
 full=Path(td)/desc['filename']
 with zipfile.ZipFile(full,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for r in sorted(desc['members'],key=lambda r:r['path']):
   b=(a.root/r['path']).read_bytes();require(hashlib.sha256(b).hexdigest()==r['sha256'],'asset member changed');info=zipfile.ZipInfo(r['path'],date_time=(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=(stat.S_IFREG|0o644)<<16;z.writestr(info,b,compresslevel=6)
 require(full.stat().st_size==desc['bytes'] and sha(full)==desc['sha256'],'compression output differs; new asset descriptor + independent approval required')
 with full.open('rb') as f:
  for r in desc['parts']:
   b=f.read(r['bytes']);require(hashlib.sha256(b).hexdigest()==r['sha256'],'part digest mismatch');(a.out/r['name']).write_bytes(b)
  require(not f.read(1),'unexpected bytes')
(a.out/'generated-descriptor.json').write_text(json.dumps(desc,indent=2,ensure_ascii=False)+'\n');print('PASS exact generated bundle and parts')
