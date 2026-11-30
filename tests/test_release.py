"""The release scripts and the rules around them.

- scripts/release_notes.py: only date-version tags, matching manifest.json and a CHANGELOG.md section; the notes.
- scripts/build_package.py and check_package.py: a repeatable zip that installs as custom_components/yardian_local/.
- scripts/publish_gitea_release.py, against a fake Gitea server on this machine.
- scripts/plan_github_releases.py: which releases GitHub still needs, oldest first by number.
- No telemetry: every workflow turns it off.
These run in both release workflows, so a mistake here would stop or spoil a release.
"""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import threading
import zipfile

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_package  # noqa: E402  (scripts/ is put on the path just above)
import check_package  # noqa: E402
import plan_github_releases  # noqa: E402
import release_notes  # noqa: E402

DOMAIN = "yardian_local"
REPO = "soullink9/HA-Marketplace-Yardian-Local"
ZIP = f"{DOMAIN}.zip"
VERSION = release_notes.manifest_version()
WORKFLOWS = sorted([*ROOT.glob(".github/workflows/*.yml"), *ROOT.glob(".gitea/workflows/*.yml")])


def run_notes(tag: str, tmp_path: Path, root: Path = ROOT) -> tuple[int, str, str]:
    """Run release_notes.py (from `root`, a copy of the repository when a test changes files) for a tag."""
    result = subprocess.run(
        [sys.executable, str(root / "scripts" / "release_notes.py"), tag, REPO, str(tmp_path / "notes.md")],
        capture_output=True,
        text=True,
    )
    return result.returncode, result.stdout, result.stderr


def repository_copy(tmp_path: Path) -> Path:
    """The files release_notes.py reads, copied somewhere a test can change them."""
    copy = tmp_path / "copy"
    for path in ["scripts/release_notes.py", "CHANGELOG.md", f"custom_components/{DOMAIN}/manifest.json"]:
        (copy / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / path, copy / path)
    return copy


# --- versions --------------------------------------------------------------------------------------------------


def test_version_is_a_date() -> None:
    """manifest.json holds a date version, and CHANGELOG.md has its section."""
    assert release_notes.is_version_tag(f"v{VERSION}"), VERSION
    assert release_notes.changelog_section(VERSION)


@pytest.mark.parametrize("tag", ["v2026.11.29", "V2026.1.5", "v2026.12.31", "v2026.11.29.2", "v2026.11.29.10"])
def test_version_tags_accepted(tag: str) -> None:
    assert release_notes.is_version_tag(tag)


@pytest.mark.parametrize(
    "tag",
    [
        "v2026.01.05",  # leading zeros: Python's version rules would read it as 2026.1.5
        "v2026.11.29-R2",  # a suffix sorts as a pre-release, below 2026.11.29
        "v2026.11.29.1",  # the first release of a day has no fourth number
        "v2026.11.29.02",
        "v2026.13.1",
        "v2026.11.32",
        "v2026.11.0",
        "v1.3.2",
        "2026.11.29",
        "v2026.11.29\n",
        "v2026.11.29;rm -rf /",
        "latest",
    ],
)
def test_other_tags_refused(tag: str, tmp_path: Path) -> None:
    """Anything but a date version is refused before it reaches a file name or an API."""
    assert not release_notes.is_version_tag(tag)
    code, _, err = run_notes(tag, tmp_path)
    assert code != 0 and "isn't a version tag" in err


def test_version_order() -> None:
    """Versions sort by number, part by part."""
    tags = ["v2026.11.30", "v2026.11.29.10", "v2026.11.29", "v2026.11.29.2", "v2026.2.1"]
    assert sorted(tags, key=release_notes.version_key) == [
        "v2026.2.1",
        "v2026.11.29",
        "v2026.11.29.2",
        "v2026.11.29.10",
        "v2026.11.30",
    ]


# --- release_notes.py -------------------------------------------------------------------------------------------


