# Privacy

**Nothing leaves your network.** Yardian Local has no account, no cloud connection, no API key and no tracking. It
talks only to the controller's address you entered, on your own network, through the
[pyyardian](https://github.com/aeon-matrix/pyyardian) library and Home Assistant's shared web session.

## Every request

| Sent to | What is sent | Why | How often |
|---|---|---|---|
| Your controller, `http://<address>:880` (some models answer on port 80 instead; the library finds out at setup) | The access token, in a request header | Read the device information when adding it and at each start; read the zones, running zones and operating information | Every 15 seconds |
| The same address | The access token, and the zone and minutes, or a stop | Start or stop watering when a switch, button, action or the blueprint asks | Only when asked |

The blueprint only reads entities already in your Home Assistant (your weather sensors, forecast and town sensors) and
sends notifications through your own notify actions. No location is sent anywhere: the blueprint's sunrise time is
calculated on your Home Assistant from your home location.

## What's stored in Home Assistant

- **The controller's address and access token**, plus the device information it reported at setup (Yardian ID,
  model, serial number), in Home Assistant's own configuration storage.
- **Run times and flow rates**, as the number entities' saved states.
- **Water totals and the last watering time**, in `/config/.storage/yardian_local.<entry id>.water`.

## Telemetry

**None.** The integration, the blueprint, the release scripts and the CI that tests and publishes them contain no
analytics, usage reporting, crash reporting or phone-home code. Every workflow sets `GH_TELEMETRY=false` and
`DO_NOT_TRACK=1`, and a test (`test_no_telemetry` in `tests/test_release.py`) fails if a workflow leaves them out.

Tools checked:

| Tool | Status |
|---|---|
| GitHub CLI (`gh`), used by GitHub's release workflow | Telemetry on by default; switched off with `GH_TELEMETRY` and `DO_NOT_TRACK` |
| `actions/checkout` on pull requests to a public repository | Sends GitHub a report with no switch to turn it off, so the workflows that run on pull requests fetch the code with plain git; only the release workflow, which never runs on pull requests, uses it |
| hassfest, the HACS action, `actions/setup-python`, ruff, mypy and what it brings | Checked: nothing sent (mypy opens only a local socket, for its optional daemon) |
| pyyardian | Checked: talks only to the controller |
| `pytest-homeassistant-custom-component` and what it brings (including `pytest-codspeed`) | Checked: nothing sent; the CodSpeed plugin does nothing unless run with `--codspeed`, which the checks never do |
| meteorjson and meteorjson-orjson, the patched JSON library in the test environment | Checked: nothing sent |
| pip installing from PyPI | Its User-Agent (operating system, Python version) ends up in PyPI's public download statistics. That's PyPI's server log, not code here, and it can't be turned off |

## Security

- **The access token** is stored only in the config entry. It's never written to the log, and the diagnostics
  download removes it.
- **Diagnostics** remove the access token, Yardian ID, serial number and IOTC ID, and anything about your network or
  location the controller reports (host name, IP and MAC addresses, Wi-Fi name and password, coordinates), so the file
  is safe to attach to an issue. Logs aren't filtered the same way: check them for anything private before posting.
- **No TLS:** the controller only speaks plain HTTP on your local network, so the token travels unencrypted there.
  Keep the controller on a network you trust. Requests time out after a few seconds (the library's own timeout).
  [Development](Development.md#security-trade-offs) lists the other trade-offs.
- **Reporting a vulnerability:** privately, through GitHub's **Report a vulnerability** button; see
  [SECURITY.md](../SECURITY.md).
