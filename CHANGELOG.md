# Changelog

## 0.1.4 (2026-12-15)

### Fixed

- `ROUND(x, n)` is now written as `ROUND_DECIMAL(x, n)`. Pinot's `ROUND(x, n)`
  rounds down to a multiple of `n`, so `ROUND(1.255, 2)` ran and returned 0.
  Pinot's own `ROUND` is kept as written when parsing Pinot SQL, and
  `ROUND_DECIMAL` becomes `ROUND` in other dialects.
- `STRPOS` with a start position or occurrence now raises `UnsupportedError`
  instead of logging a warning and dropping the argument, which returned the
  first match.

## 0.1.3 (2026-11-30)

### Fixed

- The translated `STRPOS(s, x) + 1` is now parenthesized inside other
  operators. `2 * POSITION('b' IN s)` was written as `2 * STRPOS(s, 'b') + 1`,
  which Pinot evaluates as `(2 * STRPOS(s, 'b')) + 1`; it is now
  `2 * (STRPOS(s, 'b') + 1)`.

## 0.1.2 (2026-11-29)

### Fixed

- `CONCAT`, `STRPOS` and `SUBSTR` are now translated with Pinot's meaning
  ([#1](https://github.com/hashroute3/sqlglot-pinot/issues/1)). Pinot accepts
  the standard spellings but reads them differently:
  - Pinot's `CONCAT` takes a separator as its third argument and at most three
    arguments, so `CONCAT(a, '_', b)` is written as `CONCAT(CONCAT(a, '_'), b)`.
    `CONCAT_WS` with more than two values becomes nested calls the same way.
  - Pinot's `STRPOS` counts from 0 and returns -1 when the string is absent, so
    the standard position is written as `STRPOS(s, x) + 1`.
  - Pinot's `SUBSTR(s, start, end)` is 0-based with an end index. Standard
    `SUBSTRING` is kept as `SUBSTRING`, which Pinot reads the standard way. Pinot
    `SUBSTR` with literal bounds is read as the equivalent `SUBSTRING`.
  - `a || b` is written back as `||` instead of a three-argument `CONCAT`.
- Reverted the 0.1.1 change that wrote `SUBSTRING` as `SUBSTR`; it changed the
  meaning of the call.

### Testing

- The corpus has 23 queries whose results are checked against a live Pinot,
  not just whether Pinot accepts them.

## 0.1.1 (2026-11-29)

- Support sqlglot 29 and later, previously 30 and later.
- CI tests the oldest supported sqlglot release line.

## 0.1.0 (2026-11-29)

- First release: an Apache Pinot dialect for sqlglot, registered as a dialect
  plugin under the name `pinot`.
