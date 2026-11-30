"""Active zone, Last watering, Rain delay and the water estimate."""

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
import pytest

from .conftest import FakeClient, refresh


async def test_active_zone(hass: HomeAssistant, setup, client: FakeClient) -> None:
    """Names the running zones, or Idle."""
    assert hass.states.get("sensor.yardian_active_zone").state == "Idle"
    client.active = {0, 1}
    await refresh(hass, setup)
    assert hass.states.get("sensor.yardian_active_zone").state == "Front, Back"


async def test_last_watering_from_outside(hass: HomeAssistant, setup, client: FakeClient) -> None:
    """Watering started from the Yardian app also counts as the last watering."""
    assert hass.states.get("sensor.yardian_last_watering").state == "unknown"
    client.active = {0}
    await refresh(hass, setup)
    last = dt_util.parse_datetime(hass.states.get("sensor.yardian_last_watering").state)
    assert last is not None and last <= dt_util.utcnow()


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (3600, "3600"),
        (0, "0"),
        (-5, "unknown"),
        ("3600", "unknown"),
        (True, "unknown"),
        (1.5, "unknown"),
        (None, "unknown"),
    ],
)
async def test_rain_delay(hass: HomeAssistant, setup, client: FakeClient, raw, expected) -> None:
    """Only a whole, non-negative number of seconds is shown."""
    client.oper = {"iRainDelay": raw}
    await refresh(hass, setup)
    assert hass.states.get("sensor.yardian_rain_delay").state == expected


async def test_operating_info_not_a_dict(hass: HomeAssistant, setup, client: FakeClient) -> None:
    """Operating info that isn't a dict is ignored rather than failing the poll."""
    client.oper = ["not", "a", "dict"]
    await refresh(hass, setup)
    assert setup.runtime_data.last_update_success
    assert setup.runtime_data.data["oper"] == {}


async def test_water_estimate(hass: HomeAssistant, setup, client: FakeClient) -> None:
    """30 s at 6 L/min is about 3 L; zones that aren't real zones get nothing."""
    coordinator = setup.runtime_data
    assert hass.states.get("sensor.yardian_water_used").attributes["unit_of_measurement"] == "L"
    coordinator.flow[None] = 6.0
    client.active = {0, 9}
    await refresh(hass, setup)
    coordinator._last_poll -= 30  # 30 seconds pass
    await refresh(hass, setup)
    assert set(coordinator.water) == {0}
    assert float(hass.states.get("sensor.yardian_front_water_used").state) == pytest.approx(3.0, abs=0.1)
    assert float(hass.states.get("sensor.yardian_water_used").state) == pytest.approx(3.0, abs=0.1)


async def test_long_gap_is_capped(hass: HomeAssistant, setup, client: FakeClient) -> None:
    """A long gap between polls never credits more than a minute of water."""
    coordinator = setup.runtime_data
    coordinator.flow[None] = 6.0
    client.active = {0}
    await refresh(hass, setup)
    coordinator._last_poll -= 3600
    await refresh(hass, setup)
    assert coordinator.water[0] == pytest.approx(6.0, abs=0.1)
