"""Zone switches and the start_irrigation action: every start carries a duration, odd zone lists don't crash."""

from homeassistant.const import ATTR_ENTITY_ID, STATE_OFF, STATE_ON, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.util import dt as dt_util
import pytest
from pyyardian import NetworkException

from .conftest import FakeClient, refresh


async def turn_on(hass: HomeAssistant, entity_id: str) -> None:
    await hass.services.async_call("switch", "turn_on", {ATTR_ENTITY_ID: entity_id}, blocking=True)


async def test_zone_runs_for_its_run_time(hass: HomeAssistant, setup, client: FakeClient) -> None:
    """Turning a zone on sends its run time (10 minutes by default) and records the start."""
    state = hass.states.get("switch.yardian_front")
    assert state.state == STATE_OFF
    assert state.attributes["zone"] == 1
    assert state.attributes["run_minutes"] == 10

    await turn_on(hass, "switch.yardian_front")
    assert client.commands == [("start", 0, 10)]
    assert hass.states.get("switch.yardian_front").state == STATE_ON
    assert setup.runtime_data.last_start is not None
    assert setup.runtime_data.last_start <= dt_util.utcnow()


async def test_zone_without_run_time_is_refused(hass: HomeAssistant, setup, client: FakeClient) -> None:
    """A run time of 0 means skip: the zone is never started without a duration."""
    await hass.services.async_call(
        "number", "set_value", {ATTR_ENTITY_ID: "number.yardian_front_run_time", "value": 0}, blocking=True
    )
    with pytest.raises(ServiceValidationError):
        await turn_on(hass, "switch.yardian_front")
    assert client.commands == []


async def test_start_irrigation(hass: HomeAssistant, setup, client: FakeClient) -> None:
    """yardian_local.start_irrigation runs the zone for the minutes given, within 1 to 1440."""
    await hass.services.async_call(
        "yardian_local", "start_irrigation", {ATTR_ENTITY_ID: "switch.yardian_back", "duration": 25}, blocking=True
    )
    assert client.commands == [("start", 1, 25)]
    for duration in (0, 1441):
        with pytest.raises(Exception):  # noqa: B017 - the schema's own Invalid type
            await hass.services.async_call(
                "yardian_local",
                "start_irrigation",
                {ATTR_ENTITY_ID: "switch.yardian_back", "duration": duration},
                blocking=True,
            )


async def test_turn_off(hass: HomeAssistant, setup, client: FakeClient) -> None:
    """Turning a zone off stops it."""
    client.active = {0}
    await refresh(hass, setup)
    await hass.services.async_call("switch", "turn_off", {ATTR_ENTITY_ID: "switch.yardian_front"}, blocking=True)
    assert client.commands == [("stop", 0)]
    assert hass.states.get("switch.yardian_front").state == STATE_OFF


async def test_command_failure(hass: HomeAssistant, setup, client: FakeClient) -> None:
    """A command the controller doesn't take shows as an error instead of silently doing nothing."""

    async def broken(zone, minutes):
        raise NetworkException("offline")

    client.start_irrigation = broken
    with pytest.raises(HomeAssistantError):
        await turn_on(hass, "switch.yardian_front")


async def test_disabled_and_malformed_zones(hass: HomeAssistant, entry, client: FakeClient) -> None:
    """A zone disabled in the app, or malformed in the controller's answer, is unavailable; nothing crashes."""
    client.zones = [["Front", 1], ["Back", 0], "junk", ["Short"]]
    client.active = {0, 3, 7, -1, True, "1"}
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    states = [hass.states.get(f"switch.yardian_{name}").state for name in ("front", "back", "zone_3", "zone_4")]
    assert states == [STATE_ON, STATE_UNAVAILABLE, STATE_UNAVAILABLE, STATE_UNAVAILABLE]
    assert entry.runtime_data.data["active"] == {0, 3}

    # The controller later reports fewer zones than at setup: the extra switches go unavailable.
    client.zones, client.active = [["Front", 1]], {5}
    await refresh(hass, entry)
    assert hass.states.get("switch.yardian_front").state == STATE_OFF
    assert hass.states.get("switch.yardian_back").state == STATE_UNAVAILABLE


@pytest.mark.parametrize("zones", [None, "zones", 5, {"0": ["Front", 1]}])
async def test_zone_list_that_isnt_a_list(hass: HomeAssistant, setup, client: FakeClient, zones) -> None:
    """A zone list that isn't a list fails the poll: entities go unavailable until a good answer arrives."""
    client.zones = zones
    await refresh(hass, setup)
    assert not setup.runtime_data.last_update_success
    assert hass.states.get("switch.yardian_front").state == STATE_UNAVAILABLE

    client.zones = [["Front", 1], ["Back", 1]]
    await refresh(hass, setup)
    assert hass.states.get("switch.yardian_front").state == STATE_OFF
