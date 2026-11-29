"""Checks against a running Pinot QuickStart cluster.

Set PINOT_BROKER_URL (for example http://127.0.0.1:8000) to run them; they are
skipped otherwise. The cluster must have loaded the batch QuickStart tables.
"""

import json
import os
import urllib.request

import pytest
import sqlglot

from corpus import CROSS, NATIVE, SEMANTICS

BROKER = os.environ.get("PINOT_BROKER_URL", "")

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(not BROKER, reason="PINOT_BROKER_URL is not set"),
]


def pinot_query(sql: str) -> dict:
    body = json.dumps(
        {"sql": sql, "queryOptions": "useMultistageEngine=true;timeoutMs=20000"}
    ).encode()
    request = urllib.request.Request(
        BROKER.rstrip("/") + "/query/sql", body, {"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def pinot_error(sql: str) -> str | None:
    body = json.dumps(
        {"sql": sql, "queryOptions": "useMultistageEngine=true;timeoutMs=20000"}
    ).encode()
    request = urllib.request.Request(
        BROKER.rstrip("/") + "/query/sql", body, {"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.load(response)
    if data.get("exceptions"):
        return data["exceptions"][0]["message"]
    return None


@pytest.mark.parametrize("sql", [sql for sql, _ in NATIVE], ids=[s[:60] for s, _ in NATIVE])
def test_round_tripped_pinot_sql_still_runs(sql):
    assert pinot_error(sql) is None, "the corpus query itself must run on Pinot"
    out = sqlglot.transpile(sql, read="pinot", write="pinot")[0]
    assert pinot_error(out) is None, out


@pytest.mark.parametrize("read,sql", CROSS, ids=[f"{r}: {s[:50]}" for r, s in CROSS])
def test_other_dialects_run_on_pinot(read, sql):
    out = sqlglot.transpile(sql, read=read, write="pinot")[0]
    assert pinot_error(out) is None, out


@pytest.mark.parametrize(
    "read,sql,expected", SEMANTICS, ids=[f"{r}: {s[:50]}" for r, s, _ in SEMANTICS]
)
def test_results_match_the_source_dialect(read, sql, expected):
    """Pinot must not only accept the SQL but compute what the source meant."""
    out = sqlglot.transpile(sql, read=read, write="pinot")[0]
    data = pinot_query(out)
    assert not data.get("exceptions"), (out, data.get("exceptions"))
    assert data["resultTable"]["rows"] == expected, out
