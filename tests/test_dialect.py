"""Unit tests for the Pinot dialect. They need no Pinot cluster."""

import pytest
import sqlglot

from corpus import CROSS, NATIVE
from sqlglot_pinot import Pinot

SQLGLOT_MAJOR = int(sqlglot.__version__.split(".")[0])


def pinot(sql: str, read: str = "pinot") -> str:
    return sqlglot.transpile(sql, read=read, write="pinot")[0]


def test_registered_as_a_plugin_dialect():
    """The entry point makes the dialect available by name."""
    assert sqlglot.Dialect.get_or_raise("pinot").__class__ is Pinot


@pytest.mark.parametrize("sql,expected", NATIVE, ids=[s[:60] for s, _ in NATIVE])
def test_pinot_sql_round_trips(sql, expected):
    assert pinot(sql) == (expected or sql)


@pytest.mark.parametrize(
    "read,sql,expected",
    [
        # Statistics
        (
            "postgres",
            "SELECT STDDEV(x), VARIANCE(x) FROM t",
            "SELECT STDDEV_SAMP(x), VAR_SAMP(x) FROM t",
        ),
        (
            "postgres",
            "SELECT STDDEV_POP(x), VAR_POP(x) FROM t",
            "SELECT STDDEV_POP(x), VAR_POP(x) FROM t",
        ),
        ("trino", "SELECT APPROX_DISTINCT(x) FROM t", "SELECT DISTINCTCOUNTHLL(x) FROM t"),
        ("bigquery", "SELECT APPROX_COUNT_DISTINCT(x) FROM t", "SELECT DISTINCTCOUNTHLL(x) FROM t"),
        (
            "trino",
            "SELECT APPROX_PERCENTILE(x, 0.9) FROM t",
            "SELECT PERCENTILETDIGEST(x, 90) FROM t",
        ),
        (
            "trino",
            "SELECT APPROX_PERCENTILE(x, 0.995) FROM t",
            "SELECT PERCENTILETDIGEST(x, 99.5) FROM t",
        ),
        # Dates
        ("postgres", "SELECT CURRENT_TIMESTAMP", "SELECT NOW()"),
        ("bigquery", "SELECT CURRENT_TIMESTAMP()", "SELECT NOW()"),
        ("trino", "SELECT DATE_DIFF('day', a, b)", "SELECT DATEDIFF('DAY', a, b)"),
        ("duckdb", "SELECT DATE_DIFF('hour', a, b)", "SELECT DATEDIFF('HOUR', a, b)"),
        ("bigquery", "SELECT DATE_DIFF(b, a, DAY)", "SELECT DATEDIFF('DAY', a, b)"),
        # Types: Pinot's names, without parameters or time zones
        ("postgres", "SELECT CAST(x AS VARCHAR(10))", "SELECT CAST(x AS STRING)"),
        ("postgres", "SELECT CAST(x AS BIGINT)", "SELECT CAST(x AS LONG)"),
        ("postgres", "SELECT CAST(x AS DECIMAL(10, 2))", "SELECT CAST(x AS BIG_DECIMAL)"),
        ("postgres", "SELECT CAST(x AS TIMESTAMPTZ)", "SELECT CAST(x AS TIMESTAMP)"),
        ("postgres", "SELECT CAST(x AS BYTEA)", "SELECT CAST(x AS BYTES)"),
        # Identifiers and strings
        ("mysql", "SELECT `a b` FROM t", 'SELECT "a b" FROM t'),
        ("postgres", "SELECT 'it''s'", "SELECT 'it''s'"),
        (
            "postgres",
            "SELECT x FROM t WHERE y ILIKE '%a%'",
            "SELECT x FROM t WHERE LOWER(y) LIKE LOWER('%a%')",
        ),
        ("postgres", "SELECT x FROM t LIMIT 3 OFFSET 2", "SELECT x FROM t LIMIT 3 OFFSET 2"),
        # JSON: Pinot needs a result type
        (
            "postgres",
            "SELECT j ->> 'a' FROM t",
            "SELECT JSON_EXTRACT_SCALAR(j, '$.a', 'STRING') FROM t",
        ),
    ],
)
def test_other_dialects_to_pinot(read, sql, expected):
    assert pinot(sql, read=read) == expected


@pytest.mark.parametrize(
    "write,expected",
    [
        (
            "trino",
            "SELECT DATE_DIFF('DAY', a, b), APPROX_DISTINCT(x), APPROX_PERCENTILE(x, 0.9), CURRENT_TIMESTAMP FROM t",
        ),
        (
            "bigquery",
            "SELECT DATE_DIFF(b, a, DAY), APPROX_COUNT_DISTINCT(x), APPROX_QUANTILES(x, 10)[9], CURRENT_TIMESTAMP() FROM t",
        ),
        (
            "snowflake",
            "SELECT DATEDIFF(DAY, a, b), APPROX_COUNT_DISTINCT(x), APPROX_PERCENTILE(x, 0.9), CURRENT_TIMESTAMP() FROM t",
        ),
    ],
)
def test_pinot_to_other_dialects(write, expected):
    if write == "bigquery" and SQLGLOT_MAJOR < 30:
        pytest.skip("sqlglot 29's BigQuery generator writes APPROX_QUANTILE")
    sql = (
        "SELECT DATEDIFF('DAY', a, b), DISTINCTCOUNTHLL(x), PERCENTILETDIGEST(x, 90), NOW() FROM t"
    )
    assert sqlglot.transpile(sql, read="pinot", write=write)[0] == expected


