# Disclosure

This project was primarily created for personal use and for my family. While I may provide updates, they are not guaranteed. However, if you've stumbled upon this and find it interesting, feel free to download and use it. I had a great time building this and hope you enjoy it.

Note: Built with the assistance of Claude.ai. I’m putting it here now so you don't have to hunt for it below.

<p align="center">
  <img src="docs/images/logo.png" alt="soullink9 logo" width="200">
</p>

# Yardian Local

A local-only Home Assistant integration for Yardian sprinkler controllers, plus a blueprint that runs your watering
schedule and keeps running safely when Home Assistant doesn't. For anyone with a Yardian controller who wants their
lawn watered on a schedule they control, without the cloud.

[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=soullink9&repository=HA-Marketplace-Yardian-Local&category=integration)

[![Open your Home Assistant instance and start setting up Yardian Local.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=yardian_local)

- **Local only:** talks to the controller on your network, never to the cloud.
- **Fails safe:** every zone is started with a run time, so the controller stops it on its own even if Home
  Assistant goes down mid-cycle.
- **Never waters twice in a day,** even after a crash or power cut, and picks up a missed start when Home Assistant
  or the controller comes back in time.
- **Zone switches and run times,** a Stop all button, and a safety watchdog that stops any zone left on too long.
- **Your schedule:** start at a fixed time, or finish a set time before sunrise (calculated from your home location).
- **Seasons and town rules:** a watering season, watering days, odd/even dates, a watering-allowed sensor, bans,
  drought level and trash pickup days.
- **Weather skips** from your own rain, rain-rate and temperature sensors and an hourly forecast, all unit-aware.
- **Water use** estimated per zone and in total, ready for the **Energy dashboard**.
- **Notifications** to any of your phones, including season start and end reminders.
- **No helpers to create:** setup and settings are done entirely in the UI, with no YAML and no API keys.

Everything appears on one device per controller. This is a hobby project for a sprinkler system: check the first
few cycles yourself, and keep the controller's own run-time limits in place.

## Install

**Needs:** Home Assistant 2026.11 or newer, and a Yardian controller on your network with its access token (shown in
the Yardian app).

1. **Download.** Install **Yardian Local** from the Marketplace (**Settings → Marketplace**; the first button above
   adds this repository), or copy [`custom_components/yardian_local`](custom_components/yardian_local) into
   `/config/custom_components/` and restart.
2. **Add the integration.** Settings → Devices & services → Add integration → **Yardian Local** (or the second
   button above), and enter the controller's IP address and access token. If you use Home Assistant's built-in
   Yardian integration, remove it so the controller isn't polled twice.
3. **Configure.** On the controller's device page, set each zone's **run time** (0 skips a zone) and the **Flow
   rate** if you want water estimates. [Settings](docs/Settings.md) explains each one.
4. **Schedule.** [Import the blueprint](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fsoullink9%2FHA-Marketplace-Yardian-Local%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fyardian%2Fyardian_lawn_schedule.yaml),
   then create an automation from it and pick your zones and the Stop all button. Every other setting is optional.

The [Installation](docs/Installation.md) page has the details, including updating and removing.

## Documentation

The other pages here cover everything else:

| Page | What's in it |
|---|---|
| [Installation](docs/Installation.md) | Download, setup, the blueprint, updating and removing. |
| [Settings](docs/Settings.md) | What you enter when adding the controller, and the run times and flow rates on its device page. |
| [Entities](docs/Entities.md) | Every entity, the two actions, and the diagnostics download. |
| [Dashboards and Automations](docs/Dashboards-and-Automations.md) | A ready-made dashboard card, the blueprint, and examples for your own automations. |
| [Blueprint Settings](docs/Blueprint-Settings.md) | Every blueprint setting: schedule, season, recovery, weather, local rules and notifications. |
| [Fail-Safe and Recovery](docs/Fail-Safe-and-Recovery.md) | What happens when Home Assistant or the controller goes down, and why it never waters twice. |
| [How the Numbers Work](docs/How-the-Numbers-Work.md) | Where each value comes from, the water estimate, finding your flow rate and the Energy dashboard. |
| [Troubleshooting](docs/Troubleshooting.md) | Debug logging, common questions and known issues. |
| [Privacy](docs/Privacy.md) | Every connection it makes, the telemetry checks, and security. |
| [Development](docs/Development.md) | The file map, how data flows, the checks and the release files. |

## Privacy and Security

No account, no cloud and no tracking. The integration contacts only the controller at the address you enter, on your
own network, to read its zones and start or stop watering; nothing else leaves your Home Assistant. The access token
is stored in Home Assistant's config entry and never appears in the log or the diagnostics download. There is no
telemetry anywhere in the project, and the workflows switch off the GitHub CLI's own telemetry: see
[Privacy](docs/Privacy.md) and [SECURITY.md](SECURITY.md).

## Contributing

Bug reports and pull requests are welcome: [open an issue](https://github.com/soullink9/HA-Marketplace-Yardian-Local/issues/new/choose).
[Development](docs/Development.md) and [CONTRIBUTING.md](CONTRIBUTING.md) cover how the code is laid out, how to run
the checks and how to release.

## Credits

- **The Yardian controller's local API**, reached through [pyyardian](https://github.com/aeon-matrix/pyyardian) by
  Aeon Matrix (MIT License), installed as a dependency.
- **Home Assistant's built-in [Yardian integration](https://github.com/home-assistant/core/tree/dev/homeassistant/components/yardian)**
  (Home Assistant Core, [Apache License 2.0](https://github.com/home-assistant/core/blob/dev/LICENSE.md)): the setup
  with host and access token, the polling and its error handling in `config_flow.py` and `coordinator.py`, the zone's
  enabled flag and reading standby from `iStandby` are adapted from it. The `start_irrigation` action keeps its name
  and limits so automations carry over.
- **The blueprint's sunrise calculation** uses NOAA's
  [General Solar Position Calculations](https://gml.noaa.gov/grad/solcalc/solareqns.PDF) (public domain).

Yardian and Aeon Matrix are trademarks of Aeon Matrix; this project is not affiliated with or endorsed by them. The
icon is original artwork made for this project.

Everything else was written for this project, with help from Claude, Anthropic's AI model.

## License

[MIT License](custom_components/yardian_local/LICENSE). You may use, copy, change and share this integration freely,
as long as you keep the copyright notice.
