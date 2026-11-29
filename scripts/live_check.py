"""Run the corpus through the dialect and against a live Pinot broker.

Usage: python scripts/live_check.py [--broker http://127.0.0.1:8000]
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from pathlib import Path

import sqlglot

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tests"))
from corpus import CROSS, NATIVE, SEMANTICS  # noqa: E402
from sqlglot_pinot import Pinot  # noqa: E402

MULTISTAGE = "true"


def pinot_error(broker: str, sql: str) -> str | None:
    options = f"useMultistageEngine={MULTISTAGE};timeoutMs=20000"
    body = json.dumps({"sql": sql, "queryOptions": options}).encode()
    req = urllib.request.Request(broker + "/query/sql", body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
    if data.get("exceptions"):
        return data["exceptions"][0]["message"].splitlines()[0][:140]
    return None


def pinot_rows(broker: str, sql: str) -> list:
    options = f"useMultistageEngine={MULTISTAGE};timeoutMs=20000"
    body = json.dumps({"sql": sql, "queryOptions": options}).encode()
    req = urllib.request.Request(broker + "/query/sql", body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)["resultTable"]["rows"]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--broker", default="http://127.0.0.1:8000")
    parser.add_argument(
        "--single-stage", action="store_true", help="use Pinot's single-stage engine"
    )
    args = parser.parse_args()
    global MULTISTAGE
    MULTISTAGE = "false" if args.single_stage else "true"
    failures = 0

    for sql, expected in NATIVE:
        before = pinot_error(args.broker, sql)
        if before:
            print(f"INPUT REJECTED  {sql}\n    !! {before}")
            failures += 1
            continue
        out = sqlglot.transpile(sql, read=Pinot, write=Pinot)[0]
        after = pinot_error(args.broker, out)
        changed = out != (expected or sql)
        if after or changed:
            failures += 1
            print(f"NATIVE {'BROKEN' if after else 'CHANGED'}  {sql}\n    -> {out}")
            if after:
                print(f"    !! {after}")

    for read, sql in CROSS:
        out = sqlglot.transpile(sql, read=read, write=Pinot)[0]
        err = pinot_error(args.broker, out)
        if err:
            failures += 1
            print(f"CROSS[{read}] FAIL  {sql}\n    -> {out}\n    !! {err}")

    for read, sql, expected in SEMANTICS:
        out = sqlglot.transpile(sql, read=read, write=Pinot)[0]
        err = pinot_error(args.broker, out)
        got = None if err else pinot_rows(args.broker, out)
        if err or got != expected:
            failures += 1
            print(f"SEMANTICS[{read}] FAIL  {sql}\n    -> {out}\n    !! {err or got}")

    total = len(NATIVE) + len(CROSS) + len(SEMANTICS)
    print(f"\n{total - failures}/{total} passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
