"""G04/M1c allowlisted restoration. No publish, no Drive; exact manifest anchor required."""
import argparse, hashlib, json, os, re, shutil, stat, subprocess, sys, tempfile, time, urllib.request, urllib.parse, zipfile
from pathlib import Path, PurePosixPath
P=Path('outputs/math_graph_project_v1_9_5_DG'); R=Path('research_v3')
REPO='Jay-Y-G/Math-Map'; AUTH='9d9ecd500d7d8bd163966db194e681c061a532355f2040ee2df554690256f936'
HEX=re.compile(r'[0-9a-f]{64}'); COMMIT=re.compile(r'[0-9a-f]{40}')
def require(ok,msg):
 if not ok: raise ValueError(msg)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def safe(p):
 if not isinstance(p,str) or not p or p.startswith('/') or '\\' in p or ':' in p or '\x00' in p:return False
 parts=p.split('/')
 return all(t not in ('','.','..') and not t.endswith((' ','.')) and t.split('.')[0].upper() not in {'CON','PRN','AUX','NUL',*(f'COM{i}' for i in range(1,10)),*(f'LPT{i}' for i in range(1,10))} and not any(ord(c)<32 for c in t) for t in parts)
def rows_by_path(rows):
 out={}
 for r in rows:
  p=r['path'];require(safe(p) and p not in out and HEX.fullmatch(r['sha256']) and type(r['bytes']) is int and r['bytes']>=0,'invalid path/row');out[p]=r
 require(len(out)==len({p.casefold() for p in out}),'case collision');return out
def authority_key():
 return (P/'data/math_knowledge_graph.json').as_posix()
def read_manifest(file,expected):
 require(HEX.fullmatch(expected) and sha(file)==expected,'manifest anchor mismatch');d=json.loads(file.read_text(encoding='utf-8')); require(d['approval_count']==0 and d['authority_sha256']==AUTH,'unexpected manifest/authority');rows=rows_by_path(d['original_members']);new=rows_by_path(d['new_files']);require(len(rows)==245 and not set(rows)&set(new),'wrong scope');require(all(r['classification'] in {'public-git','public-release','regenerate'} for r in rows.values()),'unresolved dependency');require(rows[authority_key()]['sha256']==AUTH,'authority hash mismatch')
 for kind,cls in [('seed','public-release'),('generated','regenerate')]:
  a=d['assets'][kind]; members=rows_by_path(a['members']);expected_rows={p:r for p,r in rows.items() if r['classification']==cls}; notices={p:({**rows,**new})[p] for p in d['notice_paths']};require(set(members)==set(expected_rows)|set(notices),'asset member scope mismatch');require(all(members[p]['sha256']==r['sha256'] and members[p]['bytes']==r['bytes'] for p,r in {**expected_rows,**notices}.items()),'asset member mismatch');require(HEX.fullmatch(a['sha256']) and a['kind']==kind and a['filename']==kind+'-bundle.zip','invalid asset descriptor');require(sum(r['bytes'] for r in a['parts'])==a['bytes'] and bool(a['parts']),'part length mismatch');require(all(r['name']==f'{kind}.part{i:04d}.bin' and HEX.fullmatch(r['sha256']) and type(r['bytes']) is int and 0<r['bytes']<=8*1024*1024 for i,r in enumerate(a['parts'],1)),'bad part descriptor')
 return d,rows,new
def verify_file(f,r):require(f.is_file() and not f.is_symlink() and f.stat().st_size==r['bytes'] and sha(f)==r['sha256'],'missing or byte mismatch: '+r['path'])
def verify_tree(root,rows):
 for p,r in rows.items():
  f=root/p;require(not any(t.is_symlink() for t in [f,*f.parents] if t!=root.parent),'symlink path: '+p);verify_file(f,r)
def copy_source(source,root,rows):
 verify_tree(source,rows)
 for p,r in rows.items():
  f=root/p;f.parent.mkdir(parents=True,exist_ok=True);require(not f.exists(),'unexpected destination collision');shutil.copyfile(source/p,f)
def parts_join(a,partdir,out):
 require(not out.exists(),'refuse overwrite'); tmp=out.with_suffix('.tmp');require(not tmp.exists(),'temporary collision');n=0;h=hashlib.sha256()
 try:
  with tmp.open('xb') as f:
   for r in a['parts']:
    p=partdir/r['name'];require(p.is_file() and not p.is_symlink() and p.stat().st_size==r['bytes'] and sha(p)==r['sha256'],'bad/missing part: '+r['name']); b=p.read_bytes();f.write(b);h.update(b);n+=len(b)
  require(n==a['bytes'] and h.hexdigest()==a['sha256'],'joined SHA mismatch');os.replace(tmp,out)
 except BaseException:tmp.unlink(missing_ok=True);raise
