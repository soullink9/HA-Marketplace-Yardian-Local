"""Checks a release tag against the integration's version, and writes the release's notes.

Used by both release workflows (.gitea/workflows/release.yml and .github/workflows/release.yml):
    python3 scripts/release_notes.py <tag> <owner/repo on GitHub> <notes file>
The notes always point at the public copy on GitHub, also in a release made on Gitea.

Versions are dates (CONTRIBUTING.md, Releasing): YYYY.M.D without leading zeros, plus a fourth number from 2 up for
a second release on the same day (2026.11.29, 2026.11.29.2). That is the format Home Assistant uses, it reads the
same under Python's version rules, and the Marketplace sorts it correctly. Tags are v<version> (or V<version>).

1. The tag must be a version tag, name the version in manifest.json (the only version in the project), and
   CHANGELOG.md must have a "## <version>" section for it. Anything else fails the release, so a zip is never
   published under the wrong version, and nothing odd from a tag name reaches a file name or an API.
2. The notes are short install steps (the Marketplace, or the zip by hand, with the zip's own download address),
   then that version's section of CHANGELOG.md. Links in the changelog are relative to the repository; they're
   made absolute (at the tag) so they work on the release page.

Prints "title=V<version>" for the workflow's outputs. Exits non-zero, with the reason, when the release must not go
ahead.
"""

import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
DOMAIN = "yardian_local"
NAME = "Yardian Local"  # the name the Marketplace lists it under
ZIP = f"{DOMAIN}.zip"  # the same name in every release, so .../releases/latest/download/<ZIP> always works
# A version tag, matched in full: year, month 1-12 and day 1-31 without leading zeros, then an optional same-day
# number from 2 up. Nothing else (no suffixes, no pre-releases).
VERSION_TAG = re.compile(r"[vV][0-9]{4}\.(1[0-2]|[1-9])\.(3[01]|[12][0-9]|[1-9])(\.([2-9]|[1-9][0-9]+))?")
# Files published next to the zip, as (file name, what it is for the install steps).
EXTRA_ASSETS = [
    (
        "yardian_lawn_schedule.yaml",
        "the watering blueprint. Import it under **Settings → Automations & scenes → Blueprints → Import "
        "blueprint**, or copy it into `/config/blueprints/automation/yardian/` and reload automations.",
    ),
]


def is_version_tag(tag):
    """True for v2026.11.29 or v2026.11.29.2; false for anything else, whatever it is."""
    return VERSION_TAG.fullmatch(tag) is not None


def version_key(tag_or_version):
    """Sort key: the version's numbers, compared as numbers (2026.11.29.10 comes after 2026.11.29.2)."""
    return tuple(int(part) for part in tag_or_version.lstrip("vV").split("."))


def manifest_version():
    """The integration's version, from manifest.json (the only place the project carries one)."""
    manifest = ROOT / "custom_components" / DOMAIN / "manifest.json"
    return json.loads(manifest.read_text())["version"]


def changelog_section(version):
    """CHANGELOG.md's section for `version` (the text under the heading "## <version>"), or None."""
    text = (ROOT / "CHANGELOG.md").read_text()
    heading = re.compile(rf"^## {re.escape(version)}[ \t]*$", re.M)
    start = heading.search(text)
    if not start:
        return None
    following = re.compile(r"^## ", re.M).search(text, start.end())
    end = following.start() if following else len(text)
    return text[start.end() : end].strip()


def absolute_links(text, repo, tag):
    """Relative links (README.md#install, docs/Installation.md...) as links to the repository at the tag."""

    def fix(match):
        target = match[2]
        if re.match(r"^[a-z]+:", target) or target.startswith("#"):
            return match[0]  # already absolute, or a link within the page
        path, _, anchor = target.partition("#")
        if path in ("", "README.md"):
            url = f"https://github.com/{repo}/tree/{tag}"
        else:
            url = f"https://github.com/{repo}/blob/{tag}/{path}"
        if anchor:
            url += "#" + anchor
        return f"[{match[1]}]({url})"

    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", fix, text)


def release_title(version):
    """The release's name on Gitea and GitHub: 2026.11.29 -> "V2026.11.29"."""
    return f"V{version}"


def install_steps(repo, tag):
    """How to install this release: the Marketplace first, the zip by hand as the alternative."""
    download = f"https://github.com/{repo}/releases/download/{tag}"
    steps = (
        "## Install\n\n"
        f"- **From the Marketplace** (Home Assistant 2026.11 and newer): **Settings → Marketplace**, search for "
        f"**{NAME}** and install it. If it's already installed, the Marketplace offers this release as an update.\n"
        f"- **By hand:** download **{ZIP}** below ({download}/{ZIP}), unzip it into `/config/custom_components/` "
        f"(you get `/config/custom_components/{DOMAIN}/`), and restart Home Assistant.\n"
    )
    for name, description in EXTRA_ASSETS:
        steps += f"- **{name}** ({download}/{name}): {description}\n"
    return steps + "\n[Installation](docs/Installation.md) has the details.\n\n"


def main():
    """Check the tag, write the notes file, and tell the workflow the release's title."""
    tag, repo, notes_file = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    if not is_version_tag(tag):
        sys.exit(f"{tag!r} isn't a version tag (v<YYYY.M.D>, or v<YYYY.M.D.N> for a later release the same day)")
    version = tag[1:]
    project = manifest_version()
    if version != project:
        sys.exit(
            f"{version} isn't the integration's version ({project}): release {project}, or change the version first"
        )
    section = changelog_section(project)
    if not section:
        sys.exit(f"CHANGELOG.md has no section for {project}: add one first")

    notes = install_steps(repo, tag) + "## What's in it\n\n" + section + "\n"
    notes_file.write_text(absolute_links(notes, repo, tag))
    print(f"title={release_title(project)}")


if __name__ == "__main__":
    main()
