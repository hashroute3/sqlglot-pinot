"""Query corpus shared by the unit and live tests.

Every query here runs on the tables loaded by Pinot's batch QuickStart
(``baseballStats``, ``airlineStats``, ``githubEvents``, ``dimBaseballTeams``),
so the live tests can check that Pinot accepts each one.
"""

B = "baseballStats"
A = "airlineStats"
G = "githubEvents"
TS = "CAST('2014-01-01 00:00:00' AS TIMESTAMP)"
TS2 = "CAST('2014-01-05 00:00:00' AS TIMESTAMP)"

# Pinot SQL that must survive parsing and generating with the Pinot dialect.
# Each entry is (sql, expected output); an expected value of None means the
# output must equal the input.
NATIVE = [
    # Identifiers, literals, casts and Pinot's own type names
    (f'SELECT "teamID", "playerName" FROM {B} LIMIT 5', None),
    (f'SELECT CAST("homeRuns" AS LONG) FROM {B} LIMIT 1', None),
    (f'SELECT ROUND("homeRuns", 10) FROM {B} LIMIT 1', None),
    (f'SELECT ROUND_DECIMAL(CAST("homeRuns" AS DOUBLE) / 7, 2) FROM {B} LIMIT 1', None),
    (f'SELECT CAST("homeRuns" AS STRING) FROM {B} LIMIT 1', None),
    (f'SELECT CAST("homeRuns" AS BIG_DECIMAL) FROM {B} LIMIT 1', None),
    (f'SELECT CAST("homeRuns" AS DOUBLE) FROM {B} LIMIT 1', None),
    (f"SELECT {TS} FROM {B} LIMIT 1", None),
    # Aggregations, including Pinot-specific ones
    (f'SELECT COUNT(*), SUM("homeRuns"), AVG("homeRuns") FROM {B}', None),
    (f'SELECT DISTINCTCOUNT("teamID") FROM {B}', None),
    (f'SELECT DISTINCTCOUNTHLL("teamID") FROM {B}', None),
    (f'SELECT PERCENTILE("homeRuns", 90) FROM {B}', None),
    (f'SELECT PERCENTILETDIGEST("homeRuns", 90) FROM {B}', None),
    (f'SELECT STDDEV_SAMP("homeRuns"), STDDEV_POP("homeRuns") FROM {B}', None),
    (f'SELECT VAR_SAMP("homeRuns"), VAR_POP("homeRuns") FROM {B}', None),
    (f'SELECT MODE("homeRuns") FROM {B}', None),
    (f'SELECT MINMAXRANGE("homeRuns") FROM {B}', None),
    (f'SELECT COUNT(*) FILTER(WHERE "homeRuns" > 10) FROM {B}', None),
    # Dates and times
    (f"SELECT NOW() FROM {B} LIMIT 1", None),
    (f"SELECT ago('P1D') FROM {B} LIMIT 1", None),
    (f"SELECT DATETRUNC('DAY', \"ts\") FROM {A} LIMIT 1", None),
    (f"SELECT DATE_TRUNC('DAY', \"ts\") FROM {A} LIMIT 1", None),
    (f"SELECT DATEDIFF('DAY', {TS}, {TS2}) FROM {B} LIMIT 1", None),
    (f"SELECT DATEDIFF('HOUR', {TS}, {TS2}) FROM {B} LIMIT 1", None),
    (f"SELECT TIMESTAMPDIFF(DAY, {TS}, {TS2}) FROM {B} LIMIT 1", None),
    (f"SELECT TIMESTAMPADD(DAY, 1, {TS}) FROM {B} LIMIT 1", None),
    (f"SELECT ToDateTime(1388534400000, 'yyyy-MM-dd') FROM {B} LIMIT 1", None),
    (f"SELECT FromDateTime('2014-01-01', 'yyyy-MM-dd') FROM {B} LIMIT 1", None),
    (f"SELECT ToEpochSeconds(1388534400000) FROM {B} LIMIT 1", None),
    (f'SELECT YEAR("ts"), MONTH("ts"), HOUR("ts") FROM {A} LIMIT 1', None),
    (f'SELECT EXTRACT(YEAR FROM "ts") FROM {A} LIMIT 1', None),
    (f"SELECT {TS} + INTERVAL '1' DAY FROM {B} LIMIT 1", None),
    # Strings, regular expressions and JSON
    (f'SELECT UPPER("teamID"), LOWER("teamID"), LENGTH("playerName") FROM {B} LIMIT 1', None),
    # Pinot's 0-based SUBSTR(s, start, end) comes back as the standard
    # 1-based SUBSTRING(s, start, length), which Pinot also accepts.
    (
        f'SELECT SUBSTR("playerName", 1, 3) FROM {B} LIMIT 1',
        f'SELECT SUBSTRING("playerName", 2, 2) FROM {B} LIMIT 1',
    ),
    (f"SELECT STRPOS(\"playerName\", 'a') FROM {B} LIMIT 1", None),
    (f'SELECT CONCAT("teamID", "playerName", \'-\') FROM {B} LIMIT 1', None),
    (f'SELECT CONCAT("teamID", \'-\', "playerName") FROM {B} LIMIT 1', None),
    (f'SELECT "teamID" || \'-\' || "playerName" FROM {B} LIMIT 1', None),
    (f"SELECT STRPOS(\"playerName\", 'a') FROM {B} LIMIT 1", None),
    (f"SELECT STARTSWITH(\"playerName\", 'A') FROM {B} LIMIT 1", None),
    (f"SELECT COUNT(*) FROM {B} WHERE REGEXP_LIKE(\"playerName\", '^A')", None),
    (f"SELECT REGEXP_EXTRACT(\"playerName\", '^(\\w+)') FROM {B} LIMIT 1", None),
    (f"SELECT JSON_EXTRACT_SCALAR(\"repo\", '$.name', 'STRING', 'none') FROM {G} LIMIT 1", None),
    (f'SELECT COUNT(*) FROM {G} WHERE JSON_MATCH("repo", \'"$.name" IS NOT NULL\')', None),
    # Multi-value columns
    (f'SELECT ARRAYLENGTH("DivAirports") FROM {A} LIMIT 1', None),
    (f'SELECT COUNTMV("DivAirports") FROM {A}', None),
    # Query structure
    (
        f'WITH t AS (SELECT "teamID", SUM("homeRuns") AS hr FROM {B} GROUP BY "teamID") SELECT * FROM t ORDER BY hr DESC LIMIT 3',
        None,
    ),
    (
        f'SELECT b."teamID", COUNT(*) FROM {B} AS b LEFT JOIN dimBaseballTeams AS d ON b."teamID" = d."teamID" GROUP BY b."teamID" LIMIT 3',
        None,
    ),
    (
        f'SELECT "teamID", ROW_NUMBER() OVER (PARTITION BY "teamID" ORDER BY "homeRuns" DESC) FROM {B} LIMIT 3',
        None,
    ),
    (f'SELECT "teamID" FROM {B} ORDER BY "teamID" LIMIT 3 OFFSET 2', None),
    (f'SELECT "teamID", COUNT(*) FROM {B} GROUP BY "teamID" HAVING COUNT(*) > 4000', None),
    (f"SELECT CASE WHEN \"homeRuns\" > 10 THEN 'hi' ELSE 'lo' END FROM {B} LIMIT 1", None),
    (
        f"SELECT COUNT(*) FROM {B} WHERE \"teamID\" IN ('CHN', 'PHI') AND NOT \"homeRuns\" BETWEEN 1 AND 5",
        None,
    ),
    (f"SELECT COUNT(*) FROM {B} WHERE \"playerName\" LIKE 'A%'", None),
]

