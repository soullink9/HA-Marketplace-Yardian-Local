# Dashboards and Automations

## A dashboard card

This card uses only Home Assistant's built-in cards. Edit a dashboard, add a card, choose **Manual** and paste it,
then change the entity IDs to yours (the controller's device page lists them; these assume a controller named
"Yardian" with zones "Front" and "Back").

```yaml
type: vertical-stack
cards:
  - type: tile
    entity: binary_sensor.yardian_watering
    name: Sprinklers
  - type: entities
    entities:
      - entity: sensor.yardian_active_zone
      - entity: sensor.yardian_last_watering
        format: relative
      - entity: switch.yardian_front
      - entity: switch.yardian_back
      - entity: button.yardian_stop_all
  - type: entities
    title: Run times
    entities:
      - entity: number.yardian_front_run_time
      - entity: number.yardian_back_run_time
  - type: statistics-graph
    title: Water used
    entities:
      - sensor.yardian_water_used
    stat_types:
      - change
    period: day
    days_to_show: 14
    chart_type: bar
```

For the water totals in the Energy dashboard instead, see
[How the Numbers Work](How-the-Numbers-Work.md#adding-it-to-the-energy-dashboard).

## The watering blueprint

The blueprint is the schedule: it decides when to water, skips for weather and town rules, and runs the zones one at
a time, safely. [Installation](Installation.md#4-import-the-blueprint-and-schedule) shows how to import it,
[Lawn Watering](https://github.com/soullink9/HA-Marketplace-Blueprints/blob/main/docs/Lawn-Watering.md) in HA-Marketplace-Blueprints explains every setting, and
[Fail-Safe and Recovery](Fail-Safe-and-Recovery.md) what happens when something goes down.

## Your own automations

The two actions work in any automation or script ([Entities](Entities.md#actions) has the details).

Run one zone for 15 minutes; the controller stops it on its own, even if Home Assistant goes down:

```yaml
action: yardian_local.start_irrigation
target:
  entity_id: switch.yardian_front
data:
  duration: 15
```

Tell everyone when watering starts, without the automation ever failing on a phone that's gone:

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.yardian_watering
    to: "on"
actions:
  - action: yardian_local.notify
    data:
      targets:
        - notify.mobile_app_pixel_9
        - notify.family
      message: "Watering started: {{ states('sensor.yardian_active_zone') }}"
```

Turn a zone switch on from an automation only if its run time is set: a zone with a run time of 0 refuses to start.