def checked_download(a,tag,partdir):
 require(re.fullmatch(r'migration-v3\.0\.9-g04-(?:seed[1-9][0-9]*|rc[1-9][0-9]*)',tag),'bad release tag'); partdir.mkdir(parents=True,exist_ok=True)
 for r in a['parts']:
  dest=partdir/r['name'];tmp=dest.with_suffix('.download');require(not dest.exists() and not tmp.exists(),'unexpected local part');url=f'https://github.com/{REPO}/releases/download/{tag}/{r["name"]}'
  for attempt in range(3):
   try:
    req=urllib.request.Request(url,headers={'User-Agent':'Math-Map-restore/1','Accept':'application/octet-stream','Accept-Encoding':'identity'});
    with urllib.request.urlopen(req,timeout=90) as resp:
     u=urllib.parse.urlsplit(resp.geturl());require(resp.status==200 and u.scheme=='https' and (u.hostname=='github.com' or u.hostname.endswith('.githubusercontent.com')),'unexpected download response');n=0;h=hashlib.sha256()
     with tmp.open('xb') as f:
      while b:=resp.read(1024*1024):
       n+=len(b);require(n<=r['bytes'],'oversize part');h.update(b);f.write(b)
     require(n==r['bytes'] and h.hexdigest()==r['sha256'],'download hash mismatch');os.replace(tmp,dest)
    break
   except Exception:
    tmp.unlink(missing_ok=True)
    if attempt==2:raise
    time.sleep(2**attempt)
def restore_asset(a,partdir,root):
 with tempfile.TemporaryDirectory() as td:
  full=Path(td)/a['filename'];parts_join(a,partdir,full);expected=rows_by_path(a['members'])
  with zipfile.ZipFile(full) as z:
   infos=z.infolist(); names=[i.filename for i in infos];require(len(names)==len(set(names))==len({p.casefold() for p in names}) and set(names)==set(expected),'unexpected ZIP member set');require(all(safe(i.filename) and not i.is_dir() and not stat.S_ISLNK(i.external_attr>>16) and i.file_size==expected[i.filename]['bytes'] for i in infos),'unsafe ZIP member');require(z.testzip() is None,'CRC failure')
   for i in infos:
    b=z.read(i);r=expected[i.filename];require(hashlib.sha256(b).hexdigest()==r['sha256'],'ZIP member hash mismatch')
    target=root/i.filename
    if r['notice_duplicate']:verify_file(target,r);continue
    require(not target.exists() and not target.is_symlink(),'asset overwrite refused');target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(b)
def build(root):
 env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',PYTHONHASHSEED='1234',PYTHONUTF8='1');env.pop('PYTHONPATH',None)
 def run(script,*args):subprocess.run([sys.executable,'-B','-X','utf8',str(root/script),*map(str,args)],cwd=root,env=env,check=True,timeout=1800)
 f=root/P/'audit_v275_SD/math_graph_latest.html';f.parent.mkdir(parents=True,exist_ok=True);run(P/'build.py','--output',f);other=root/P/'audit_v276_FC/math_graph_latest.html';other.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,other)
 for v,script in [(7,'measure.py'),(8,'field.py'),(9,'world.py')]:run(R/f'V3.0.{v}'/script,'--out',root/R/f'V3.0.{v}'/'data')
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--manifest-sha',required=True);p.add_argument('--root',type=Path,required=True);p.add_argument('--seed-dir',type=Path);p.add_argument('--seed-tag');p.add_argument('--generated-dir',type=Path);p.add_argument('--generated-tag');p.add_argument('--verify-only',action='store_true');a=p.parse_args();source=a.source.resolve();root=a.root.absolute();require(not a.root.is_symlink() and not root.exists() if not a.verify_only else root.is_dir() and not root.is_symlink(),'root must be clean or existing verify-only');d,rows,new=read_manifest(source/'migration/PUBLIC_MANIFEST.json',a.manifest_sha)
 if a.verify_only:verify_tree(root,rows);verify_tree(root,new);print('PASS verify-only',len(rows),len(new));return
 require(bool(a.seed_dir)^bool(a.seed_tag),'choose exactly one seed source');require(not(a.generated_dir and a.generated_tag),'choose one generated source');require(not a.seed_tag or a.seed_tag==d['seed_tag'],'unexpected seed tag');require(not a.generated_tag or re.fullmatch(r'migration-v3\.0\.9-g04-rc[1-9][0-9]*',a.generated_tag),'unexpected generated tag')
 root.mkdir(parents=True);git={p:r for p,r in rows.items() if r['classification']=='public-git'};copy_source(source,root,{**git,**new});shutil.copyfile(source/'migration/PUBLIC_MANIFEST.json',root/'migration/PUBLIC_MANIFEST.json')
 with tempfile.TemporaryDirectory() as td:
  sp=a.seed_dir
  if a.seed_tag:sp=Path(td)/'seed';checked_download(d['assets']['seed'],a.seed_tag,sp)
  restore_asset(d['assets']['seed'],sp,root)
  if a.generated_dir or a.generated_tag:
   gp=a.generated_dir
   if a.generated_tag:gp=Path(td)/'generated';checked_download(d['assets']['generated'],a.generated_tag,gp)
   restore_asset(d['assets']['generated'],gp,root)
  else:build(root)
 verify_tree(root,rows);verify_tree(root,new);print('PASS',len(rows),'original and',len(new),'new file hashes; no Drive access')
if __name__=='__main__':main()