def test_notes(tmp_path: Path) -> None:
    """The integration's own version: notes written, with install steps, the changelog and absolute links."""
    code, out, err = run_notes(f"v{VERSION}", tmp_path)
    assert code == 0, err
    assert out.strip() == f"title=V{VERSION}"
    notes = (tmp_path / "notes.md").read_text()
    assert f"https://github.com/{REPO}/releases/download/v{VERSION}/{ZIP}" in notes
    assert "Marketplace" in notes
    assert "## What's in it" in notes
    assert not re.search(r"\]\((?!https?:|#)", notes), "every link in the notes is absolute"
    assert run_notes(f"V{VERSION}", tmp_path)[0] == 0, "a capital V works too"


def test_notes_refuse_another_version(tmp_path: Path) -> None:
    code, _, err = run_notes("v2099.1.1", tmp_path)
    assert code != 0 and "isn't the integration's version" in err


def test_notes_need_a_changelog_section(tmp_path: Path) -> None:
    copy = repository_copy(tmp_path)
    manifest = copy / "custom_components" / DOMAIN / "manifest.json"
    manifest.write_text(json.dumps(json.loads(manifest.read_text()) | {"version": "2099.1.1"}))
    code, _, err = run_notes("v2099.1.1", tmp_path, copy)
    assert code != 0 and "no section for 2099.1.1" in err


def test_notes_take_only_the_exact_heading(tmp_path: Path) -> None:
    """2026.11.29 doesn't take the section of 2026.11.29.2."""
    copy = repository_copy(tmp_path)
    changelog = copy / "CHANGELOG.md"
    changelog.write_text(changelog.read_text().replace(f"## {VERSION}\n", f"## {VERSION}.2\n", 1))
    code, _, err = run_notes(f"v{VERSION}", tmp_path, copy)
    assert code != 0 and "no section" in err


# --- build_package.py and check_package.py -----------------------------------------------------------------------


def make_zip(path: Path, files: dict) -> Path:
    with zipfile.ZipFile(path, "w") as archive:
        for member, data in files.items():
            archive.writestr(member, data)
    return path


@pytest.fixture(scope="module")
def built() -> dict:
    """The real build's files, as {name: bytes}, after checking the build is repeatable."""
    first = build_package.build().read_bytes()
    assert build_package.build().read_bytes() == first, "building again gives the same zip, byte for byte"
    assert check_package.problems_in(ROOT / "dist" / ZIP) == []
    with zipfile.ZipFile(ROOT / "dist" / ZIP) as archive:
        return {name: archive.read(name) for name in archive.namelist()}


def test_package(built: dict) -> None:
    assert all(name.startswith(f"{DOMAIN}/") for name in built)
    assert not any("__pycache__" in name for name in built)
    assert f"{DOMAIN}/LICENSE" in built


def broken_zips(good: dict) -> dict:
    """Every kind of broken zip, by name."""
    manifest = json.loads(good[f"{DOMAIN}/manifest.json"])
    return {
        "flat": {name.split("/", 1)[1]: data for name, data in good.items()},
        "other version": good | {f"{DOMAIN}/manifest.json": json.dumps(manifest | {"version": "2000.1.1"})},
        "other domain": good | {f"{DOMAIN}/manifest.json": json.dumps(manifest | {"domain": "something_else"})},
        "pycache": good | {f"{DOMAIN}/__pycache__/const.cpython-314.pyc": b"\0"},
        "no icon": {name: data for name, data in good.items() if name != f"{DOMAIN}/brand/icon.png"},
        "no 2x icon": {name: data for name, data in good.items() if name != f"{DOMAIN}/brand/icon@2x.png"},
        "unsafe path": good | {f"{DOMAIN}/../evil.py": b""},
    }


@pytest.mark.parametrize(
    "kind", ["flat", "other version", "other domain", "pycache", "no icon", "no 2x icon", "unsafe path"]
)
def test_broken_zip_refused(built: dict, tmp_path: Path, kind: str) -> None:
    assert check_package.problems_in(make_zip(tmp_path / "broken.zip", broken_zips(built)[kind])) != []


