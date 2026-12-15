# Installation

**Needs:** Home Assistant 2026.11 or newer, and a Yardian controller on the same network as Home Assistant, with its
**access token** (shown in the Yardian app). Home Assistant must reach the controller on port 880 (or 80 on some
models); nothing else is contacted.

## Supported controllers

Every controller [pyyardian](https://github.com/aeon-matrix/pyyardian) 1.4.2 knows, on its local API:

| Model | Name | Zones |
|---|---|---|
| YDN1600, YDN1602 | Yardian | 12, 8 |
| PRO1600, PRO1602, PRO1900, PRO1902, PRO1906 | Yardian Pro (YP) | 12, 8, 12, 8, 6 |
| PRO1900C1, PRO1902C1, PRO1906C1 | Yardian Pro C1 (YC) | 12, 8, 6 |

Other models may work if they answer the same API; the zones are then whatever the controller lists. The controller
isn't found automatically (it doesn't announce itself on the network), so you enter its IP address.

## From the Marketplace

Press the Marketplace button in the [README](../README.md), or open **Settings → Marketplace**, add this repository
as a custom repository (`https://github.com/soullink9/HA-Marketplace-Yardian-Local`, category **Integration**), and
install **Yardian Local**. The first install needs no restart: go straight on to [adding the controller](#2-add-the-controller).

To install by hand instead, follow the steps below.

## 1. Download

Copy the [`custom_components/yardian_local`](../custom_components/yardian_local) folder from this repository into
`/config/custom_components/` (so you end up with `/config/custom_components/yardian_local/manifest.json`), then
restart Home Assistant.

Home Assistant installs the one library it needs, [pyyardian](https://github.com/aeon-matrix/pyyardian), by itself
on the first start.

## 2. Add the controller

1. Give the controller a fixed (reserved) IP address in your router, so it can't move.
2. Go to **Settings → Devices & services → Add integration → Yardian Local**.
3. Enter the controller's **IP address** and its **access token** from the Yardian app.

Home Assistant checks both before saving. The controller becomes a device with a switch per zone and the entities
listed in [Entities](Entities.md).

**If you use Home Assistant's built-in Yardian integration, remove it**, so the controller isn't polled twice and the
two don't fight over the zones. Automations that used its `yardian.start_irrigation` action can switch to
`yardian_local.start_irrigation`, which takes the same `duration`.

**The water unit is fixed now.** Water totals and flow rates use gallons if Home Assistant was set to US customary
units when you added the controller, and litres otherwise. Changing Home Assistant's unit system later doesn't change
them, so the Energy dashboard's history stays correct.

## 3. Set run times

On the controller's device page, under **Configuration**:

- Set each zone's **run time** in minutes (0 skips the zone). New zones start at 10 minutes.
- Set **Flow rate** if you want water estimates. [How the Numbers Work](How-the-Numbers-Work.md) shows how to
  find it.

These live in Home Assistant, not on the controller, and are kept across restarts. Turning a zone's switch on runs it
for its run time.

## 4. Import the blueprint and schedule

The blueprint is the schedule: it decides when to water, skips for weather and town rules, and runs the zones. It
lives in [HA-Marketplace-Blueprints](https://github.com/soullink9/HA-Marketplace-Blueprints), next to the other blueprints.

1. [Import the blueprint](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fsoullink9%2FHA-Marketplace-Blueprints%2Fblob%2Fmain%2Fblueprints%2Fyardian_lawn_schedule%2Fyardian_lawn_schedule.yaml), or go to **Settings → Automations & scenes → Blueprints → Import blueprint** and
   paste:
   `https://github.com/soullink9/HA-Marketplace-Blueprints/blob/main/blueprints/yardian_lawn_schedule/yardian_lawn_schedule.yaml`
2. Open the blueprint and choose **Create automation**.
3. Pick your **zones** in the order they should run, and the controller's **Stop all** button. Everything else has a
   sensible default; [Lawn Watering](https://github.com/soullink9/HA-Marketplace-Blueprints/blob/main/docs/Lawn-Watering.md) explains each one.
4. Save.

To pause watering at any time, turn the automation off. If you also use the Yardian app's own schedule, turn that
off, or the lawn may be watered by both.

## Changing the address or access token

- **New IP address:** **Settings → Devices & services → Yardian Local → ⋮ → Reconfigure**, and enter the new address.
  Home Assistant checks that it's the same controller before saving.
- **New access token:** if the token is changed in the Yardian app, Home Assistant shows **Re-authentication
  required** under **Settings → Devices & services**. Select it and enter the new token.

Both keep the entities, their settings, history and the water totals.

## Updating

From the Marketplace, updates show up under **Settings → Updates**. After installing one, Home Assistant asks for a
restart (shown under **Settings → System → Repairs**); the new version runs after it. By hand, replace the
`yardian_local` folder with the new version and restart. To update the blueprint,
re-import it from the address above (Home Assistant asks before overwriting) and reload automations. Your automation
keeps its settings. The [changelog](../CHANGELOG.md) lists what changed.

## Removing

1. Delete the automation(s) made from the blueprint.
2. **Settings → Devices & services → Yardian Local → ⋮ → Delete**.
3. Delete the `/config/custom_components/yardian_local` folder and restart.
