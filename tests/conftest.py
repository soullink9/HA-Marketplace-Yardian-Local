"""Shared fixtures: a real Home Assistant (from pytest-homeassistant-custom-component) and a fake controller.

The controller is faked by replacing ``AsyncYardianClient.create`` with a function that returns ``FakeClient``, so
nothing ever touches the network and the tests pass offline. Each test changes what the fake controller answers
(``zones``, ``active``, ``oper``, ``fail``) and then refreshes the coordinator.
"""

from collections.abc import AsyncGenerator
import json
from pathlib import Path
from unittest.mock import patch

from awesomeversion import AwesomeVersion
from homeassistant.config_entries import ConfigEntries
from homeassistant.const import CONF_ACCESS_TOKEN, CONF_HOST, __version__ as HA_VERSION
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pyyardian import YardianDeviceState

import custom_components.yardian_local as integration
from custom_components.yardian_local.const import CONF_UNITS, DOMAIN

FIXTURES = Path(__file__).parent / "fixtures"
HOST = "192.0.2.10"
TOKEN = "secret-token"


def load_fixture(name: str) -> dict:
    """A JSON file from tests/fixtures/."""
    return json.loads((FIXTURES / name).read_text())


class FakeClient:
    """A controller that answers with whatever the test puts in its attributes, and records the commands sent."""

    def __init__(self) -> None:
        self.info = load_fixture("device_info.json")
        self.zones = [["Front", 1], ["Back", 1]]
        self.active = set()
        self.oper = {"iRainDelay": 0, "iStandby": 0}
        self.fail: Exception | None = None  # raised by every poll while set
        self.commands = []

    async def fetch_device_info(self):
        if self.fail:
            raise self.fail
        return self.info

    async def fetch_device_state(self):
        if self.fail:
            raise self.fail
        return YardianDeviceState(self.zones, self.active)

    async def fetch_oper_info(self):
        return self.oper

    async def start_irrigation(self, zone, minutes):
        self.commands.append(("start", zone, minutes))
        self.active = {zone}

    async def stop_irrigation(self):
        self.commands.append(("stop_all",))
        self.active = set()

    async def stop_zone(self, zone):
        self.commands.append(("stop", zone))
        self.active = set()


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Let Home Assistant load custom_components/yardian_local in every test."""
    return


@pytest.fixture(autouse=True)
def test_package_bridge():
    """Run the 2026.11 integration on the older Home Assistant the test package brings. Tests only.

    pytest-homeassistant-custom-component lags Home Assistant: its newest release (see requirements_test.txt) still
    installs Home Assistant 2026.10, and it doesn't import with 2026.11. The integration targets 2026.11 only, where
    setup and unload return None and ``async_unload_platforms_or_raise`` exists. On anything older this fixture
    adapts the three calls for the test run; the integration's own code is unchanged. Delete this fixture when the
    test package brings Home Assistant 2026.11 (the test_package_bridge_still_needed test in test_init.py then fails, as a reminder).
    """
    if AwesomeVersion(HA_VERSION) >= AwesomeVersion("2026.11.0"):
        yield
        return
    setup_entry, unload_entry = integration.async_setup_entry, integration.async_unload_entry

    async def setup_returning_true(hass, entry):
        await setup_entry(hass, entry)
        return True

    async def unload_returning_true(hass, entry):
        await unload_entry(hass, entry)
        return True

    async def unload_platforms_or_raise(self, entry, platforms):
        if not await self.async_unload_platforms(entry, platforms):
            raise HomeAssistantError("a platform failed to unload")

    with (
        patch.object(integration, "async_setup_entry", setup_returning_true),
        patch.object(integration, "async_unload_entry", unload_returning_true),
        patch.object(ConfigEntries, "async_unload_platforms_or_raise", unload_platforms_or_raise, create=True),
    ):
        yield


@pytest.fixture
def client() -> FakeClient:
    """The fake controller, used by setup and by the config flow."""
    fake = FakeClient()

    async def create(session, host, token=None):
        fake.created_with = (host, token)
        if fake.fail:
            raise fake.fail
        return fake

    with (
        patch("custom_components.yardian_local.AsyncYardianClient.create", side_effect=create),
        patch("custom_components.yardian_local.config_flow.AsyncYardianClient.create", side_effect=create),
    ):
        yield fake


@pytest.fixture
def entry(hass: HomeAssistant) -> MockConfigEntry:
    """A config entry for one controller, as the config flow would have made it (metric units)."""
    data = {CONF_HOST: HOST, CONF_ACCESS_TOKEN: TOKEN, CONF_UNITS: "metric"} | load_fixture("device_info.json")
    config_entry = MockConfigEntry(domain=DOMAIN, title="Yardian", unique_id="YID1", data=data)
    config_entry.add_to_hass(hass)
    return config_entry


@pytest.fixture
async def setup(hass: HomeAssistant, entry: MockConfigEntry, client: FakeClient) -> AsyncGenerator[MockConfigEntry]:
    """Set the integration up the way Home Assistant does, and return the entry; unload it after the test.

    Unloading stops the coordinator, so the refresh a command asks for doesn't outlive the test.
    """
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    yield entry
    await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def refresh(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """Poll the fake controller now, and let every entity update."""
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
