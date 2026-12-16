"""M4-A read-only checks. Never issues a release authorization."""
import argparse
import json
import re
import subprocess
import sys
from reports import ANCHOR, digest, git, parse, require

RECEIPT = "reports/evidence/M4-PREFLIGHT-02/preflight.json"
SHA = "074b8096f1d38297ee141aacc4029df4871c62badbba7b8e743006832b2407ac"
ENV = "environments/m1c-release"
REPO = "repos/Jay-Y-G/Math-Map/"


def receipt():
    data = git("show", ANCHOR + ":" + RECEIPT)
    require(digest(data) == SHA, "receipt mismatch")
    return parse(data)


def get(path):
    result = subprocess.run(["gh", "api", "--hostname", "github.com", "--method", "GET",
                             REPO + path], capture_output=True, timeout=30)
    require(result.returncode == 0, "GET unavailable")
    return parse(result.stdout)


def listing(path, key):
    response = get(path + "?per_page=100")
    items = response[key]
    require(len(items) == response["total_count"], "incomplete listing")
    return items


def variables(path):
    items = listing(path, "variables")
    values = {i["name"]: i["value"] for i in items}
    require(len(values) == len(items), "duplicate variable")
    return values


def live(writer):
    require(re.fullmatch("[A-Za-z0-9-]{1,39}", writer), "writer")
    env = get(ENV)
    policies = listing(ENV + "/deployment-branch-policies", "branch_policies")
    rules = [r for r in env["protection_rules"] if r["type"] == "required_reviewers"]
    reviewers = []
    for rule in rules:
        for entry in rule["reviewers"]:
            require(entry["type"] == "User", "individual reviewers only")
            user = entry["reviewer"]
            login = user["login"]
            require(re.fullmatch("[A-Za-z0-9-]{1,39}", login), "reviewer")
            access = get("collaborators/" + login + "/permission")
            require(access["user"]["id"] == user["id"] and
                    access["permission"] in {"read", "write", "admin", "maintain", "triage"},
                    "unconfirmed reviewer access")
            reviewers.append(user["id"])
    actor = get("collaborators/" + writer + "/permission")
    return dict(repo=variables("actions/variables"), env=variables(ENV + "/variables"),
                exists=env["name"] == "m1c-release",
                writer=actor["user"]["id"], write=actor["permission"] in {"admin","write","maintain"},
                reviewers=reviewers, self_block=len(rules)==1 and
                rules[0].get("prevent_self_review") is True,
                bypass_block=env.get("can_admins_bypass") is False,
                selected=env.get("deployment_branch_policy") ==
                {"protected_branches":False, "custom_branch_policies":True},
                policies=[(p["type"],p["name"]) for p in policies])


def evaluate(state, expected, mode):
    issues = []
    for key, target in expected.items():
        values = [state[layer][key] for layer in ("repo","env") if key in state[layer]]
        if not values:
            issues.append(key + ":missing")
        elif len(values) > 1:
            issues.append(key + (":duplicate" if values[0] == values[1] else ":conflict"))
        elif values[0] != target:
            issues.append(key + ":mismatch")
    for key in ("exists","write","selected","bypass_block"):
        if state.get(key) is not True:
            issues.append(key + ":absent_or_unverified")
    if state.get("policies") != [("tag",expected["M1C_APPROVED_REQUEST_TAG"])]:
        issues.append("exact_tag_only_required")
    reviewers = state.get("reviewers",[])
    if mode == "dual":
        if not state.get("self_block"):
            issues.append("self_review_not_blocked")
        if len(reviewers) != 1 or not state.get("writer") or state["writer"] in reviewers:
            issues.append("distinct_sole_reviewer_required")
    else:
        if len(reviewers) != 1 or reviewers != [state.get("writer")] or state.get("self_block"):
            issues.append("single_manual_gate_unconfirmed")
        issues.append("proposal_only:no_identity_isolation:user_and_core_decisions_required")
    return issues


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--mode", choices=["dual","single"], required=True)
    cli.add_argument("--live-writer", help="opt in to fresh GETs for this proposed GitHub login")
    args = cli.parse_args()
    data = receipt()
    rows = data["variables"]
    expected = {k:v["target"] for k,v in rows.items()}
    require(len(expected)==8 and expected["M1C_ENABLE_RELEASE"]=="false", "baseline")
    if args.live_writer is not None:
        state = live(args.live_writer)
        source = "live-GET"
    else:
        state = dict(exists=False, repo=data["gh_api"]["actions/variables"][1], env={})
        source = "M4-PREFLIGHT-02"
    issues = evaluate(state, expected, args.mode)
    print(json.dumps(dict(source=source, mode=args.mode, issues=issues,
                          release_authorized=False, scope="configuration subset only")))
    return 2 if issues else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, KeyError, TypeError, subprocess.SubprocessError):
        print('{"status":"UNKNOWN","release_authorized":false}', file=sys.stderr)
        sys.exit(3)
