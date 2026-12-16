import json
import unittest
from unittest.mock import patch
import reports as r


def descriptor(path, data):
    return dict(path=path, bytes=len(data), sha256=r.digest(data))


def fixture(body=b"ok"):
    name = "A"
    path = "reports/history/A.md"
    evidence = "reports/evidence/A/test.json"
    row = dict(id=name, title="test", date_utc="2026-12-16", execution="PASSED",
               review="PENDING", report=descriptor(path, body),
               evidence=[descriptor(evidence, b"{}")])
    idx = dict(branch="engineering-reports", schema=1, protocol=descriptor(r.P, b"v1"),
               latest_id=name, records=[row])
    return {r.P:b"v1", r.I:json.dumps(idx).encode(), r.L:body, path:body, evidence:b"{}"}


@patch.object(r, "PROTOCOL", r.digest(b"v1"))
class Integrity(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(r.verify(fixture())["latest_id"], "A")

    def test_changes(self):
        for p in (r.P, r.L, "reports/evidence/A/test.json", "reports/history/A.md", "extra"):
            with self.subTest(p=p), self.assertRaises(ValueError):
                r.verify({**fixture(), p:b"xx"})

    def test_rehashed_history(self):
        with self.assertRaisesRegex(ValueError, "history"):
            r.verify(fixture(b"new"), fixture())

    def test_invalid_index(self):
        for key, val in (("id","../A"), ("review","APPROVED"), ("execution","OK")):
            files = fixture()
            idx = r.parse(files[r.I])
            idx["records"][0][key] = val
            files[r.I] = json.dumps(idx).encode()
            with self.subTest(key=key), self.assertRaises(ValueError):
                r.verify(files)

    def test_duplicate(self):
        files = fixture()
        idx = r.parse(files[r.I])
        idx["records"] *= 2
        files[r.I] = json.dumps(idx).encode()
        with self.assertRaises(ValueError):
            r.verify(files)

    def test_duplicate_json_key(self):
        with self.assertRaises(ValueError):
            r.parse(b'{"x":1,"x":2}')