def test_web_page_saved_as_zip_refused(tmp_path: Path) -> None:
    (tmp_path / "page.zip").write_text("<html>release page</html>")
    assert check_package.problems_in(tmp_path / "page.zip") != []


def test_icon_sizes(built: dict, tmp_path: Path) -> None:
    """The brand icons must be 256 and 512 pixels square."""
    swapped = built | {
        f"{DOMAIN}/brand/icon.png": built[f"{DOMAIN}/brand/icon@2x.png"],
        f"{DOMAIN}/brand/icon@2x.png": built[f"{DOMAIN}/brand/icon.png"],
    }
    problems = check_package.problems_in(make_zip(tmp_path / "sizes.zip", swapped))
    assert any("256" in problem for problem in problems)


# --- publish_gitea_release.py against a fake Gitea ----------------------------------------------------------------


class FakeGitea(BaseHTTPRequestHandler):
    """Just enough of Gitea's release API: releases by tag, create, edit, delete and upload attachments."""

    releases = {}
    calls = []
    uploads = {}  # asset id -> (bytes, sent as "attachment", content type)
    next_id = 1

    def log_message(self, *args):
        """Keep the test's output to its results."""

    def reply(self, code, body=None):
        """Send a JSON reply."""
        data = json.dumps(body).encode() if body is not None else b""
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def handle_any(self):
        """Every method: check the token, then act like Gitea's release endpoints."""
        base = "/api/v1/repos/owner/repo"
        path = self.path.split("?")[0]
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else b""
        FakeGitea.calls.append((self.command, self.path, self.headers.get("Authorization")))
        if self.headers.get("Authorization") != "token secret":
            return self.reply(401, {"message": "token is required"})
        if not path.startswith(base):
            return self.reply(404, {"message": "not found"})
        path = path[len(base) :]
        if self.command == "GET" and path.startswith("/releases/tags/"):
            tag = path.rsplit("/", 1)[1]
            found = [release for release in FakeGitea.releases.values() if release["tag_name"] == tag]
            if found:
                return self.reply(200, found[0])
            return self.reply(404, {"message": "release not found"})
        if self.command == "POST" and path == "/releases":
            release = {**json.loads(body), "id": FakeGitea.next_id, "assets": []}
            FakeGitea.releases[release["id"]] = release
            FakeGitea.next_id += 1
            return self.reply(201, release)
        match = re.fullmatch(r"/releases/(\d+)(/assets(?:/(\d+))?)?", path)
        if not match or int(match[1]) not in FakeGitea.releases:
            return self.reply(404, {"message": "not found"})
        release = FakeGitea.releases[int(match[1])]
        if self.command == "PATCH" and not match[2]:
            release.update(json.loads(body))
            return self.reply(200, release)
        if self.command == "DELETE" and match[3]:
            release["assets"] = [asset for asset in release["assets"] if asset["id"] != int(match[3])]
            return self.reply(204)
        if self.command == "POST" and match[2] and not match[3]:
            boundary = self.headers["Content-Type"].split("boundary=")[1].encode()
            part = body.split(b"--" + boundary)[1]
            head, content = part.split(b"\r\n\r\n", 1)
            name = self.path.split("name=")[1]
            asset = {"id": FakeGitea.next_id, "name": name}
            content_type = re.search(rb"Content-Type: ([^\r]+)", head)[1].decode()
            FakeGitea.uploads[asset["id"]] = (content[:-2], b'name="attachment"' in head, content_type)
            FakeGitea.next_id += 1
            release["assets"].append(asset)
            return self.reply(201, asset)
        return self.reply(405, {"message": "method not allowed"})

    do_GET = do_POST = do_PATCH = do_DELETE = handle_any


