# Troubleshooting

What to check when something isn't working, and what Yardian Local can't do (yet).

## Debug logging

1. **Settings → Devices & services → Yardian Local → ⋮ → Enable debug logging.**
2. Make the problem happen again.
3. **⋮ → Disable debug logging.** Home Assistant then offers the log file to download.

Normal operation logs nothing above debug level. The log never holds the access token. Check it for anything else
private (the controller's address appears in some messages) before attaching it to an issue, and add the diagnostics
download (see [Entities](Entities.md#diagnostics-download)), which removes identifiers and network details for you.

## Common questions

- **The setup form says "Cannot reach the controller".** Check the IP address (the controller's own page in your
  router lists it) and that Home Assistant and the controller are on the same network. The controller answers on
  port 880.
- **"Re-authentication required" appears.** The access token was changed in the Yardian app: select the message and
  enter the new one.
- **Everything is unavailable after the controller got a new address.** Use **⋮ → Reconfigure** to enter the new one,
  and give the controller a reserved address in your router.
- **A zone's switch is unavailable.** The zone is disabled in the Yardian app, or the controller no longer lists it.
- **An entity I just enabled shows Unknown.** Home Assistant reloads the integration about 30 seconds after you enable
  an entity; it shows its value from then on.
- **The water total looks wrong.** It's an estimate from the flow rate: see
  [How the Numbers Work](How-the-Numbers-Work.md). Watering while Home Assistant is down isn't counted.
- **The lawn was watered twice, or not at all.** Look at the automation's trace (**Settings → Automations**, open it,
  ⋮ → **Traces**): every skip and stop says why. [Fail-Safe and Recovery](Fail-Safe-and-Recovery.md) explains each
  situation.

## Known issues

### The integration

- **The controller isn't discovered.** It doesn't announce itself on the network, so enter its IP address when adding
  it, and use **Reconfigure** if the address changes.
- **New or renamed zones need a reload.** Zones and their names are read when the integration starts. After adding or
  renaming a zone in the Yardian app, reload the integration (**Settings → Devices & services → Yardian Local → ⋮ →
  Reload**).
- **Stopping one zone stops all on Yardian Pro (YP).** The library can only stop everything on those models.
- **Standby and rain delay are read only.** Set them in the Yardian app. The blueprint doesn't read them either; use
  its weather skips, or turn the automation off, to pause watering from Home Assistant.
- **Water use is an estimate**, not a meter reading, and watering while Home Assistant is down isn't counted. See
  [How the Numbers Work](How-the-Numbers-Work.md).
- **The water unit can't be changed** after the controller is added (on purpose, to protect the history).
- **The library version follows Home Assistant's.** Home Assistant ships pyyardian for its built-in Yardian
  integration, and that version is the one used, so a fix that needs a newer pyyardian waits until Home Assistant
  Core moves to it.

### The blueprint

The blueprint comes from [HA-Marketplace-Blueprints](https://github.com/soullink9/HA-Marketplace-Blueprints); report blueprint problems there.

- **One zone at a time**, in the order you pick. There's no running zones in parallel, and no cycle-and-soak (splitting
  a zone's time into shorter runs).
- **One cycle a day per automation**, with one set of watering days for all its zones. For a second daily cycle, or
  different days for different zones, make another automation from the blueprint with its own zones, start time and
  days. Give them start times far enough apart that one cycle has finished before the next begins.
- **Sunrise is calculated, not read from a sensor**, to within about two minutes, and a cycle that would have to start
  before midnight starts at midnight.
- **Notifications to Companion app devices** are sent to `notify.mobile_app_<device name>`. If you renamed the
  phone's notify action separately from its device, pick it under **Other notification targets** instead.
