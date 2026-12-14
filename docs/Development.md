# Development

For anyone changing the code. [CONTRIBUTING.md](../CONTRIBUTING.md) has the rules the code keeps, how to check a change
and how to release.

## Files

```
custom_components/yardian_local/
  __init__.py        connects to one controller, sets up the platforms
  const.py           domain, poll interval, water-counting limits, storage key; each value says why
  coordinator.py     polling, the water estimate, saved data (water totals, last watering)
  entity.py          the base entity: device, unique ID, sending commands, renaming in place
  switch.py          a switch per zone
  number.py          run times and flow rates (kept in Home Assistant, restored after restarts)
  sensor.py          Active zone, Last watering, Rain delay, Water used (total and per zone)
  binary_sensor.py   Watering, Standby
  button.py          Stop all
  services.py        both actions: notify and start_irrigation (registered once, at load)
  diagnostics.py     the diagnostics download (identifiers removed)
  config_flow.py     the setup form (host and access token, fixes the unit system), re-authentication, Reconfigure
  services.yaml, translations/en.json (names and messages), icons.json, brand/, LICENSE
  quality_scale.yaml every quality scale rule, done or exempt (see Quality scale below)
blueprints/automation/yardian/
  yardian_lawn_schedule.yaml   the schedule; its header comment maps the flow
tests/               pytest with a real Home Assistant; tests/README.md lists every file
typings/pyyardian/   type stub for the part of pyyardian the integration uses (the library has no type hints)
scripts/             the checks and release helpers both forges run (see the table below)
.gitea/workflows/    tests and releases on Gitea, the main copy (no GitHub needed)
.github/workflows/   GitHub's checks (hassfest, the Marketplace's) and its copy of each release
docs/                these pages
```

## Data shapes

- `coordinator.data`: `{"zones": [[name, enabled, ...], ...], "active": {zone, ...}, "oper": {...}}`, zone numbers
  0-based (the controller's numbering); entities show them 1-based.
- Saved file `.storage/yardian_local.<entry_id>.water`: `{"water": {"<zone>": total}, "last_start": "<ISO time>"}`.
  A bare `{"<zone>": total}` file from early versions still loads.
- Config entry data: `host`, `access_token`, the device information the controller reported at setup (`yid`, `model`,
  `serialNumber`, ...) and `units` (`imperial` or `metric`). Config entry version 1.1; any change to it bumps the
  version and adds a step to `async_migrate_entry`.

## Entity naming and IDs

- Unique IDs are `<yid>_<key>` (`YID1_zone_0`, `YID1_flow`, `YID1_zone_0_minutes`) and never change: a change would
  orphan users' entities and Energy history.
- Names come from `translations/en.json` by `translation_key`, with the zone's name from the Yardian app as
  `{zone_name}`; zone switches are named after the zone itself. Icons are in `icons.json`.
- With a controller named "Yardian" and a zone "Front": `switch.yardian_front`, `number.yardian_front_run_time`,
  `sensor.yardian_front_water_used`, `sensor.yardian_water_used`, `button.yardian_stop_all`.

## Data sources

Only the controller, through pyyardian: `fetch_device_info` (setup), `fetch_device_state` and `fetch_oper_info`
(every poll), `start_irrigation`, `stop_zone` and `stop_irrigation` (commands). The API isn't documented, so every
answer is checked before use.

## How data flows

- `YardianCoordinator` polls the controller every 15 seconds (`fetch_device_state`, `fetch_oper_info`). Its `data` is
  the zone list, the set of running zones (0-based) and the operating info. Every entity reads from it.
- Every answer from the controller is checked before it's used (`clean_zones`, `clean_active` in
  `coordinator.py`): a zone list that isn't a list fails the poll, a malformed zone becomes a disabled placeholder,
  and running zones that aren't real zone numbers are ignored. Saved data is checked the same way when it loads
  (`clean_water`, `clean_last_start`), and restored number settings must be finite and within their range.
- The coordinator also holds what lives in Home Assistant: `run_minutes` and `flow` (filled in by the number entities
  from their restored state), `water` and `last_start` (saved in `.storage/`).
- **Water:** each poll credits the zones that were running at the previous poll with the time since then (capped at
  `MAX_POLL_GAP`), at their flow rate, measured with a monotonic clock. One delayed save is scheduled at a time, so it
  isn't pushed back by every poll.
- **Last watering:** `async_mark_start` saves immediately. Zone switches call it when they start a zone, and polling
  calls it when watering starts from anywhere else (not within 2 minutes of a start Home Assistant made).

## How the blueprint decides

Triggers: `schedule` (the minute the cycle should start), `ha_start`, `controller_back` (the Stop all button leaves
`unavailable`), `watchdog` (a zone on longer than the cap plus 2 minutes) and `reminder`.

1. Silent exits: not a watering day, out of season, too early, another run busy, or today already handled (the
   automation's `last_triggered` or the **Last watering** sensor, found through the Stop all button's device).
2. Past the recovery window: notify, stop.
3. Controller offline: wait for it, until the recovery window ends.
4. Weather and local rules: skip with the reasons.
5. Run zones one at a time with `yardian_local.start_irrigation`, checking each starts and stops on time.

**The start time is calculated twice**: in the `schedule` trigger and in the `start_ts` variable. They must stay
identical; `test_blueprint.py` fails if they differ.

## Checks