@pytest.fixture
def gitea(socket_enabled):
    """A fake Gitea on 127.0.0.1 (the only network a test uses), reset for each test."""
    FakeGitea.releases, FakeGitea.calls, FakeGitea.uploads, FakeGitea.next_id = {}, [], {}, 1
    server = ThreadingHTTPServer(("127.0.0.1", 0), FakeGitea)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


def test_publish(gitea: str, built: dict, tmp_path: Path) -> None:
    """Create, update, refuse: the Gitea side of a release."""
    files = [ROOT / "dist" / ZIP] + [ROOT / "dist" / name for _, name in build_package.EXTRA_COPIES]
    env = {**os.environ, "GITHUB_SERVER_URL": gitea, "GITHUB_REPOSITORY": "owner/repo", "RELEASE_TOKEN": "secret"}
    env.pop("GITEA_INTERNAL_URL", None)
    assert run_notes(f"v{VERSION}", tmp_path)[0] == 0
    notes = (tmp_path / "notes.md").read_text()

    def publish(title, extra_env=None, upload=files, tag="v2026.11.29"):
        command = [sys.executable, str(ROOT / "scripts" / "publish_gitea_release.py"), tag, "abc123", title]
        command += [str(tmp_path / "notes.md")] + [str(path) for path in upload]
        return subprocess.run(command, env={**env, **(extra_env or {})}, capture_output=True, text=True)

    result = publish("V2026.11.29")
    assert result.returncode == 0, result.stderr
    release = next(iter(FakeGitea.releases.values()))
    assert release["tag_name"] == "v2026.11.29"
    assert release["target_commitish"] == "abc123"
    assert release["name"] == "V2026.11.29"
    assert release["body"] == notes
    assert release["prerelease"] is False
    uploaded = {asset["name"]: FakeGitea.uploads[asset["id"]] for asset in release["assets"]}
    assert sorted(uploaded) == sorted(path.name for path in files)
    assert all(uploaded[path.name][:2] == (path.read_bytes(), True) for path in files)
    assert uploaded[ZIP][2] == "application/zip"
    assert all(auth == "token secret" for _, _, auth in FakeGitea.calls)

    result = publish("V2026.11.29 again")
    assert result.returncode == 0
    assert len(FakeGitea.releases) == 1
    assert release["name"] == "V2026.11.29 again"
    assert sorted(asset["name"] for asset in release["assets"]) == sorted(path.name for path in files)

    result = publish("V2026.11.29", {"RELEASE_TOKEN": "wrong"})
    assert result.returncode != 0 and "401" in result.stderr

    result = publish("inside", {"GITHUB_SERVER_URL": "https://gitea.example.invalid", "GITEA_INTERNAL_URL": gitea})
    assert result.returncode == 0 and release["name"] == "inside"

    result = publish("V2026.11.29", {"RELEASE_TOKEN": ""})
    assert result.returncode != 0 and "RELEASE_TOKEN" in result.stderr

    calls = len(FakeGitea.calls)
    result = publish("V2026.11.29", upload=[])
    assert result.returncode != 0 and "Nothing to upload" in result.stderr
    result = publish("bad", tag="v1.3.2")
    assert result.returncode != 0 and "isn't a version tag" in result.stderr
    assert len(FakeGitea.calls) == calls, "nothing reaches Gitea for a refused run"


# --- plan_github_releases.py ----------------------------------------------------------------------------------------


