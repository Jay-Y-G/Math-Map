import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import delivery
import frozen
import official
import rehearse
from test_reports import fixture, descriptor
import reports as r


class Candidate(unittest.TestCase):
    def test_strict(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)/'file'
            row = descriptor('file',b'{}\n')
            for data in (b'{} ', b'{}\r\n', b'[]\n', b'{}', b'\xef\xbb\xbf{}\n'):
                p.write_bytes(data)
                with self.assertRaises(ValueError):
                    frozen.rp.verify_file(p,row)

    def test_fail_keeps_receipt(self):
        with tempfile.TemporaryDirectory() as td:
            dest = Path(td)/'run'
            with patch.object(frozen,'version',side_effect=frozen.PINS.__getitem__):
                with self.assertRaisesRegex(ValueError,'missing'):
                    frozen.run(Path(td), dest)
            self.assertEqual(json.loads((dest/'receipt.json').read_bytes())['status'],'FAIL')
            with self.assertRaises(FileExistsError):
                frozen.run(Path(td), dest)

    def test_invalid_commit(self):
        with self.assertRaises(ValueError):
            rehearse.restore(None,None,None,'HEAD','')

    def test_wrong_parent(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p/'CHECKPOINT_V275_MANIFEST.json').write_bytes(b'{}')
            with self.assertRaises(ValueError):
                official.delta(p)

    @patch.object(r,'PROTOCOL',r.digest(b'v1'))
    def test_append(self):
        old = fixture()
        for status in ['PASSED','PARTIAL','BLOCKED','FAILED','INTERRUPTED']:
            changes = delivery.prepare(old,'B','candidate',status,'NOT_READY',b'body',b'{}')
            self.assertEqual(len(changes),4)
            r.verify({**old,**changes},old)
        for name in ('A','../x'):
            with self.assertRaises(ValueError):
                delivery.prepare(old,name,'test','FAILED','NOT_READY',b'body',b'{}')

    def test_hash_failure_retains_original_and_stops(self):
        import hashlib
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src = base/'src'
            data = frozen.V/'data'
            rows = {}
            for name in ['balance_growth_state.json','natural_growth_state.json',
                         'expression_growth_state.json','pressure_state.json','growth_report.json',
                         'verification.json'] + [f'{n}.json' for n in range(8)]:
                k = frozen.key(data/name)
                file = src/k
                file.parent.mkdir(parents=True,exist_ok=True)
                file.write_bytes(b'good')
                rows[k] = dict(path=k,bytes=4,sha256=hashlib.sha256(b'good').hexdigest(),
                               classification='regenerate' if name[0].isdigit() else 'other')
            writer = frozen.key(frozen.V/"world.py")
            (src/writer).write_bytes(b"good")
            rows[writer] = dict(path=writer,bytes=4,sha256=hashlib.sha256(b"good").hexdigest(),classification="other")
            dest = base/'run'

            def fake(cmd,**kwargs):
                (dest/'world.json').write_bytes(b'{}')
                (dest/'work'/data/'0.json').write_bytes(b'bad!')
                return frozen.subprocess.CompletedProcess(cmd,0)

            with patch.object(frozen,'version',side_effect=frozen.PINS.__getitem__), \
                 patch.object(frozen.rp,'read_manifest',return_value=({},rows,{})), \
                 patch.object(frozen.subprocess,'run',side_effect=fake) as runner:
                with self.assertRaisesRegex(ValueError,'byte mismatch'):
                    frozen.run(src,dest)
                self.assertEqual(runner.call_count,1)
            self.assertEqual((dest/'work'/data/'0.json').read_bytes(),b'bad!')
            self.assertEqual(json.loads((dest/'receipt.json').read_bytes())['status'],'FAIL')

    def test_windows_manifest(self):
        from pathlib import PureWindowsPath as Win
        with patch.object(frozen.rp,'P',Win(frozen.rp.P)):
            _,rows,_ = frozen.rp.read_manifest(frozen.ROOT/'migration/PUBLIC_MANIFEST.json', frozen.ANCHOR)
            self.assertEqual(len(rows),245)
            self.assertEqual(rows[frozen.rp.authority_key()]['sha256'], frozen.rp.AUTH)
            for p in (Win(frozen.V)/'world.py',Win(frozen.V)/'data/verification.json'):
                self.assertIn(frozen.key(p),rows)
        for unsafe in ('a\\b','../data','C:/data','x/CON.txt','/root','a//b'):
            self.assertFalse(frozen.rp.safe(unsafe))
        with self.assertRaises(ValueError):
            frozen.key(Win('../data'))

    def test_pools(self):
        def pool(name):
            return dict(filepath='C:\\site-packages\\'+name+'.libs\\lib.dll',
                        num_threads=1,internal_api='openblas',user_api='blas')
        a,b = pool('numpy'),pool('scipy')
        frozen.check_pools([a,b])
        for pools in ([],[a],[a,a],[a,dict(b,num_threads=2)],[a,dict(b,internal_api='other')]):
            with self.assertRaises(ValueError):
                frozen.check_pools(pools)

    def test_drift(self):
        frozen.check_versions(frozen.PINS)
        for name in frozen.PINS:
            with self.assertRaises(ValueError):
                frozen.check_versions({**frozen.PINS,name:'0.0'})
