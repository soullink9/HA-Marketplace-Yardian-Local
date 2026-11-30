#!/usr/bin/env bash
# Publishes one release on GitHub with the gh tool, on a tag that came from Gitea's push mirror.
#   scripts/publish_github_release.sh <tag> <title> <notes file> <latest true|false> <file>...
# The tag was checked by release_notes.py in the step before. GH_TOKEN must be set. gh's telemetry is off
# through GH_TELEMETRY and DO_NOT_TRACK in the workflow's env.
set -euo pipefail

tag="$1" title="$2" notes="$3" latest="$4"
shift 4
# A draft on this tag is what GitHub leaves when a tag goes missing from Gitea for a while: replace it.
if [[ "$(gh release view "$tag" --json isDraft --jq .isDraft 2>/dev/null)" == "true" ]]; then
  gh release delete "$tag" --yes
fi
# --verify-tag: publish on the tag Gitea sent, and never create one. "Latest" only for the newest version, so
# publishing an older one later doesn't make it what .../releases/latest/download/ hands out.
gh release create "$tag" "$@" --verify-tag --title "$title" --notes-file "$notes" --latest="$latest"