```sh
scripts/install_checks.sh   # ruff and mypy (pinned by hashes), the test suite, and .venv-typing/ for mypy, on Python 3.14
scripts/check.sh            # ruff check and format, mypy --strict, pytest (at least 95% coverage), then the release zip
```

mypy checks against the newest Home Assistant (`requirements_typing.txt`) in its own environment, `.venv-typing/`,
because the test suite's package brings an older one. pyyardian has no type hints, so `typings/pyyardian/` types the
part the integration uses.

The tests run on a real Home Assistant (`pytest-homeassistant-custom-component`), with the controller faked by
`tests/conftest.py`. That package lags Home Assistant: its newest release brings Home Assistant 2026.10.4, so a
fixture there bridges the 2026.11 setup and unload changes for the test run. Nothing runs against a real
controller, so try changes on one before releasing. Gitea's runner runs all of these on every push; GitHub runs
them too, plus Home Assistant's `hassfest` and the Marketplace's checks.

## Security trade-offs

Decisions made on purpose, and why:

- **No TLS, and local addresses allowed.** The controller only speaks plain HTTP on the local network, so requests
  can't verify a certificate, and the usual block on private IP addresses would block the only host the integration
  talks to.
- **Requests go through pyyardian.** The library sets its own timeout and follows aiohttp's defaults for redirects;
  the integration doesn't make requests of its own, so it can't add `allow_redirects=False`. The controller is on
  the user's own network and never redirects.
- **pyyardian is required as a minimum version (`>=1.4.2`), not an exact pin.** Home Assistant Core ships it for the
  built-in Yardian integration, and hassfest rejects an exact pin of a package Core depends on, because Core's next
  bump would then break the install.

## Quality scale

The integration meets Home Assistant's
[integration quality scale](https://developers.home-assistant.io/docs/core/integration-quality-scale/) up to
**Platinum** (`"quality_scale": "platinum"` in `manifest.json`). Every rule is listed in
[`quality_scale.yaml`](../custom_components/yardian_local/quality_scale.yaml) as done or exempt, with the reason, and
`tests/test_quality_scale.py` keeps that list complete. Home Assistant's own checker (hassfest) grades only Core
integrations, so the file is this project's record rather than an official grade.

Exempt, because they don't apply: **discovery** and updating the address from it (the controller doesn't announce
itself), **stale devices** and **dynamic devices** (one device per controller; zones are read at setup and a reload
picks up new ones, see [Troubleshooting](Troubleshooting.md#known-issues)), **repair issues** (re-authentication and
Reconfigure cover what the user can fix), and custom **triggers** and **conditions** (there are none). There is no
options flow: every setting is an entity on the device page instead, so it can be changed from a dashboard.
Translations other than English are left out, by choice.

One deliberate exception inside a rule: `yardian_local.notify` never raises, although actions should raise on failure
(it logs instead, so a missing phone can't stop the watering automation; see [Entities](Entities.md#yardian_localnotify)).

## Tests and releases: the files

Gitea is the main copy of this repository; it push-mirrors to GitHub, the public copy people install from.

| File | What it does |
|---|---|
| `.gitea/workflows/test.yml` | Runs every check on each push to Gitea (`scripts/check.sh`, on Python 3.14), with no actions downloaded from GitHub |
| `.gitea/workflows/release.yml` | Publishes a release on Gitea (Run workflow button, or a pushed version tag); its tag then reaches GitHub through the push mirror |
| `.github/workflows/release.yml` | After any push from Gitea's mirror (or from its Run workflow button), publishes every version tag GitHub has no release for yet, with the same files, title and notes as Gitea's: the copy the Marketplace installs from |
| `.github/workflows/ci.yml` | GitHub's checks on every push and pull request, and weekly: lint, the tests and Home Assistant's `hassfest` (which comes from GitHub, so it runs only there) |
| `.github/workflows/validate.yml` | The Marketplace's own checks (the HACS action), which its catalog requires; GitHub only, for the same reason |
| `scripts/release_notes.py` | Shared by both release workflows: checks the version, gives the release's title, writes the notes (install steps with the zip's address on GitHub, then the changelog section) |
| `scripts/build_package.py` | Builds `dist/yardian_local.zip`, the same bytes every time, and checks it with `check_package.py`; copies `yardian_lawn_schedule.yaml` next to it |
| `scripts/check_package.py` | Checks the zip the way it gets installed: one `yardian_local/` folder, a manifest for that domain at the repository's version, the icon, exactly the integration's files |
| `scripts/publish_gitea_release.py` | Creates or updates the Gitea release and uploads its files, through Gitea's API (standard library only) |
| `scripts/plan_github_releases.py` | Used by the GitHub release workflow: lists the version tags GitHub has no published release for yet, oldest first, and which one becomes "Latest" (standard library only) |
| `scripts/install_checks.sh` | Installs ruff (pinned by version and hashes) and the test suite |
| `scripts/check.sh` | Every check: ruff, pytest, the zip build (`lint` or `test` for part of it) |
| `scripts/release_tag.sh` | Gitea release: works out the tag from a pushed tag or the version typed into Run workflow |
| `scripts/publish_github_release.sh` | GitHub release: publishes one release with `gh`, replacing a leftover draft |
| `tests/test_release.py` | Tests the scripts (publishing against a fake Gitea server), the date version rules, and that every workflow turns telemetry off |
