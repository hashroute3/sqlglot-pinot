#!/usr/bin/env bash
# Run the live corpus against fresh Pinot QuickStart containers, one version at
# a time, on both query engines.
#
# Usage: scripts/check_versions.sh 1.6.0 1.5.1 1.4.0
set -u
cd "$(dirname "$0")/.."
PY=${PYTHON:-.venv/bin/python}
BROKER_PORT=18000

ready() {
  curl -sf -X POST "http://127.0.0.1:${BROKER_PORT}/query/sql" \
    -H 'Content-Type: application/json' \
    -d "{\"sql\":\"SELECT COUNT(*) FROM $1\"}" | grep -q '"rows":\[\[[1-9]'
}

for version in "$@"; do
  name="pinot-check-${version}"
  echo "=== Pinot ${version}"
  docker run -d --rm --name "$name" -p "127.0.0.1:${BROKER_PORT}:8000" \
    -e JAVA_OPTS="-Xms1G -Xmx2G" "apachepinot/pinot:${version}" QuickStart -type batch >/dev/null
  for _ in $(seq 1 120); do
    if ready baseballStats && ready airlineStats && ready githubEvents && ready dimBaseballTeams; then
      break
    fi
    sleep 5
  done
  echo "--- multi-stage"
  "$PY" scripts/live_check.py --broker "http://127.0.0.1:${BROKER_PORT}"
  echo "--- single-stage"
  "$PY" scripts/live_check.py --broker "http://127.0.0.1:${BROKER_PORT}" --single-stage | tail -1
  docker stop "$name" >/dev/null
done
