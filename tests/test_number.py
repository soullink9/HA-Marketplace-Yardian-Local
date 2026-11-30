"""Run times and flow rates: kept in Home Assistant, restored after a restart, and damaged values ignored."""

import math

from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant, State
import pytest
from pytest_homeassistant_custom_component.common import mock_restore_cache_with_extra_data

from .conftest import FakeClient


def restored(entity_id: str, value, low: float, high: float, unit: str) -> tuple:
    """A saved state for a number entity, as Home Assistant keeps it across a restart."""
    extra = {
        "native_value": value,
        "native_min_value": low,
        "native_max_value": high,
        "native_step": 1,
        "native_unit_of_measurement": unit,
    }
    return (State(entity_id, str(value)), extra)


@pytest.mark.parametrize(
    ("run_time", "expected_run_time", "flow", "expected_flow"),
    [
        (25.0, 25.0, 7.5, 7.5),
        (math.nan, 10, math.nan, 0.0),
        (math.inf, 10, 500.0, 0.0),
        (-1.0, 10, -2.0, 0.0),
        (10_000.0, 10, 200.0, 200.0),
    ],
)
async def test_restore(
    hass: HomeAssistant, entry, client: FakeClient, run_time, expected_run_time, flow, expected_flow
) -> None:
    """A restored value within range is kept; NaN, infinity or out of range goes back to the default."""
    mock_restore_cache_with_extra_data(
        hass,
        [
            restored("number.yardian_front_run_time", run_time, 0, 120, "min"),
            restored("number.yardian_flow_rate", flow, 0, 200, "L/min"),
        ],
    )
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert float(hass.states.get("number.yardian_front_run_time").state) == expected_run_time
    assert float(hass.states.get("number.yardian_flow_rate").state) == expected_flow
    assert hass.states.get("switch.yardian_front").attributes["run_minutes"] == int(expected_run_time)
    await hass.config_entries.async_unload(entry.entry_id)


async def test_defaults_and_set(hass: HomeAssistant, setup) -> None:
    """New zones start at 10 minutes; setting a value changes what the zone switch uses."""
    assert float(hass.states.get("number.yardian_back_run_time").state) == 10
    await hass.services.async_call(
        "number", "set_value", {ATTR_ENTITY_ID: "number.yardian_back_run_time", "value": 15}, blocking=True
    )
    assert hass.states.get("switch.yardian_back").attributes["run_minutes"] == 15
    assert hass.states.get("number.yardian_flow_rate").attributes["unit_of_measurement"] == "L/min"