# SQL written for other engines that, generated as Pinot SQL, must run on Pinot.
CROSS = [
    ("postgres", f'SELECT CAST("yearID" AS VARCHAR), CAST("homeRuns" AS BIGINT) FROM {B} LIMIT 1'),
    ("postgres", f"SELECT COUNT(*) FROM {B} WHERE \"playerName\" ILIKE '%john%'"),
    ("postgres", f"SELECT COUNT(*) FROM {B} WHERE \"playerName\" ~ '^A'"),
    (
        "postgres",
        f'SELECT LENGTH("playerName"), SUBSTRING("playerName", 1, 3), STRPOS("playerName", \'a\') FROM {B} LIMIT 1',
    ),
    ("postgres", f'SELECT STDDEV("homeRuns"), VARIANCE("homeRuns") FROM {B}'),
    ("postgres", f'SELECT STDDEV_POP("homeRuns"), VAR_POP("homeRuns") FROM {B}'),
    ("postgres", f"SELECT DATE_TRUNC('day', \"ts\"), COUNT(*) FROM {A} GROUP BY 1 LIMIT 2"),
    ("postgres", f'SELECT EXTRACT(YEAR FROM "ts") FROM {A} LIMIT 1'),
    ("postgres", f"SELECT COUNT(*) FROM {A} WHERE \"ts\" >= {TS} - INTERVAL '1 day'"),
    ("postgres", f"SELECT CURRENT_TIMESTAMP FROM {B} LIMIT 1"),
    ("postgres", f'SELECT CAST("ts" AS DATE) FROM {A} LIMIT 1'),
    (
        "postgres",
        f'SELECT "teamID", "homeRuns" FROM {B} ORDER BY "homeRuns" DESC NULLS LAST LIMIT 3',
    ),
    ("postgres", f'SELECT COUNT(DISTINCT "teamID") FROM {B}'),
    ("trino", f'SELECT APPROX_DISTINCT("teamID") FROM {B}'),
    ("trino", f'SELECT APPROX_PERCENTILE("homeRuns", 0.9) FROM {B}'),
    ("trino", f"SELECT DATE_DIFF('day', {TS}, {TS2}) FROM {B} LIMIT 1"),
    ("trino", f"SELECT DATE_ADD('day', 1, {TS}) FROM {B} LIMIT 1"),
    ("trino", f"SELECT DATE_TRUNC('month', \"ts\") FROM {A} LIMIT 1"),
    ("trino", f"SELECT REGEXP_LIKE(\"playerName\", '^A') FROM {B} LIMIT 1"),
    ("mysql", f"SELECT DATEDIFF({TS2}, {TS}) FROM {B} LIMIT 1"),
    ("mysql", f"SELECT NOW() FROM {B} LIMIT 1"),
    ("mysql", f"SELECT `teamID`, COUNT(*) FROM {B} GROUP BY `teamID` LIMIT 3"),
    ("bigquery", f"SELECT DATE_DIFF({TS2}, {TS}, DAY) FROM {B} LIMIT 1"),
    ("bigquery", f"SELECT APPROX_COUNT_DISTINCT(teamID) FROM {B}"),
    ("bigquery", f"SELECT CURRENT_TIMESTAMP() FROM {B} LIMIT 1"),
    ("duckdb", f"SELECT DATE_DIFF('day', {TS}, {TS2}) FROM {B} LIMIT 1"),
    ("duckdb", f'SELECT APPROX_COUNT_DISTINCT("teamID") FROM {B}'),
    ("snowflake", f"SELECT DATEDIFF(day, {TS}, {TS2}) FROM {B} LIMIT 1"),
    ("snowflake", f'SELECT APPROX_COUNT_DISTINCT("teamID") FROM {B}'),
]