def test_function_names_keep_their_case():
    """Pinot documents camelCase names; they pass through as written."""
    assert pinot("SELECT ToDateTime(ts, 'yyyy-MM-dd'), ago('P1D')") == (
        "SELECT ToDateTime(ts, 'yyyy-MM-dd'), ago('P1D')"
    )


def test_cross_corpus_generates_without_errors():
    """Every cross-dialect corpus query at least generates Pinot SQL."""
    for read, sql in CROSS:
        assert pinot(sql, read=read)


@pytest.mark.parametrize(
    "read,sql,expected",
    [
        # Pinot's CONCAT treats a third argument as a separator.
        ("postgres", "SELECT CONCAT(a, '_', b)", "SELECT CONCAT(CONCAT(a, '_'), b)"),
        ("postgres", "SELECT CONCAT_WS('-', a, b, c)", "SELECT CONCAT(CONCAT(a, b, '-'), c, '-')"),
        ("pinot", "SELECT CONCAT(a, b, '-')", "SELECT CONCAT(a, b, '-')"),
        ("postgres", "SELECT a || '_' || b", "SELECT a || '_' || b"),
        # Standard SUBSTRING is 1-based; Pinot's SUBSTR is 0-based with an end.
        ("postgres", "SELECT SUBSTRING(s, 2, 3)", "SELECT SUBSTRING(s, 2, 3)"),
        ("pinot", "SELECT SUBSTR(s, 1, 4)", "SELECT SUBSTRING(s, 2, 3)"),
        ("pinot", "SELECT SUBSTR(s, 1, -1)", "SELECT SUBSTRING(s, 2)"),
        ("pinot", "SELECT SUBSTR(s, i, j)", "SELECT SUBSTR(s, i, j)"),
        # Pinot's STRPOS is 0-based; the standard position is 1-based.
        ("postgres", "SELECT STRPOS(s, 'a')", "SELECT STRPOS(s, 'a') + 1"),
        ("pinot", "SELECT STRPOS(s, 'a')", "SELECT STRPOS(s, 'a')"),
        # The translated position keeps its value inside other operators.
        ("postgres", "SELECT 2 * STRPOS(s, 'a')", "SELECT 2 * (STRPOS(s, 'a') + 1)"),
        ("postgres", "SELECT -STRPOS(s, 'a')", "SELECT -(STRPOS(s, 'a') + 1)"),
        ("postgres", "SELECT STRPOS(s, 'a') - 2", "SELECT (STRPOS(s, 'a') + 1) - 2"),
        ("postgres", "SELECT STRPOS(s, 'a') - 1", "SELECT STRPOS(s, 'a')"),
        ("pinot", "SELECT 2 * STRPOS(s, 'a')", "SELECT 2 * STRPOS(s, 'a')"),
        # Pinot's ROUND(x, n) rounds to a multiple of n; ROUND_DECIMAL is the
        # standard round.
        (
            "postgres",
            "SELECT ROUND(x, 2), ROUND(x)",
            "SELECT ROUND_DECIMAL(x, 2), ROUND_DECIMAL(x)",
        ),
        ("pinot", "SELECT ROUND(ts, 3600000)", "SELECT ROUND(ts, 3600000)"),
        ("pinot", "SELECT ROUND_DECIMAL(x, 2)", "SELECT ROUND_DECIMAL(x, 2)"),
    ],
)
def test_functions_pinot_reads_differently(read, sql, expected):
    assert pinot(sql, read=read) == expected


@pytest.mark.parametrize(
    "read,sql",
    [
        ("trino", "SELECT STRPOS(s, 'a', 2)"),
        ("postgres", "SELECT STRPOS(s, 'a', 2) - 1"),
    ],
)
def test_strpos_with_occurrence_is_refused(read, sql):
    # Pinot's STRPOS has no start position or occurrence; dropping it would
    # return the first match instead.
    expression = sqlglot.parse_one(sql, read=read)
    assert any(
        e.args.get("position") or e.args.get("occurrence")
        for e in expression.find_all(sqlglot.exp.StrPosition)
    )
    with pytest.raises(sqlglot.errors.UnsupportedError):
        expression.sql(dialect="pinot")


@pytest.mark.parametrize(
    "sql,write,expected",
    [
        ("SELECT CONCAT(a, b, '-')", "duckdb", "SELECT CONCAT_WS('-', a, b)"),
        ("SELECT SUBSTR(s, 1, 4)", "postgres", "SELECT SUBSTRING(s FROM 2 FOR 3)"),
        ("SELECT STRPOS(s, 'a')", "postgres", "SELECT POSITION('a' IN s) - 1"),
        ("SELECT ROUND_DECIMAL(x, 2)", "postgres", "SELECT ROUND(x, 2)"),
    ],
)
def test_pinot_semantics_carry_to_other_dialects(sql, write, expected):
    # Some targets wrap the call (sqlglot 30 adds a NULL guard to CONCAT_WS),
    # so the check is that the translated call is present.
    expected_call = expected.removeprefix("SELECT ")
    assert expected_call in sqlglot.transpile(sql, read="pinot", write=write)[0]
