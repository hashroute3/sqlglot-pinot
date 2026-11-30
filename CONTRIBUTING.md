# Contributing

Bug reports, translation fixes and new translations are welcome.

## Reporting a problem

Open an [issue](https://github.com/hashroute3/sqlglot-pinot/issues) with:

- the SQL you transpiled, and the source and target dialects;
- the SQL sqlglot-pinot wrote, and what you expected;
- the Pinot version, if Pinot rejected the query or returned a wrong result.

Feature requests use the same issue tracker. Security problems go through
private reporting instead; see [SECURITY.md](SECURITY.md).

## Sending a change

Changes are made through pull requests to `main`, which is protected: every
pull request needs the CI checks (lint, unit tests and live tests on Pinot 1.4,
1.5 and 1.6) to pass before it is merged. Pull requests are squash-merged.

1. Fork the repository and create a branch from `main`.
2. Make the change, with tests (see below).
3. Run the checks locally:

   ```bash
   pip install -e ".[dev]"
   ruff check . && ruff format --check .
   pytest -m "not live"

   # Live tests against a real Pinot broker:
   docker run -p 8000:8000 -p 9000:9000 apachepinot/pinot:1.6.0 QuickStart -type batch
   PINOT_BROKER_URL=http://127.0.0.1:8000 pytest tests/test_live.py
   ```

4. Open a pull request that explains what changes in the generated SQL and why.
   Add a line to the unreleased section of [CHANGELOG.md](CHANGELOG.md) for
   anything a user would notice.

## Requirements for a change

- **Every change to the generated SQL needs a test.** Add the expected output to
  `tests/test_dialect.py`. Add the query to `tests/corpus.py` as well, so the
  live tests send it to Pinot. If Pinot could run the SQL but read it
  differently from the source dialect, add it to `SEMANTICS` with the result
  Pinot must return. That is the only kind of test that catches a translation
  that runs but computes the wrong thing.
- **A test should fail without the fix.** Check it before sending the change.
- **Style** is whatever `ruff check` and `ruff format` accept, with the settings
  in `pyproject.toml`. Code supports Python 3.10 and later, and sqlglot 29 and
  later.
- **Translations follow Pinot's documented behaviour**, checked on a live broker.
  Where Pinot differs from standard SQL, say so in a comment next to the code.

## Releases

The maintainer bumps the version in `pyproject.toml` and
`src/sqlglot_pinot/__init__.py`, dates the CHANGELOG entry, and pushes a `vX.Y.Z`
tag. The release workflow builds the package, publishes it to PyPI through
trusted publishing, and creates a GitHub release whose files are signed with
Sigstore.
