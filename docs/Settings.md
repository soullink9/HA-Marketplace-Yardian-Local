# Settings

Yardian Local has no **Configure** form: what you set when adding the controller is checked against it and saved,
and everything else is a setting on the controller's device page, so you can change it from a dashboard too. The
watering schedule's own settings are in the blueprint; [Lawn Watering](https://github.com/soullink9/HA-Marketplace-Blueprints/blob/main/docs/Lawn-Watering.md) explains each one.

## When adding the controller

| Option | Default | What it does |
|---|---|---|
| **Host / IP address** | | The controller's address on your network. Give it a reserved address in your router so it can't move. Change it later with **⋮ → Reconfigure**. |
| **Access token** | | Shown in the Yardian app. If it changes there, Home Assistant asks for the new one (**Re-authentication required**). |

The water unit is fixed at this moment too: gallons if Home Assistant uses US customary units, litres otherwise
([How the Numbers Work](How-the-Numbers-Work.md#units) says why).

## On the device page

Under **Configuration** on the controller's device page (**Settings → Devices & services → Yardian Local**):

| Option | Default | What it does |
|---|---|---|
| **`<zone>` run time** | 10 min | Minutes the zone runs when its switch is turned on, and what the blueprint uses. 0 to 120; 0 skips the zone. |
| **Flow rate** | 0 | The flow rate every zone uses for the water estimate, in gal/min or L/min. 0 means no estimate. |
| **`<zone>` flow rate** | 0 (disabled) | A zone's own flow rate, for a zone that uses noticeably more or less water. Disabled by default; left at 0, the zone uses the shared **Flow rate**. |

These live in Home Assistant, not on the controller. They stay editable while the controller is offline and are
kept across restarts.

## Choosing values

- **Run times:** start with what your installer or the Yardian app used, then adjust per zone. A zone's run time is
  also capped by the blueprint's **Longest a zone may run** setting.
- **Flow rate:** measure it at your water meter; [How the Numbers Work](How-the-Numbers-Work.md#finding-your-flow-rate)
  shows how. Set the per-zone rate only for zones that differ a lot (drip lines next to rotors).
