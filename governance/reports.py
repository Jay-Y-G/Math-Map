"""Verify an immutable engineering-reports Git snapshot without checking it out."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
ANCHOR = "55e3bef9e9d23693936514ca9596e3eebbc79a39"
PROTOCOL = "90fe210a7cb07c265cc5feab913c03e9913d44f9ff66519ac8039dca3cdbb1d0"
BASE = "6d6ddd7dda3eea33d4d8bc913fdd31342bd7423d"
P = "reports/REPORT_PROTOCOL.md"
I = "reports/index.json"
L = "reports/latest.md"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def git(*args):
    return subprocess.check_output(["git", "--no-replace-objects", *args], cwd=ROOT)


def resolve(ref):
    return git("rev-parse", "--verify", "--end-of-options", ref+"^{commit}").decode().strip()


def snapshot(sha):
    files = {}
    for row in git("ls-tree", "-rz", sha).split(b"\0"):
        if not row:
            continue
        meta, path = row.decode().split("\t", 1)
        mode, kind, oid = meta.split()
        require(mode == "100644" and kind == "blob" and path.startswith("reports/"), path)
        files[path] = git("cat-file", "blob", oid)
    return files


def unique(pairs):
    require(len(dict(pairs)) == len(pairs), "duplicate JSON key")
    return dict(pairs)


def parse(data):
    return json.loads(data.decode(), object_pairs_hook=unique,
                      parse_constant=lambda s: require(False, s))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify(files, previous=None):
    index = parse(files[I])
    require(index["branch"] == "engineering-reports" and index["schema"] == 1, "schema")
    require(digest(files[P]) == PROTOCOL and index["protocol"]["path"] == P, "protocol")
    seen = {I, L}
    ids = set()

    def check(item):
        path = item["path"]
        require(path not in seen and path in files, path)
        seen.add(path)
        data = files[path]
        require(type(item["bytes"]) is int and len(data) == item["bytes"]
                and digest(data) == item["sha256"], path)
        if path.endswith(".json"):
            parse(data)

    check(index["protocol"])
    records = index["records"]
    require(isinstance(records, list) and records, "records")
    for r in records:
        name = r["id"]
        require(re.fullmatch("[A-Za-z0-9_-]+", name) and name not in ids, "id")
        ids.add(name)
        require(r["title"].strip() and re.fullmatch(r"\d{4}-\d\d-\d\d", r["date_utc"]), name)
        require(r["execution"] in {"PASSED","PARTIAL","FAILED","INTERRUPTED","BLOCKED"}
                and r["review"] in {"PENDING","NOT_READY"}, "status")
        require(r["report"]["path"] == f"reports/history/{name}.md", name)
        check(r["report"])
        require(isinstance(r["evidence"], list) and r["evidence"], "evidence")
        for item in r["evidence"]:
            path = item["path"]
            require(re.fullmatch(f"reports/evidence/{name}/[A-Za-z0-9_.-]+[.](json|md)", path), path)
            check(item)
    require(index["latest_id"] == records[-1]["id"]
            and files[L] == files[records[-1]["report"]["path"]], "latest")
    require(seen == set(files), "unindexed files")
    if previous is not None:
        old = verify(previous)["records"]
        require(records[:len(old)] == old, "history rewritten")
    return index


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("ref")
    cli.add_argument("--previous", default=ANCHOR)
    cli.add_argument("--load", action="store_true")
    args = cli.parse_args()
    sha = resolve(args.ref)
    prev = resolve(args.previous)
    git("merge-base", "--is-ancestor", ANCHOR, prev)
    git("merge-base", "--is-ancestor", prev, sha)
    files = snapshot(sha)
    prior = snapshot(prev)
    if prev != ANCHOR:
        verify(prior, snapshot(ANCHOR))
    index = verify(files, prior)
    print(sha, len(files), "files", len(index["records"]), "records", index["latest_id"])
    if args.load:
        git("merge-base", "--is-ancestor", BASE, "HEAD")
        for path in ["migration/PUBLIC_MANIFEST.json",
                     "outputs/math_graph_project_v1_9_5_DG/data/math_knowledge_graph.json",
                     "migration/AGENTS_PUBLIC.md", "migration/RESTORE.md"]:
            data = (ROOT/path).read_bytes()
            require(data == git("show", BASE+":"+path), path)
            print(path, digest(data))
            if path.endswith(".md"):
                print(data.decode())
        for path in [P, I, L]:
            print(path, files[path].decode())


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
