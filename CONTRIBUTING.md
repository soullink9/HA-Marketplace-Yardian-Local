# Contributing to Yardian Local

Thanks for helping. This page is for anyone changing the code: how to check a change, the rules the code keeps, how
to write commits, and how a release is made. [Development](docs/Development.md) has the file map and how data flows.

## Checking a change

You need Python 3.14, what Home Assistant 2026.11 runs on and what the workflows use. From the repository root:

```sh
scripts/install_checks.sh   # ruff (requirements-ci.txt) and mypy (requirements-mypy.txt), pinned by version and hashes,
                            # the test suite (requirements_test.txt), and mypy's own .venv-typing/ (requirements_typing.txt)
scripts/check.sh            # ruff check && ruff format --check, mypy, pytest with coverage, then the zip build
```

`scripts/check.sh lint` runs only ruff, `scripts/check.sh typing` only mypy, and `scripts/check.sh test` only the tests
(which fail below 95% coverage) and the zip build; `scripts/install_checks.sh lint|test|typing` installs just what each
needs. These scripts are exactly what Gitea's and GitHub's workflows run. GitHub also runs Home Assistant's `hassfest`
and the Marketplace's own checks, which come from GitHub and can only run there.

**The quality scale.** The integration meets Home Assistant's
[integration quality scale](https://developers.home-assistant.io/docs/core/integration-quality-scale/) up to
Platinum, the tier in `manifest.json`. `custom_components/yardian_local/quality_scale.yaml` records every rule as done
or exempt, with the reason; `tests/test_quality_scale.py` fails if a rule is missing or an exemption has no reason. A
change must keep every rule met: strict typing (mypy, settings in `pyproject.toml`), test coverage above 95%,
translated errors and entity names, and the docs pages. When Home Assistant adds a rule, add it to both files.
`typings/pyyardian/` types the part of pyyardian the integration uses, since the library has no type hints: check it
whenever pyyardian is updated.

Then install the change on a test Home Assistant and run one zone for a minute: nothing in the tests talks to a real
controller.

## Standards for every change

- **Readable over clever.** Write code a newcomer can follow on the first read. Prefer a few plain lines with a named
  variable to a dense one-liner, a nested conditional expression, or a trick that needs a comment to decode.
- **Comment the why.** Every function and class has a docstring. Comments explain why the code does something
  non-obvious (a quirk of the controller, a Home Assistant rule, a deliberate trade-off), not what each line does.
- **Keep names consistent.** The same words for the same things, Home Assistant's conventions for entities and config
  entries, `snake_case` in Python.
- **Keep the docs in step.** When you change a function, class or behaviour, update its docstring, its comments, the
  pages under `docs/`, the README and `CHANGELOG.md` in the same commit.
- **Keep the tests green.** Every change keeps existing behaviour and passes every test. When you fix a bug, add the
  situation that caused it to the tests so it stays fixed.
- **No new dependencies without approval.** Don't add a library (to `manifest.json`, the requirements files or CI)
  or an action without asking in an issue first.
- **No telemetry, ever.** No analytics, usage reporting or phone-home anywhere, including tools whose telemetry is on
  by default. Every workflow sets `GH_TELEMETRY: "false"` and `DO_NOT_TRACK: "1"` at the top, and
  `test_no_telemetry` fails without them. When adding or updating a tool, check it and list it in
  [Privacy](docs/Privacy.md#telemetry).
- **Validate everything from the controller.** Its API isn't documented: wrong types, NaN and out-of-range values
  count as missing, one bad zone never fails the whole update, and raw answers are never logged.
- **No secrets in logs.** Never log the access token, the controller's identifiers or its network details; the
  diagnostics download redacts them (`diagnostics.py`, checked by `test_diagnostics.py`).

The rules this project keeps on top of those:

- **Local only.** The integration talks to the controller's address the user enters, and nothing else.
- **Every start has a duration.** Nothing may start a zone without a run time. That's what lets the controller stop
  a zone on its own when Home Assistant is down; it is the project's main safety promise.
- **Never water twice in a day.** The blueprint decides a day is handled from the automation's `last_triggered` and
  the integration's **Last watering** sensor. `async_mark_start` saves that time immediately (not with the usual
  delay) so it survives a power cut. Keep both when changing either side.
- **No helpers.** Users set everything in the UI; settings the integration needs (run times, flow rates) are its own
  number entities.
- **Saved data must keep loading.** `.storage/yardian_local.<entry_id>.water` holds `{"water": {zone: total},
  "last_start": iso}`; `async_load` in `coordinator.py` also reads a bare `{zone: total}` file. Entity unique IDs
  (`<yid>_<key>`) must never change, or users lose their entities and Energy history. A change to what the config
  entry stores bumps `VERSION` or `MINOR_VERSION` in `config_flow.py` and adds a step to `async_migrate_entry`.
- **One dependency.** `pyyardian`, required in `manifest.json` as a minimum version (`>=`), never an exact pin. Home
  Assistant Core ships it for its own Yardian integration, so Core's version is the one installed, and `hassfest`
  rejects an exact pin of a package Core depends on. Raise the minimum only when the code needs something newer.

**Adding an entity:** add the class to the matching platform file with a new, permanent `key` and a
`_attr_translation_key` (its name goes in `translations/en.json`, its icon in `icons.json`), read its value from
`coordinator.data` (or a coordinator attribute for Home Assistant-side values), add it to `test_translations.py`'s
names, and list it on the [Entities](docs/Entities.md) page.

**Changing the start time calculation:** it exists twice in the blueprint (the `schedule` trigger and the `start_ts`
variable). Change both the same way; `tests/test_blueprint.py` fails if they differ.

### Test layout

pytest with `pytest-homeassistant-custom-component`: a real Home Assistant in the test process.
[tests/README.md](tests/README.md) lists every file.

```
tests/
  conftest.py               fixtures: custom integrations enabled, a config entry, the fake controller
  fixtures/                 the controller's answers (JSON), including identifiers for the diagnostics test
  test_init.py              setup, unload, ConfigEntryNotReady / ConfigEntryAuthFailed
  test_config_flow.py       user, reauth and reconfigure flows, every error, duplicates
  test_<platform>.py        one per platform: every entity's state, attributes, availability
  test_diagnostics.py       diagnostics output, and that nothing identifying survives
  test_<subject>.py         other checks (services, coordinator, translations, blueprint)
  test_release.py           the release scripts, version rules, workflow rules, no telemetry
```

Set the integration up the way Home Assistant does (`MockConfigEntry(...).add_to_hass(hass)`, then
`hass.config_entries.async_setup`), read entities through `hass.states`, and fake the controller with the
`client` fixture; tests never use the network. `await hass.async_block_till_done()` belongs in tests only.

`pytest-homeassistant-custom-component` lags Home Assistant. `requirements_test.txt` pins its newest release, and its
comment says which Home Assistant that brings. While it is older than the release the integration targets, the
`test_package_bridge` fixture in `conftest.py` adapts the test run, and `test_package_bridge_still_needed` fails as a
reminder once a matching version is installed: then delete both.

### The Marketplace

`hacs.json` at the root is the Marketplace's file: the name it lists and the oldest Home Assistant version the
integration works with, now `2026.11.0`. The same minimum is in the README's and the Installation page's **Needs**
line and in the blueprint's `min_version`; `test_translations.py` fails if they differ. `hacs.json` doesn't set
`zip_release`: the Marketplace installs `custom_components/yardian_local/` from the tagged source, and the release zip
is for installing by hand. Users add the repository as a custom repository (the README's first button).

### Only the latest Home Assistant

Only the latest Home Assistant release is supported. When a new one comes out, raise the minimum in all the places
above, remove anything kept only for older versions (no backwards-compatibility code), and opt in to new behaviour
straight away (like 2026.11's `async_entity_id_changed` in `entity.py`). Check the Home Assistant core source at the
release tag and the [contributors blog](https://contributors.home-assistant.io/blog/) for what changed.

**Names, icons and messages live in files, not code:** entity names in `translations/en.json` (under `entity`, by the
entity's `translation_key`), icons in `icons.json`, error messages under `exceptions` in `en.json`. No URL in any
translation string: hassfest rejects them, so pass links in through `description_placeholders`.

## Commits

[Conventional Commits](https://www.conventionalcommits.org/): a type, then a short summary in the imperative, lower
case. Types: `feat`, `fix`, `ci`, `docs`, `refactor`, `test`, `chore`. A release commit ends its subject with
`, release <version>`. The body says in plain sentences what changed for the user and why, then lists the changes.

```
feat: rename entities in place, release 2026.11.29

Home Assistant 2026.11 can rename an entity without removing it:
- the base entity defines async_entity_id_changed
- docs/Entities.md says so
```

```
fix: keep the last value when the controller is briefly unreachable, release 2026.12.3
docs: explain the safety settings
```

A breaking change (entity IDs, state values, removed settings) adds `!` after the type and a `BREAKING CHANGE:`
paragraph. The only trailer is `Co-authored-by:` for a contributor whose work is applied.

## Releasing

Gitea is the main copy of this repository. It push-mirrors to GitHub, which is the public copy: the Marketplace
installs from GitHub, so every link in the docs and release notes points there.

**Versions are dates:** `YYYY.M.D` of the release day (US Eastern time), without leading zeros (`2026.1.5`, not
`2026.01.05`), and a fourth number from 2 up for a later release the same day (`2026.11.29.2`). That's Home
Assistant's own format; it reads the same under Python's version rules, and the Marketplace sorts it correctly (a
suffix like `-R2` would sort as a pre-release, below the first release). There are no pre-releases.

Every change to anything that ships or runs (the integration, the blueprint, tests, scripts, workflows, pins) is a
release:

1. Bump `version` in `custom_components/yardian_local/manifest.json`, the only version in the project.
2. Add `## <version>` at the top of [CHANGELOG.md](CHANGELOG.md), moving anything under `## Unreleased` into it:
   user-facing bullets first, then `### Repository` for what users never see. A maintenance-only release opens with
   "Nothing changes in how Yardian Local works."
3. Run every check above, and try the release on a real controller.
4. Commit on `main`, tag it, and push both to Gitea:
   ```sh
   git tag -a v2026.11.29 -m "Yardian Local 2026.11.29"
   git push origin main v2026.11.29
   ```
   Gitea's **Release** workflow (`.gitea/workflows/release.yml`) checks the tag is a date version that matches the
   manifest and has a changelog section (`scripts/release_notes.py`), runs every check, builds `yardian_local.zip`
   and checks it installs (`scripts/build_package.py`), and publishes the release **V2026.11.29** with the zip, the
   blueprint and notes (`scripts/publish_gitea_release.py`). If anything fails, nothing is published. **Actions →
   Release → Run workflow** with the version does the same and creates the tag.
5. Gitea's push mirror sends `main` and the tag to GitHub (when commits are pushed, and every 8 hours). Every push
   from it starts GitHub's **Release** workflow, which publishes each version tag that has no GitHub release yet,
   oldest first, with the same checks, files, title and notes. The Marketplace picks it up from there.

A change to documentation only (the README, `docs/`, the root `.md` files) is not released: commit it as
`docs: <what changed>` on `main`, with no version bump and no tag. The next release mentions it under
`### Repository` if it's worth noticing.

**Pinning.** GitHub actions are pinned by full commit SHA with the version in a comment, the Gitea image
(`python:3.14-trixie`) by digest, ruff by version and every wheel's sha256 in `requirements-ci.txt`, and mypy and
everything it needs the same way in `requirements-mypy.txt`. `requirements_typing.txt` pins the Home Assistant mypy
checks against: move it to every new Home Assistant release. To update one, look up the new value (`git ls-remote`
for actions, the Docker registry for the image digest, PyPI's JSON API for ruff's hashes, `uv pip compile` as the
file's header says for mypy's), check its changelog for breaking changes and telemetry, replace every occurrence (`grep -rn` the
old value), and ship it as a maintenance release. The workflows that run on pull requests fetch the code with plain
git instead of `actions/checkout`, which reports to GitHub on pull requests with no way to switch it off.

**Gitea settings.** The workflows use no actions and run in containers, with bash as the shell. When the runner's
jobs can't reach Gitea at its public address, set an Actions variable `GITEA_INTERNAL_URL` (for example
`http://gitea-server:3000`). If your Gitea ignores workflow `permissions:`, set the repository's default Actions token
to read-only and add a `RELEASE_TOKEN` secret that can only create releases. The push mirror must have "sync when
commits are pushed" on and mirror tags.

**Keep every tag on Gitea.** The push mirror makes GitHub's tags match Gitea's, so a tag deleted on Gitea is deleted
on GitHub too, and its GitHub release turns into a draft. Never delete or move a pushed tag; fix forward with a new
release. Never make tags or releases on GitHub itself.

**A release doesn't appear on GitHub?** Check that the mirror has synced (Gitea: **Settings → Repository → Mirror
settings → Synchronize now**), then GitHub's **Actions → Release** run. Its plan job lists the tags it found without a
release; **Run workflow** publishes them straight away. A tag from before the release scripts existed is skipped with
a warning.

## Reporting bugs

[Open an issue](https://github.com/soullink9/HA-Marketplace-Yardian-Local/issues/new/choose) with your Home Assistant
version, the Yardian Local version, your controller model, the steps and what you expected. Two things help most: the
log (**Settings → System → Logs**, search for `yardian_local`) and the diagnostics file (**Settings → Devices &
services → Yardian Local → ⋮ → Download diagnostics**; identifiers are removed). For a schedule problem, add the
automation's trace (**Settings → Automations**, open it, ⋮ → **Traces**).

Please follow the [Code of Conduct](CODE_OF_CONDUCT.md).
