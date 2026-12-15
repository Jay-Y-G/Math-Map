"""G11 scoped regression; historical 14 replay, browser, full growth generation excluded."""
import argparse, json, os, subprocess, sys, time
from pathlib import Path
from restore_public import P,R,read_manifest,verify_tree,require
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--manifest-sha',required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();root=a.root.resolve();out=a.out.resolve();require(not out.exists(),'output directory must be new');out.mkdir(parents=True);d,rows,new=read_manifest(root/'migration/PUBLIC_MANIFEST.json',a.manifest_sha);verify_tree(root,rows);verify_tree(root,new)
env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',PYTHONHASHSEED='1234',PYTHONUTF8='1');env.pop('PYTHONPATH',None);commands=[('authority',P/'tools/knowledge_api.py',['validate'],P)]+[(f'V{v}',P/f'tests/check_V{v}.py',['--out',str(out/f'V{v}-scratch')]+(['--shapely'] if v==274 else []),P) for v in (274,275,276)]+[(f'V30{v}',R/f'V3.0.{v}'/'test.py',[],Path('.')) for v in range(1,10)]
results=[]
for name,s,args,cwd in commands:
 t=time.monotonic();cmd=[sys.executable,'-B','-X','utf8',str(root/s),*args];exitcode=-1
 with (out/f'{name}.log').open('wb') as f:
  try:exitcode=subprocess.run(cmd,cwd=root/cwd,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=1800).returncode
  except subprocess.TimeoutExpired:exitcode=124
 results.append({'label':name,'script':str(s),'exit':exitcode,'seconds':round(time.monotonic()-t,3)})
 (out/'results.json').write_text(json.dumps(results,indent=2)+'\n');require(exitcode==0,'scoped test failed: '+name)
verify_tree(root,rows);verify_tree(root,new);print('PASS',len(results),'checks; complete historical/browser/full growth replay not claimed')
