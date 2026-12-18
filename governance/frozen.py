"""Private, fresh, fail-closed V309 candidate run. Never clean up failed evidence."""
import json, os, platform, runpy, shutil, subprocess, sys
from pathlib import Path
from importlib.metadata import version

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'migration'))
import restore_public as rp

ANCHOR = '9a8b929a9e79a0dd6d13f59b1992e22b1721650fea2dec400b58bbedbd756c03'
ENV = dict(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', PYTHONHASHSEED='1234', PYTHONUTF8='1')
V = Path('research_v3/V3.0.9')


PINS = dict(numpy='2.3.5', scipy='1.17.0', shapely='2.1.2', threadpoolctl='3.6.0')


def key(path):
    name = path.as_posix()
    rp.require(rp.safe(name), 'unsafe manifest key')
    return name


def check_versions(actual):
    rp.require(actual == PINS, 'dependency version drift')


def check_pools(pools):
    owners = set()
    for pool in pools:
        count = pool.get('num_threads')
        rp.require(type(count) is int and count == 1, 'pool thread count')
        if pool.get('internal_api') == 'openblas' and pool.get('user_api') == 'blas':
            from pathlib import PureWindowsPath
            owner = PureWindowsPath(pool.get('filepath', '')).parent.name.lower()
            owners.add(owner)
    rp.require({'numpy.libs', 'scipy.libs'} <= owners, 'missing NumPy or SciPy OpenBLAS pool')


def save(path, data):
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(data, indent=2), encoding='utf8')
    temp.replace(path)


def child(script, receipt, args):
    import threadpoolctl as tc
    rp.require(all(os.environ.get(k)==v for k,v in ENV.items()), 'environment')
    rp.require(tc.__version__ == PINS['threadpoolctl'], 'threadpoolctl drift')
    sys.path.insert(0, str(script.parent))
    sys.argv = [str(script), *args]
    try:
        runpy.run_path(str(script), run_name='__main__')
    finally:
        pools = tc.threadpool_info()
        save(receipt, dict(pools=pools, threadpoolctl=tc.__version__))
        check_pools(pools)


def run(source, dest):
    dest.mkdir(mode=0o700)
    root = dest/'work'
    report = dest/'receipt.json'
    state = dict(status='INCOMPLETE', steps=[], environment=ENV, cpu=platform.processor(),
                 machine=platform.machine(), cpu_count=os.cpu_count(), os=platform.platform(),
                 python=sys.version, manifest=ANCHOR)
    save(report,state)
    try:
        state['versions'] = {k:version(k) for k in ('numpy','scipy','shapely')}
        import threadpoolctl
        state['versions']['threadpoolctl'] = threadpoolctl.__version__
        check_versions(state['versions'])
        _, rows, new = rp.read_manifest(ROOT/'migration/PUBLIC_MANIFEST.json', ANCHOR)
        writer = key(V/'world.py')
        inputs = {}
        for k,row in {**rows,**new}.items():
            p = root/k
            rp.verify_file(source/k,row)
            p.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(ROOT/k if k==writer else source/k,p)
            inputs[k] = rp.sha(p)
            if k!=writer:
                rp.verify_file(p,row)
        state['writer_sha256'] = inputs[writer]
        data = V/'data'
        growth = {'balance_growth_state.json','natural_growth_state.json','expression_growth_state.json',
                  'growth_report.json','pressure_state.json'}
        world = {Path(k).name for k,r in rows.items() if Path(k).parent==data and r['classification']=='regenerate'}
        rp.require(len(world)==8, 'world scope')
        stages = [('world',world), ('growth',growth), ('test',{'verification.json'})]
        for _, names in stages:
            for name in names:
                (root/data/name).unlink()
        for stage,names in stages:
            step = dict(stage=stage, hashes={})
            state['steps'].append(step)
            save(report,state)
            cmd = [sys.executable,'-B',str(Path(__file__).resolve()),'child',str(root/V/(stage+'.py')),str(dest/(stage+'.json'))]
            if stage!='test':
                cmd += ['--out',str(root/data)]
            with (dest/(stage+'.log')).open('xb') as log:
                step['exit'] = subprocess.run(cmd,cwd=root,env={**os.environ,**ENV},stdout=log,
                                              stderr=subprocess.STDOUT,timeout=1800).returncode
            rp.require(step['exit']==0 and (dest/(stage+'.json')).is_file(), 'child failed')
            for name in sorted(names):
                k = key(data/name)
                step['hashes'][name] = rp.sha(root/k)
                rp.verify_file(root/k,rows[k])
        for k,digest in inputs.items():
            rp.require(not (root/k).is_symlink() and rp.sha(root/k)==digest, 'drift '+k)
        state['status']='PASS'
    except BaseException as error:
        state.update(status='FAIL', reason=str(error))
        raise
    finally:
        save(report,state)


if __name__=='__main__':
    if sys.argv[1]=='child':
        child(Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4:])
    else:
        run(*(Path(p).resolve() for p in sys.argv[1:]))