def test_plan() -> None:
    """Missing and draft releases are planned oldest first by number; "Latest" only for the newest."""
    plan = plan_github_releases.plan
    tags = ["v1.3.2", "v2026.11.29", "v2026.11.29.10", "v2026.11.29.2", "v2026.11.30", "latest", "v2026.01.05"]
    releases = [{"tagName": "v2026.11.29", "isDraft": False}, {"tagName": "v2026.11.29.2", "isDraft": True}]
    planned, skipped = plan(tags, releases)
    assert [entry["tag"] for entry in planned] == ["v2026.11.29.2", "v2026.11.29.10", "v2026.11.30"]
    assert not skipped
    assert [entry["tag"] for entry in planned if entry["latest"]] == ["v2026.11.30"]
    assert plan(["v2026.11.29"], [{"tagName": "v2026.11.29", "isDraft": False}]) == ([], [])
    planned, _ = plan(["v2026.11.28", "v2026.11.29"], [{"tagName": "v2026.11.29", "isDraft": False}])
    assert planned == [{"tag": "v2026.11.28", "latest": False}], "an older version published late isn't Latest"
    planned, skipped = plan(["v2026.11.1", "v2026.11.2"], [], buildable=lambda tag: tag != "v2026.11.1")
    assert skipped == ["v2026.11.1"] and [entry["tag"] for entry in planned] == ["v2026.11.2"]


def test_plan_script(tmp_path: Path) -> None:
    """The script itself, in a real repository: an old tag from before scripts/, then two releases, one published."""
    repo = tmp_path / "repo"
    repo.mkdir()
    git = ["git", "-C", str(repo), "-c", "user.name=Test", "-c", "user.email=test@example.invalid"]
    git += ["-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false"]
    subprocess.run([*git, "init", "-q"], check=True)
    subprocess.run([*git, "commit", "-q", "--allow-empty", "-m", "old"], check=True)
    subprocess.run([*git, "tag", "v2026.11.1"], check=True)
    (repo / "scripts").mkdir()
    (repo / "scripts" / "release_notes.py").write_text("")
    subprocess.run([*git, "add", "."], check=True)
    subprocess.run([*git, "commit", "-q", "-m", "scripts"], check=True)
    subprocess.run([*git, "tag", "v2026.11.2"], check=True)
    subprocess.run([*git, "tag", "v2026.11.3"], check=True)
    (repo / "releases.json").write_text(json.dumps([{"tagName": "v2026.11.2", "isDraft": False}]))
    outputs = repo / "outputs.txt"
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "plan_github_releases.py"), "releases.json", str(outputs)],
        cwd=repo,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert outputs.read_text() == 'releases=[{"tag": "v2026.11.3", "latest": true}]\n'
    assert "::warning::v2026.11.1" in result.stdout


# --- no telemetry -------------------------------------------------------------------------------------------------


def test_no_telemetry() -> None:
    """Every workflow turns telemetry off at the top: gh's own switch, and DO_NOT_TRACK for every other tool."""
    assert len(WORKFLOWS) == 5, [path.name for path in WORKFLOWS]
    for path in WORKFLOWS:
        env = yaml.safe_load(path.read_text()).get("env") or {}
        assert env.get("GH_TELEMETRY") == "false", path
        assert env.get("DO_NOT_TRACK") == "1", path


def test_workflow_rules() -> None:
    """bash everywhere, no actions on Gitea, no actions/checkout where pull requests run, every action pinned."""
    for path in WORKFLOWS:
        text = path.read_text()
        workflow = yaml.safe_load(text)
        assert workflow["defaults"]["run"]["shell"] == "bash", path
        assert "permissions" in workflow, path
        triggers = workflow.get(True) or workflow.get("on")  # YAML reads a bare "on" as True
        if ".gitea" in path.parts:
            assert "uses:" not in text, path
            assert re.search(r"image: python:3\.14-\w+@sha256:[0-9a-f]{64}", text), path
        if "pull_request" in triggers:
            assert "uses: actions/checkout" not in text, path
        for action in re.findall(r"uses: (\S+)", text):
            assert re.fullmatch(r"[\w./-]+@[0-9a-f]{40}", action), f"{path.name}: {action} isn't pinned to a commit"


def test_ruff_is_pinned_by_hash() -> None:
    lines = (ROOT / "requirements-ci.txt").read_text()
    assert re.search(r"^ruff==\d+\.\d+\.\d+", lines, re.M)
    assert len(re.findall(r"--hash=sha256:[0-9a-f]{64}", lines)) >= 10
