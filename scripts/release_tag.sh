#!/usr/bin/env bash
# Works out which tag a Gitea release run is for, and writes "tag=" and "commit=" to the step's outputs.
#   scripts/release_tag.sh "$GITHUB_OUTPUT"
# A pushed tag is used as it is. From the Run workflow button, VERSION is the version typed in (a "v" typed by
# mistake is fine). release_notes.py then refuses anything that isn't a version tag.
set -euo pipefail

if [[ "$GITHUB_EVENT_NAME" == "push" ]]; then
  tag="$GITHUB_REF_NAME"
else
  tag="v${VERSION#[vV]}"
fi
{
  echo "tag=$tag"
  echo "commit=$(git rev-parse HEAD)"
} >> "$1"
