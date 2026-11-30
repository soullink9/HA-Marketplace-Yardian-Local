"""The config flow: adding a controller, every error on the form, duplicates, re-authentication and Reconfigure."""

from homeassistant import config_entries
from homeassistant.const import CONF_ACCESS_TOKEN, CONF_HOST
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.util.unit_system import US_CUSTOMARY_SYSTEM
import pytest
from pyyardian import NetworkException, NotAuthorizedException

from custom_components.yardian_local.const import CONF_UNITS, DOMAIN

from .conftest import HOST, TOKEN, FakeClient

USER_INPUT = {CONF_HOST: HOST, CONF_ACCESS_TOKEN: TOKEN}


async def start_user_flow(hass: HomeAssistant):
    """Open the setup form."""
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {}
    return result


async def test_user_flow(hass: HomeAssistant, client: FakeClient) -> None:
    """Host and token that work create an entry keyed by the Yardian ID, with the unit system fixed (metric)."""
    result = await start_user_flow(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER_INPUT)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Yardian"
    assert result["result"].unique_id == "YID1"
    assert result["data"][CONF_HOST] == HOST
    assert result["data"][CONF_UNITS] == "metric"
    assert client.created_with == (HOST, TOKEN)


async def test_user_flow_us_customary(hass: HomeAssistant, client: FakeClient) -> None:
    """With US customary units, water is fixed to gallons at setup."""
    hass.config.units = US_CUSTOMARY_SYSTEM
    result = await start_user_flow(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER_INPUT)
    assert result["data"][CONF_UNITS] == "imperial"


@pytest.mark.parametrize(
    ("error", "shown"),
    [
        (NotAuthorizedException("bad token"), "invalid_auth"),
        (NetworkException("offline"), "cannot_connect"),
        (TimeoutError(), "cannot_connect"),
        (OSError("no route"), "cannot_connect"),
        (ValueError("surprise"), "unknown"),
    ],
)
async def test_user_flow_errors(hass: HomeAssistant, client: FakeClient, error, shown) -> None:
    """Each failure shows its error on the form, and the form works once the problem is fixed."""
    result = await start_user_flow(hass)
    client.fail = error
    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER_INPUT)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": shown}

    client.fail = None
    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER_INPUT)
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_user_flow_duplicate(hass: HomeAssistant, entry, client: FakeClient) -> None:
    """The same controller can't be added twice."""
    result = await start_user_flow(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER_INPUT)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_reauth(hass: HomeAssistant, setup, client: FakeClient) -> None:
    """A new token is checked against the same controller and saved."""
    result = await setup.start_reauth_flow(hass)
    assert result["step_id"] == "reauth_confirm"

    client.fail = NotAuthorizedException("still wrong")
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_ACCESS_TOKEN: "wrong"})
    assert result["errors"] == {"base": "invalid_auth"}

    client.fail = None
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_ACCESS_TOKEN: "new-token"})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert setup.data[CONF_ACCESS_TOKEN] == "new-token"


async def test_reauth_wrong_device(hass: HomeAssistant, setup, client: FakeClient) -> None:
    """A token that opens a different controller is refused."""
    result = await setup.start_reauth_flow(hass)
    client.info = client.info | {"yid": "OTHER"}
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_ACCESS_TOKEN: "new-token"})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "wrong_device"
    assert setup.data[CONF_ACCESS_TOKEN] == TOKEN


async def test_reconfigure(hass: HomeAssistant, setup, client: FakeClient) -> None:
    """A new address is checked against the same controller and saved."""
    result = await setup.start_reconfigure_flow(hass)
    assert result["step_id"] == "reconfigure"

    client.fail = NetworkException("nothing there")
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_HOST: "192.0.2.99"})
    assert result["errors"] == {"base": "cannot_connect"}

    client.fail = None
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_HOST: "192.0.2.20"})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert setup.data[CONF_HOST] == "192.0.2.20"


async def test_reconfigure_wrong_device(hass: HomeAssistant, setup, client: FakeClient) -> None:
    """A different controller at the new address is refused, so its zones can't take over this one's entities."""
    result = await setup.start_reconfigure_flow(hass)
    client.info = client.info | {"yid": "OTHER"}
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_HOST: "192.0.2.20"})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "wrong_device"
    assert setup.data[CONF_HOST] == HOST
