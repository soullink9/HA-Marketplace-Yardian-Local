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
    [(3600, "on"), (-3600, "off"), (None, "off"), ("soon", "off")],
)
async def test_standby(hass: HomeAssistant, setup, client: FakeClient, offset, expected) -> None:
    """Standby is an end time: on until then; anything that isn't a time is off."""
    now = int(dt_util.utcnow().timestamp())
    client.oper = {"iStandby": now + offset if isinstance(offset, int) else offset}
    await refresh(hass, setup)
    assert hass.states.get("binary_sensor.yardian_standby").state == expected
