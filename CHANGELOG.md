# Changelog

## 2026.12.22

Nothing changes in how Yardian Local works. This is a dependency update for the checks, and there is nothing to change
in your setup. The integration's own requirement, pyyardian 1.4.2, is still the newest release.

### Repository

- ruff 0.17.7 → 0.17.8 (`requirements-ci.txt`) and mypy 2.4.1 → 2.5.0 (`requirements-mypy.txt`), both pinned by
  version and wheel hashes.
- mypy checks the integration against Home Assistant 2026.12.3, was 2026.12.2 (`requirements_typing.txt`).
- Gitea job image `python:3.14-trixie` moved to its current digest.
- The test environment now uses meteorjson 3.13.0, the patched fork of orjson that Home Assistant ships, through
  meteorjson-orjson 0.1.0 (`requirements_test.txt`). The test package still installs orjson, which has known
  vulnerabilities and no fixed release. The integration itself uses neither. Both checked for telemetry: none
  ([Privacy](docs/Privacy.md)).
- Pinned habluetooth 7.1.2 for the tests, the version the test package's Home Assistant pins. The test package accepts
  any newer one, and with 10.0.1 (released 2026-12-21) every test fails before it starts.
- Already the newest, unchanged: `actions/checkout`, `actions/setup-python`, hassfest, the HACS action and
  `pytest-homeassistant-custom-component` 0.13.375.

## 2026.12.14

The lawn watering blueprint has moved to [HA-Marketplace-Blueprints](https://github.com/soullink9/HA-Marketplace-Blueprints),
next to the other blueprints, and is no longer part of this repository or its releases. The copy there is newer
(v0.8.0): it checks that every stop worked, sends a critical alert if water may still be running, and checks for bans,
cold and the controller before each zone, not just rain. The integration itself doesn't change.

- **If you already use the blueprint,** switch to the new copy once: go to **Settings → Automations & scenes →
  Blueprints → Import blueprint**, paste
  `https://github.com/soullink9/HA-Marketplace-Blueprints/blob/main/blueprints/yardian_lawn_schedule/yardian_lawn_schedule.yaml`
  and confirm overwriting the existing blueprint, then reload automations. Your automations keep their settings, and
  **Re-import blueprint** works again afterwards (the old address stops working with this release). Then open each
  automation made from it and check **Other notification targets**: the old **Other notify actions** text box is
  gone, so pick any extra notify targets again.
- **If you copied the blueprint file in by hand** instead of importing it, the import above adds it as a second
  blueprint. Open each automation's YAML (⋮ → **Edit in YAML**), change `path:` under `use_blueprint:` to
  `soullink9/yardian_lawn_schedule.yaml`, save, then delete the old blueprint.
- **Docs:** the [Installation](docs/Installation.md) page and the README import the blueprint from its new home, and
  the Blueprint Settings page is replaced by [Lawn Watering](https://github.com/soullink9/HA-Marketplace-Blueprints/blob/main/docs/Lawn-Watering.md)
  in HA-Marketplace-Blueprints. Blueprint bug reports go there too.

### Repository

- Removed `blueprints/`, `tests/test_blueprint.py` and `docs/Blueprint-Settings.md`. Releases now publish only
  `yardian_local.zip` (`scripts/build_package.py`, `scripts/release_notes.py`), and the minimum Home Assistant version
  check no longer reads the blueprint.

## 2026.12.13

Yardian Local now meets every rule of Home Assistant's integration quality scale up to Platinum, the highest tier.
Watering, the entities and the blueprint work as before; nothing to change in your setup.

- **Standby shows unknown, not off,** when the controller's answer doesn't include it, so a missing value no longer
  looks like "not in standby".
- **`yardian_local.start_irrigation` is always available,** like `yardian_local.notify`: it's registered when the
  integration loads instead of when a controller connects, so automations that use it stay valid while the controller
  is offline.
- **Docs:** [Installation](docs/Installation.md) lists the supported controllers, and
  [Troubleshooting](docs/Troubleshooting.md) notes that the controller isn't discovered automatically.

### Repository

- `custom_components/yardian_local/quality_scale.yaml` records every quality scale rule as done or exempt, with the
  reason, and `manifest.json` declares `"quality_scale": "platinum"`. `tests/test_quality_scale.py` keeps it complete.
- Strict typing: mypy 2.4.1 in strict mode, pinned by version and hashes (`requirements-mypy.txt`), checks the
  integration against Home Assistant 2026.12.2 (`requirements_typing.txt`) in its own `.venv-typing/`. A type stub in
  `typings/pyyardian/` covers the library, which has no type hints. New `typing` job in GitHub's CI;
  `scripts/check.sh` runs it everywhere else.
- The tests now fail below 95% coverage (99% today).
- mypy and its dependencies checked for telemetry: none ([Privacy](docs/Privacy.md)).

## 2026.12.12

Dependency update: every dependency checked against its newest release. Nothing changes in the integration, the
entities or the blueprint.

- The integration's own requirement, pyyardian 1.4.2, is still the newest release (the version Home Assistant
  2026.12.2 ships). It doesn't use orjson, the JSON library whose vulnerabilities Home Assistant 2026.12.2 fixes; update
  Home Assistant itself to 2026.12.2 for that fix.

### Repository

- ruff 0.17.6 → 0.17.7 (pinned by version and wheel hashes in `requirements-ci.txt`).
- Gitea job image `python:3.14-trixie` moved to its current digest.
- Already the newest, unchanged: `actions/checkout` v7.0.1, `actions/setup-python` v7.1.0, hassfest, the HACS action
  and `pytest-homeassistant-custom-component` 0.13.375.

## 2026.11.29

Housekeeping release: the project now follows the same maintenance rules as its sister projects. Watering, the
entities and the blueprint work as before, and nothing changes in your setup.

- **Versions are now dates.** This release is 2026.11.29, the format Home Assistant uses for itself; a second
  release on the same day gets a fourth number (2026.11.29.2). The Marketplace offers it as an update over 1.3.2.
- **Now under the MIT License** (it was GPL-3.0): use, copy, change and share it freely, as long as you keep the
  copyright notice. Earlier releases keep their licence.
- **Renaming an entity ID keeps the entity in place.** Home Assistant 2026.11 can rename an entity without removing
  and re-adding it; the integration now says it supports that, so a renamed run time or flow rate isn't restored a
  second time.
- **Clearer setup errors.** A problem that isn't a connection problem now shows "Unexpected error" on the setup form
  and logs the details, instead of "Cannot reach the controller".
- **The diagnostics download includes the controller's setup** (with the address, access token, Yardian ID and
  serial number removed), which helps with bug reports.
