#!/usr/bin/env bash
# Installs what the checks need, every package pinned: ruff and mypy by version and wheel hashes, the test suite and
# Home Assistant by version.
#   scripts/install_checks.sh          ruff, the test suite and mypy
#   scripts/install_checks.sh lint     ruff only
#   scripts/install_checks.sh test     the test suite only
#   scripts/install_checks.sh typing   mypy only
# mypy goes into its own environment, .venv-typing/: it checks against the newest Home Assistant, while the test
# suite's package pins an older one.
set -euo pipefail
cd "$(dirname "$0")/.."

what="${1:-all}"
if [[ "$what" == "all" || "$what" == "lint" ]]; then
  python -m pip install --no-cache-dir --require-hashes --only-binary=:all: -r requirements-ci.txt
fi
if [[ "$what" == "all" || "$what" == "test" ]]; then
  python -m pip install --no-cache-dir -r requirements_test.txt
fi
if [[ "$what" == "all" || "$what" == "typing" ]]; then
  python -m venv .venv-typing
  .venv-typing/bin/python -m pip install --no-cache-dir --require-hashes --only-binary=:all: -r requirements-mypy.txt
  .venv-typing/bin/python -m pip install --no-cache-dir -r requirements_typing.txt
fi
