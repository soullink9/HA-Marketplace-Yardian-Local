#!/usr/bin/env bash
# Installs what the checks need, every package pinned: ruff by version and wheel hashes, the test suite by version.
#   scripts/install_checks.sh        ruff and the test suite
#   scripts/install_checks.sh lint   ruff only
set -euo pipefail
cd "$(dirname "$0")/.."

python -m pip install --no-cache-dir --require-hashes --only-binary=:all: -r requirements-ci.txt
if [[ "${1:-all}" != "lint" ]]; then
  python -m pip install --no-cache-dir -r requirements_test.txt
fi
