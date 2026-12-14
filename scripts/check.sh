#!/usr/bin/env bash
# Every check a change and a release must pass, the same on Gitea, on GitHub and on your own machine.
#   scripts/check.sh          lint, strict typing, the tests (with coverage), then build and check the release zip
#   scripts/check.sh lint     ruff only
#   scripts/check.sh typing   mypy only (strict; settings in pyproject.toml)
#   scripts/check.sh test     the tests, then build and check the release zip
set -euo pipefail
cd "$(dirname "$0")/.."

what="${1:-all}"
if [[ "$what" == "all" || "$what" == "lint" ]]; then
  ruff check
  ruff format --check
fi
if [[ "$what" == "all" || "$what" == "typing" ]]; then
  .venv-typing/bin/python -m mypy
fi
if [[ "$what" == "all" || "$what" == "test" ]]; then
  # The quality scale asks for more than 95% test coverage of the integration.
  python -m pytest --cov=custom_components.yardian_local --cov-report=term-missing --cov-fail-under=95
  python3 scripts/build_package.py
fi
