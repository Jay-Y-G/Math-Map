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
    row = dict(baseline=r.approved_baseline(), id=name, title="test", date_utc="2026-12-16", execution="PASSED",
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

    def test_missing_or_invalid_baseline(self):
        files = fixture()
        idx = r.parse(files[r.I])
        row = idx["records"][0]
        valid = row.pop("baseline")
        with self.assertRaisesRegex(ValueError, "baseline"):
            r.verify({**files, r.I:json.dumps(idx).encode()})
        for value in [None, [], {}, dict(valid, extra="x")]:
            row["baseline"] = value
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "baseline"):
                r.verify({**files, r.I:json.dumps(idx).encode()})
        for key, text in valid.items():
            for bad in [None, True, 123, [], {}, "", text[:-1] + "!", "a" * (len(text)-1)]:
                with self.subTest(key=key, bad=bad), self.assertRaisesRegex(ValueError, "baseline"):
                    r.validate_baseline(dict(valid, **{key: bad}))
            with self.assertRaisesRegex(ValueError, "baseline"):
                r.validate_baseline({k:v for k,v in valid.items() if k != key})

    def test_calendar(self):
        files = fixture()
        idx = r.parse(files[r.I])
        for stamp in [None, 20261216, "0000-01-01", "2026-02-29", "2026-04-31",
                      "2026-13-01", "20261216", "2026-1-01"]:
            idx["records"][0]["date_utc"] = stamp
            with self.subTest(stamp=stamp), self.assertRaises(ValueError):
                r.verify({**files, r.I:json.dumps(idx).encode()})
        idx["records"][0]["date_utc"] = "2024-02-29"
        r.verify({**files, r.I:json.dumps(idx).encode()})

    def test_current_pins_each_field(self):
        files = fixture()
        idx = r.parse(files[r.I])
        row = idx["records"][0]
        valid = row["baseline"]
        for key, text in valid.items():
            forged = {"version":"V3.0.8", "seed_tag":"migration-v3.0.9-g04-seed2"}.get(
                key, "a" * len(text))
            row["baseline"] = dict(valid, **{key:forged})
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "current baseline"):
                r.verify({**files, r.I:json.dumps(idx).encode()})

    def test_historical_baseline_is_structural(self):
        files = fixture()
        idx = r.parse(files[r.I])
        old = idx["records"][0]
        old["baseline"]["commit"] = "b" * 40
        previous = {**files, r.I:json.dumps(idx).encode()}
        path, evidence = "reports/history/B.md", "reports/evidence/B/test.json"
        files.update({path:b"ok", evidence:b"{}"})
        idx["records"].append(dict(old, id="B", baseline=r.approved_baseline(),
                                   report=descriptor(path, b"ok"),
                                   evidence=[descriptor(evidence, b"{}")]))
        idx["latest_id"] = "B"
        r.verify({**files, r.I:json.dumps(idx).encode()}, previous)
        old["baseline"]["tree"] = "bad"
        with self.assertRaisesRegex(ValueError, "baseline tree"):
            r.verify({**files, r.I:json.dumps(idx).encode()})
