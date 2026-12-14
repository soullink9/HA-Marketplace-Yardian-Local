"""Watering and Standby."""

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
import pytest

from .conftest import FakeClient, refresh


async def test_watering(hass: HomeAssistant, setup, client: FakeClient) -> None:
    """On while any zone runs."""
    assert hass.states.get("binary_sensor.yardian_watering").state == "off"
    client.active = {1}
    await refresh(hass, setup)
    assert hass.states.get("binary_sensor.yardian_watering").state == "on"


@pytest.mark.parametrize(
    ("offset", "expected"),
    [(3600, "on"), (-3600, "off"), (None, "unknown"), ("soon", "unknown"), (True, "unknown"), ("missing", "unknown")],
)
async def test_standby(hass: HomeAssistant, setup, client: FakeClient, offset, expected) -> None:
    """Standby is an end time: on until then; a missing value, or anything that isn't a time, is unknown."""
    now = int(dt_util.utcnow().timestamp())
    if offset == "missing":
        client.oper = {"iRainDelay": 0}
    else:
        client.oper = {"iStandby": now + offset if type(offset) is int else offset}
    await refresh(hass, setup)
    assert hass.states.get("binary_sensor.yardian_standby").state == expected
