"""Setup and unload: a working controller, a rejected token, an unreachable controller, saving on unload."""

from awesomeversion import AwesomeVersion
from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntryState
from homeassistant.const import __version__ as HA_VERSION
from homeassistant.core import HomeAssistant
import pytest
from pyyardian import NetworkException, NotAuthorizedException

from .conftest import FakeClient


async def test_setup(hass: HomeAssistant, setup) -> None:
    """A reachable controller sets up, with one switch per zone."""
    assert setup.state is ConfigEntryState.LOADED
    assert hass.states.get("switch.yardian_front") is not None
    assert hass.states.get("switch.yardian_back") is not None


async def test_rejected_token_starts_reauth(hass: HomeAssistant, entry, client: FakeClient) -> None:
    """A token the controller rejects fails setup and asks the user for a new one."""
    client.fail = NotAuthorizedException("bad token")
    assert not await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.SETUP_ERROR
    flows = hass.config_entries.flow.async_progress()
    assert [flow["context"]["source"] for flow in flows] == [SOURCE_REAUTH]


@pytest.mark.parametrize("error", [NetworkException("offline"), TimeoutError(), OSError("no route")])
async def test_unreachable_controller_retries(hass: HomeAssistant, entry, client: FakeClient, error) -> None:
    """An unreachable controller is retried later instead of failing for good."""
    client.fail = error
    assert not await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_unload_saves_totals(hass: HomeAssistant, setup, hass_storage) -> None:
    """Unloading writes the water totals straight away, so a reload never rewinds them."""
    setup.runtime_data.water[0] = 12.5
    assert await hass.config_entries.async_unload(setup.entry_id)
    assert setup.state is ConfigEntryState.NOT_LOADED
    saved = hass_storage[f"yardian_local.{setup.entry_id}.water"]["data"]
    assert saved["water"] == {"0": 12.5}


def test_package_bridge_still_needed() -> None:
    """Fails once the test package brings Home Assistant 2026.11: then delete test_package_bridge in conftest.py."""
    assert AwesomeVersion(HA_VERSION) < AwesomeVersion("2026.11.0"), "delete test_package_bridge from conftest.py"