# Queries whose results are checked, not just accepted: (read dialect, sql,
# expected rows). These catch SQL that Pinot runs but reads differently, such
# as its CONCAT, whose third argument is a separator.
SEMANTICS = [
    ("postgres", f"SELECT CONCAT('a', '_', 'b') FROM {B} LIMIT 1", [["a_b"]]),
    ("postgres", f"SELECT CONCAT('a', 'b', 'c', 'd') FROM {B} LIMIT 1", [["abcd"]]),
    ("postgres", f"SELECT CONCAT_WS('-', 'a', 'b', 'c') FROM {B} LIMIT 1", [["a-b-c"]]),
    ("pinot", f"SELECT CONCAT('a', 'b', '-') FROM {B} LIMIT 1", [["a-b"]]),
    ("postgres", f"SELECT 'a' || '_' || 'b' FROM {B} LIMIT 1", [["a_b"]]),
    ("postgres", f"SELECT SUBSTRING('abcdef', 2, 3) FROM {B} LIMIT 1", [["bcd"]]),
    ("postgres", f"SELECT STRPOS('abc', 'c') FROM {B} LIMIT 1", [[3]]),
    ("postgres", f"SELECT LENGTH('abcd') FROM {B} LIMIT 1", [[4]]),
    ("pinot", f"SELECT DATEDIFF('DAY', {TS}, {TS2}) FROM {B} LIMIT 1", [[4]]),
    ("trino", f"SELECT DATE_DIFF('day', {TS}, {TS2}) FROM {B} LIMIT 1", [[4]]),
    ("mysql", f"SELECT DATEDIFF({TS2}, {TS}) FROM {B} LIMIT 1", [[4]]),
    ("bigquery", f"SELECT DATE_DIFF({TS2}, {TS}, DAY) FROM {B} LIMIT 1", [[4]]),
    ("snowflake", f"SELECT DATEDIFF(day, {TS}, {TS2}) FROM {B} LIMIT 1", [[4]]),
    ("postgres", f'SELECT STDDEV("homeRuns") - STDDEV_SAMP("homeRuns") FROM {B}', [[0.0]]),
    ("postgres", f'SELECT VARIANCE("homeRuns") - VAR_SAMP("homeRuns") FROM {B}', [[0.0]]),
    (
        "trino",
        f'SELECT APPROX_PERCENTILE("homeRuns", 0.5) - PERCENTILETDIGEST("homeRuns", 50) FROM {B}',
        [[0.0]],
    ),
    ("trino", f'SELECT APPROX_DISTINCT("teamID") - DISTINCTCOUNTHLL("teamID") FROM {B}', [[0]]),
    ("postgres", f"SELECT SUBSTRING('abcdef', 3) FROM {B} LIMIT 1", [["cdef"]]),
    ("pinot", f"SELECT SUBSTR('abcdef', 1, 4) FROM {B} LIMIT 1", [["bcd"]]),
    ("pinot", f"SELECT SUBSTR('abcdef', 1, -1) FROM {B} LIMIT 1", [["bcdef"]]),
    ("pinot", f"SELECT STRPOS('abc', 'c') FROM {B} LIMIT 1", [[2]]),
    ("postgres", f"SELECT STRPOS('abc', 'z') FROM {B} LIMIT 1", [[0]]),
    ("postgres", f"SELECT 2 * STRPOS('abc', 'c') FROM {B} LIMIT 1", [[6]]),
    ("postgres", f"SELECT 10 - STRPOS('abc', 'c') FROM {B} LIMIT 1", [[7]]),
    ("trino", f"SELECT ROUND(2.567, 2) FROM {B} LIMIT 1", [[2.57]]),
    ("pinot", f"SELECT ROUND(17, 5) FROM {B} LIMIT 1", [[15]]),
    ("postgres", f"SELECT COUNT(*) FROM {B} WHERE \"playerName\" ILIKE 'joshua aaron'", [[15]]),
]
