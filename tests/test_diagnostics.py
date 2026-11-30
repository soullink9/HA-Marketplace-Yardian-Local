"""The diagnostics download: what helps support a model stays, identifiers, network details and location don't."""

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.components.diagnostics import get_diagnostics_for_config_entry
from pytest_homeassistant_custom_component.typing import ClientSessionGenerator

from .conftest import HOST, TOKEN, FakeClient, load_fixture, refresh

SECRETS = [
    TOKEN,
    HOST,
    "IOTC-123",
    "192.168.1",
    "HomeNet",
    "hunter2",
    "AA:BB",
    "aa-bb",
    "yardian-1234",
    "yardian.local",
    "SN1",
    "YID1",
    "37.1",
    "-122.0",
    "10.0.0.7",
    "fe80::1",
]


async def test_diagnostics(hass: HomeAssistant, hass_client: ClientSessionGenerator, setup, client: FakeClient) -> None:
    """Nothing identifying survives; ordinary fields, times and names are not over-redacted."""
    client.oper = load_fixture("oper_info.json")
    setup.runtime_data.raw_info = load_fixture("device_info.json") | {
        "access_token": "secret",
        "localIP": "192.168.1.50",
        "macAddr": "aa-bb-cc-dd-ee-ff",
        "ssid": "HomeNet",
        "host": "yardian.local",
    }
    await refresh(hass, setup)
    result = await get_diagnostics_for_config_entry(hass, hass_client, setup)
    text = repr(result)

    assert [secret for secret in SECRETS if secret in text] == []
    assert result["device_info"]["model"] == "PRO1902"
    assert result["device_info"]["zones"] == 8
    assert result["device_info"]["fwVersion"] == "4.1"
    assert result["entry"]["data"]["units"] == "metric"
    oper = result["oper_info"]
    assert (oper["iRainDelay"], oper["region"], oper["iMasterValveId"], oper["iTimezoneOffset"]) == (0, "US", 3, -28800)
    assert oper["sensor1"] == {"mode": 1}
    assert "06:00:00" in text and "Front lawn" in text
    assert result["zones"] == [["Front", 1], ["Back", 1]]
