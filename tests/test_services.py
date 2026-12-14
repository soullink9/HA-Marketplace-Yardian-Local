"""yardian_local.notify: only ever calls notify actions, and a missing or failing phone never stops anything."""

from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
from homeassistant.setup import async_setup_component
import pytest

from custom_components.yardian_local.const import DOMAIN
from custom_components.yardian_local.services import notify_action_name


async def test_actions_exist_without_a_controller(hass: HomeAssistant) -> None:
    """Both actions are registered when the integration loads, before any controller is set up."""
    assert await async_setup_component(hass, DOMAIN, {})
    assert hass.services.has_service(DOMAIN, "notify")
    assert hass.services.has_service(DOMAIN, "start_irrigation")


async def test_notify(hass: HomeAssistant, setup) -> None:
    """Valid targets get the message, in order, past invalid, missing and failing ones; nothing else is called."""
    received, other = [], []

    async def record(call: ServiceCall) -> None:
        received.append((call.service, dict(call.data)))

    async def broken(call: ServiceCall) -> None:
        raise HomeAssistantError("phone gone")

    async def must_not_run(call: ServiceCall) -> None:
        other.append(call)

    hass.services.async_register("notify", "family", record)
    hass.services.async_register("notify", "mobile_app_pixel_9", record)
    hass.services.async_register("notify", "broken", broken)
    hass.services.async_register("script", "water_now", must_not_run)
    hass.services.async_register("shell_command", "family", must_not_run)

    targets = [
        "notify.family",
        "mobile_app_pixel_9",  # no domain: taken as notify.mobile_app_pixel_9
        "script.water_now",
        "shell_command.family",
        "homeassistant.restart",
        "notify.script.water_now",
        "notify.",
        "notify.missing",
        "notify.broken",
        "../notify.family",
    ]
    await hass.services.async_call(
        "yardian_local", "notify", {"targets": targets, "title": "T", "message": "M"}, blocking=True
    )
    assert not other
    assert received == [
        ("family", {"title": "T", "message": "M"}),
        ("mobile_app_pixel_9", {"title": "T", "message": "M"}),
    ]

    received.clear()
    await hass.services.async_call(
        "yardian_local", "notify", {"targets": "NOTIFY.Family", "message": "M"}, blocking=True
    )
    assert received == [("family", {"title": None, "message": "M"})]


@pytest.mark.parametrize("target", [{"domain": "script"}, None])
async def test_notify_target_not_text(hass: HomeAssistant, setup, target) -> None:
    """A target that isn't text is refused by the schema."""
    with pytest.raises(Exception):  # noqa: B017 - the schema's own Invalid type
        await hass.services.async_call("yardian_local", "notify", {"targets": [target], "message": "M"}, blocking=True)


@pytest.mark.parametrize(
    ("target", "expected"),
    [
        ("notify.family", "family"),
        ("family", "family"),
        (" notify.Family ", "family"),
        ("script.x", None),
        ("notify.a.b", None),
        ("notify.", None),
        ("", None),
        ("notify.fam ily", None),
        ("light.kitchen", None),
        ("notify.x;y", None),
    ],
)
def test_notify_action_name(target, expected) -> None:
    """Only notify.<name> or a bare <name> is a target."""
    assert notify_action_name(target) == expected
