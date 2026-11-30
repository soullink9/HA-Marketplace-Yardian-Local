"""The Stop all button."""

from homeassistant.const import ATTR_ENTITY_ID, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from pyyardian import NetworkException

from .conftest import FakeClient, refresh


async def test_stop_all(hass: HomeAssistant, setup, client: FakeClient) -> None:
    """Pressing it stops every zone."""
    client.active = {0}
    await refresh(hass, setup)
    await hass.services.async_call("button", "press", {ATTR_ENTITY_ID: "button.yardian_stop_all"}, blocking=True)
    assert client.commands == [("stop_all",)]
    assert hass.states.get("binary_sensor.yardian_watering").state == "off"


async def test_unavailable_while_controller_is_offline(hass: HomeAssistant, setup, client: FakeClient) -> None:
    """The blueprint reads the button's availability to know whether the controller can be reached."""
    client.fail = NetworkException("offline")
    await refresh(hass, setup)
    assert hass.states.get("button.yardian_stop_all").state == STATE_UNAVAILABLE
    client.fail = None
    await refresh(hass, setup)
    assert hass.states.get("button.yardian_stop_all").state != STATE_UNAVAILABLE
