#!/usr/bin/env bash
# Every check a change and a release must pass, the same on Gitea, on GitHub and on your own machine.
#   scripts/check.sh        lint, the tests, then build and check the release zip
#   scripts/check.sh lint   ruff only
#   scripts/check.sh test   the tests, then build and check the release zip
set -euo pipefail
cd "$(dirname "$0")/.."

what="${1:-all}"
if [[ "$what" == "all" || "$what" == "lint" ]]; then
  ruff check
  ruff format --check
fi
if [[ "$what" == "all" || "$what" == "test" ]]; then
  python -m pytest
  python3 scripts/build_package.py
fi
