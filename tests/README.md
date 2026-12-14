# Tests

pytest with [pytest-homeassistant-custom-component](https://github.com/MatthewFlamm/pytest-homeassistant-custom-component):
a real Home Assistant runs in the test process, and the controller is faked in `conftest.py`, so the tests need no
controller and no network. Run them from the repository root:

```sh
scripts/install_checks.sh
python -m pytest
```

| File | What it checks |
|---|---|
| `conftest.py` | Fixtures: custom integrations enabled, a config entry, the fake controller (`FakeClient`), and the bridge to the older Home Assistant the test package brings (see `requirements_test.txt`) |
| `fixtures/` | The controller's device and operating information, as it answers, with identifiers and network details for the diagnostics test |
| `test_init.py` | Setup, a rejected token (re-authentication), an unreachable controller (retried), unload saving the water totals |
| `test_config_flow.py` | Adding a controller, every error on the form, duplicates, the unit system, re-authentication and Reconfigure, including a different controller at the address |
| `test_switch.py` | Zone switches and `start_irrigation`: every start has a duration, 0 minutes is refused, disabled, malformed and missing zones are unavailable |
| `test_button.py` | Stop all, and its availability while the controller is offline |
| `test_binary_sensor.py` | Watering and Standby (unknown when the controller doesn't report it) |
| `test_sensor.py` | Active zone, Last watering, Rain delay, the water estimate and its cap after a long gap |
| `test_number.py` | Run times and flow rates: defaults, changes, and restored values that are damaged or out of range |
| `test_coordinator.py` | Saved water totals and last watering time, good and damaged files |
| `test_quality_scale.py` | `quality_scale.yaml` lists every quality scale rule, each one up to the tier in `manifest.json` is done or exempt, and every exemption has a reason |
| `test_services.py` | Both actions exist as soon as the integration loads; `yardian_local.notify` only ever calls `notify.` actions, and never fails on a missing phone |
| `test_diagnostics.py` | The diagnostics download keeps what helps and removes identifiers, network details and location |
| `test_translations.py` | Every entity's name and icon resolve, the English names don't change, no URL in any translation, the minimum Home Assistant version agrees everywhere, every docs page is linked from the README |
| `test_blueprint.py` | Static checks for the watering blueprint |
| `test_release.py` | The release scripts (publishing against a fake Gitea server), the date version rules, the workflow rules and the no-telemetry check |

Nothing here talks to a real controller, so try changes on a real Home Assistant and a real controller too.
