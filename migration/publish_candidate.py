"""Future approved transport only. Refuses execution without externally supplied gates.
No main/default-branch change; failed draft stays for controlled investigation.
"""
import argparse, json, os, re, subprocess, tempfile, shutil
from pathlib import Path
from restore_public import REPO,COMMIT,HEX,require,read_manifest,sha,parts_join,checked_download

def cmd(*args, capture=False):
 return subprocess.run(list(args),check=True,text=True,capture_output=capture,timeout=1800).stdout if capture else subprocess.run(list(args),check=True,timeout=1800)
def gh(*args,capture=False):return cmd('gh',*args,capture=capture)
def git(*args):return cmd('git',*args,capture=True).strip()
def tag_commit(tag):
 raw=git('ls-remote','--tags',f'https://github.com/{REPO}.git',f'refs/tags/{tag}',f'refs/tags/{tag}^{{}}'); rows={line.split('\t')[1]:line.split('\t')[0] for line in raw.splitlines()};return rows.get(f'refs/tags/{tag}^{{}}') or rows.get(f'refs/tags/{tag}')
def verify_parts(desc,folder):
 with tempfile.TemporaryDirectory() as td:parts_join(desc,folder,Path(td)/desc['filename'])
def gate(commit,manifest_sha,mode):
 require(COMMIT.fullmatch(commit) and HEX.fullmatch(manifest_sha),'bad commit/manifest SHA');require(os.environ.get('M1C_APPROVED_COMMIT')==commit and os.environ.get('M1C_APPROVED_MANIFEST_SHA')==manifest_sha,'external user approval mismatch');require(os.environ.get('M1C_ENABLE_'+mode.upper())=='true','protected gate not enabled');require(os.environ.get('M1C_ALLOW_ORIGINAL_PROVENANCE_IDS')=='true','explicit original provenance identifier consent missing');require(git('rev-parse','HEAD')==commit,'checkout commit mismatch');require(os.environ.get('GITHUB_REPOSITORY',REPO)==REPO,'wrong repository');require(not os.environ.get('GITHUB_SHA') or os.environ['GITHUB_SHA']==commit,'runner SHA mismatch')
def main():
 p=argparse.ArgumentParser();p.add_argument('mode',choices=['seed','release']);p.add_argument('--manifest-sha',required=True);p.add_argument('--commit',required=True);p.add_argument('--seed-dir',type=Path);p.add_argument('--execute',action='store_true');a=p.parse_args();require(a.execute,'dry guard: no transfer without explicit --execute');gate(a.commit,a.manifest_sha,a.mode);root=Path.cwd();d,rows,new=read_manifest(root/'migration/PUBLIC_MANIFEST.json',a.manifest_sha)
 # Verify all approved tracked source paths (including workflow/scripts); old Git history not uploaded as asset.
 from restore_public import verify_tree
 verify_tree(root,{**{p:r for p,r in rows.items() if r['classification']=='public-git'},**new});require(not git('status','--porcelain','--untracked-files=no'),'tracked tree dirty')
 with tempfile.TemporaryDirectory() as td:
  t=Path(td);folders={};receipt={'approved_commit':a.commit,'approved_manifest_sha256':a.manifest_sha,'mode':a.mode}
  if a.mode=='seed':
   require(a.seed_dir is not None,'explicit local seed parts required');folders['seed']=a.seed_dir.resolve();tag=d['seed_tag'];require(os.environ.get('M1C_APPROVED_SEED_TAG')==tag,'seed tag approval missing')
  else:
   # This job must be protected by user-configured required reviewers (environment m1c-release).
   run=os.environ.get('M1C_REVIEWED_RUN_ID','');review=os.environ.get('M1C_INDEPENDENT_REVIEW_SHA','');tag=os.environ.get('M1C_APPROVED_RELEASE_TAG','');require(re.fullmatch(r'[1-9][0-9]*',run) and HEX.fullmatch(review) and re.fullmatch(r'migration-v3\.0\.9-g04-rc[1-9][0-9]*',tag),'external review/run/tag gate missing');request=os.environ.get('M1C_APPROVED_REQUEST_TAG','');require(re.fullmatch(r'migration-v3\.0\.9-g04-release-request-[1-9][0-9]*',request) and os.environ.get('GITHUB_REF')=='refs/tags/'+request,'protected request ref missing');require(tag_commit(d['seed_tag'])==a.commit,'seed tag/commit mismatch');data=json.loads(gh('api',f'repos/{REPO}/actions/runs/{run}',capture=True));require(data['head_sha']==a.commit and data['event']=='push' and data['head_branch']=='migration/v3.0.9-g04-ci' and data['status']=='completed' and data['conclusion']=='success' and data['path'].split('@')[0]=='.github/workflows/m1c-ci.yml' and data['head_repository']['full_name']==REPO,'CI receipt not bound to approved commit/workflow');receipt.update(reviewed_run_id=run,independent_review_sha256=review)
   gp=t/'generated';gp.mkdir();gh('run','download',run,'--repo',REPO,'--name','m1c-generated-'+a.commit,'--dir',str(gp));folders['generated']=gp;sp=t/'seed';checked_download(d['assets']['seed'],d['seed_tag'],sp);folders['seed']=sp
  # All parts must match manifest BEFORE first draft/create/upload. Descriptor is generated from approved manifest.
  up=t/'upload';up.mkdir();assets=[]
  for kind,folder in folders.items():
   desc=d['assets'][kind];verify_parts(desc,folder)
   for r in desc['parts']:
    f=up/r['name'];shutil.copyfile(folder/r['name'],f);assets.append(f)
   f=up/f'{kind}-descriptor.json';f.write_text(json.dumps(desc,indent=2,ensure_ascii=False)+'\n');assets.append(f)
  f=up/'PUBLIC_MANIFEST.json';shutil.copyfile(root/'migration/PUBLIC_MANIFEST.json',f);assets.append(f);f=up/'TRANSPORT_RECEIPT.json';f.write_text(json.dumps(receipt,indent=2)+'\n');assets.append(f)
  require(not tag_commit(tag),'tag already exists; never replace');require(os.environ.get('GH_TOKEN') or a.mode=='seed','release runner token unavailable')
  gh('release','create',tag,'--repo',REPO,'--draft','--prerelease','--target',a.commit,'--title',tag,'--notes','Migration candidate only; not authoritative or final math release. Exact approved manifest and commit bound in assets.');gh('release','upload',tag,'--repo',REPO,*map(str,assets))
  back=t/'readback';back.mkdir();gh('release','download',tag,'--repo',REPO,'--dir',str(back));require(set(x.name for x in back.iterdir())==set(x.name for x in assets),'draft asset set mismatch');require(all(sha(back/x.name)==sha(x) for x in assets),'draft readback mismatch; do not publish');gh('release','edit',tag,'--repo',REPO,'--draft=false');require(tag_commit(tag)==a.commit,'published tag mismatch; stop and report');
  for kind in folders:checked_download(d['assets'][kind],tag,t/('anonymous-'+kind))
  print('Published approved migration prerelease only:',tag)
if __name__=='__main__':main()