- The documentation pages are reorganised: [Settings](docs/Settings.md), [Entities](docs/Entities.md),
  [Dashboards and Automations](docs/Dashboards-and-Automations.md), [How the Numbers Work](docs/How-the-Numbers-Work.md)
  and [Troubleshooting](docs/Troubleshooting.md) are new or renamed, and [Privacy](docs/Privacy.md) lists every
  connection and the telemetry checks. A [security policy](SECURITY.md) says how to report a vulnerability.

### Repository

- Tests now run on a real Home Assistant with `pytest-homeassistant-custom-component` (pinned in
  `requirements_test.txt`), replacing the stand-ins in `tests/stubs.py`. Its newest release still brings Home
  Assistant 2026.10.4, so `tests/conftest.py` bridges the setup and unload differences for the test run until a
  2026.11 version is out.
- The checks live in `scripts/` (`install_checks.sh`, `check.sh`, `release_tag.sh`, `publish_github_release.sh`), so
  Gitea and GitHub run the same code. Every workflow uses bash, turns telemetry off (`GH_TELEMETRY`, `DO_NOT_TRACK`,
  checked by a test), and the GitHub workflows that run on pull requests fetch with plain git instead of
  `actions/checkout`.
- The Gitea image is pinned by digest, and ruff by version and wheel hashes (`requirements-ci.txt`).
- The release scripts accept only date-version tags, never publish pre-releases, and check the brand icons' sizes and
  the licence in the zip.
- Schemas use `probatio`, and `from __future__ import annotations` is gone, as Home Assistant 2026.11 does.
- The licence is MIT (`LICENSE`, also inside the integration folder so it ships in the zip), the Code of Conduct is
  the Contributor Covenant 2.1, and `SECURITY.md` is new.

## 1.3.2 (2026-11-25)

Dependency check. Nothing changes in the integration or the blueprint, and nothing to change in your setup.

- **pyyardian stays at 1.4.2 or newer.** That's the latest release, and the version Home Assistant 2026.11 ships.

### Repository

- GitHub workflows use `actions/checkout` v7.0.1 and `actions/setup-python` v7.1.0 (from v5.1.0 and v6.3.0), and
  the latest hassfest action. All are still pinned to a commit.
- Gitea workflows run in `python:3.14-trixie` (Debian 13, the current stable) instead of `python:3.14-bookworm`.

## 1.3.1 (2026-11-22)

Hardening from a security review. Nothing to change in your setup.

- **`yardian_local.notify` only sends notifications.** It now calls only `notify.` actions: any other target
  (`script.…`, `shell_command.…`) is skipped and logged as an error, so it can't be used to run other actions. Notify
  targets keep working as before, with or without the `notify.` prefix, and a bad target still never stops watering.
- **Odd answers from the controller no longer break entities.** A zone that's malformed or no longer reported shows
  as unavailable instead of raising an error, running zones that aren't real zones are ignored (and get no water
  counted), and a rain delay that isn't a whole number of seconds shows as unknown.
- **Damaged saved data is ignored.** Water totals that aren't a finite, non-negative number, an unreadable (or future) last
  watering time, and restored run times or flow rates outside their range are dropped (and logged) instead of
  showing NaN or breaking setup. A run time or flow rate that is dropped goes back to its default.
- **Diagnostics remove network details** too: host name, IP and MAC addresses, Wi-Fi name and password, and
  coordinates, whatever the controller calls the field.

### Repository

- GitHub workflows pin every action (checkout, setup-python, hassfest, the HACS action) to a commit. The GitHub
  release workflow is read only except for the job that publishes, and no checkout leaves its token behind.
- New `tests/test_integration.py` runs the integration's code against a fake controller, on every push and before
  every release.

## 1.3.0 (2026-11-15)

**Needs Home Assistant 2026.11 or newer.** Only the latest Home Assistant release is supported from now on. On an
older version the Marketplace keeps offering 1.2.1. Update Home Assistant first, then update the blueprint too
(re-import it) because it now needs 2026.11 as well.

- **New access token without starting over:** when the controller rejects the token (it was changed in the
  Yardian app), Home Assistant asks for the new one (**Re-authentication required**). Before, the integration
  just failed.
- **Reconfigure:** change the controller's IP address from **⋮ → Reconfigure**. It checks that the address is
  the same controller. Entities, settings, history and water totals stay.
- Entity names, icons and error messages now come from the translation files (`translations/en.json`,
  `icons.json`), as Home Assistant 2026.11 expects. The English names and the entity IDs don't change.
- Uses Home Assistant 2026.11's setup and unload pattern: setup returns nothing, and a failed unload shows its
  reason. Commands go to the controller one at a time.
- Removed code that was only there for older Home Assistant versions. The water unit is now recorded when the
  controller is added. Controllers that are already set up keep the unit they have.

### Repository

- Every check runs on Python 3.14 only, and ruff targets 3.14.
- `hacs.json`, the blueprint and the docs require Home Assistant 2026.11.

## 1.2.1 (2026-11-15)

No changes to the integration.

### Repository

- Gitea is the main copy: its runner checks every push and publishes releases (`.gitea/workflows/`), with nothing
  downloaded from GitHub, so it keeps working when GitHub can't be reached. Gitea push-mirrors to GitHub, and every
  push from it publishes on GitHub the releases GitHub doesn't have yet, with the same files and notes, where the
  Marketplace installs from.
- The release helpers live in `scripts/` and are used by both: the version check and notes, building the zip, and
  publishing on Gitea. Every release's notes now start with how to install it.
- The release's zip is now always `yardian_local.zip` (it had the version in its name), so
  `.../releases/latest/download/yardian_local.zip` always gets the newest. Each zip is checked before it's published.
  `yardian_lawn_schedule.yaml`, the blueprint, is still published next to it.

## 1.2.0 (2026-11-04)

- Moved to its own repository, [HA-Marketplace-Yardian-Local](https://github.com/soullink9/HA-Marketplace-Yardian-Local), so it can be installed and updated
  from the Home Assistant Marketplace (Home Assistant 2026.11 and newer). Installing by hand works as before.
- Lists its categories, so it shows up in the right place when browsing the Marketplace. No other changes to how
  the integration works.

## 1.1.1 (2026-11-02)

- No changes to the integration.

## 1.1.0 (2026-11-01)

- No changes to the integration.

## 1.0.2 (2026-11-01)

- A new icon: original artwork of a lawn sprinkler, in place of the Aeon Matrix logo. The logo and dark-mode
  images are removed, so Home Assistant shows the icon everywhere.

## 1.0.0 (2026-11-01)

Initial release.

- Yardian Local integration: local-only control of a Yardian controller (host and access token, set up in the UI).
- Zone switches that always send a run time, so the controller stops each zone on its own; a Stop all button.
- Run times and flow rates kept in Home Assistant (no helpers to create), restored after restarts.
- Estimated water use per zone and in total, ready for the Energy dashboard; the unit is fixed at setup so
  changing Home Assistant's unit system later can't corrupt the history.
- Last watering, Active zone, Watering, Standby and Rain delay sensors; firmware on the device page when the
  controller reports it; a diagnostics download.
- `yardian_local.start_irrigation` and `yardian_local.notify` (a notification that skips missing phones instead of
  stopping the automation).
- Brand images for the integration (Home Assistant 2026.3 and newer show them).
- The fail-safe lawn watering blueprint: fixed-time or finish-before-sunrise schedules, a watering season with
  reminders, watering days and odd/even dates, town rules, weather and forecast skips, recovery after Home
  Assistant or the controller comes back, never watering twice in a day, a safety watchdog and notifications.
