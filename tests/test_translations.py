"""Names, icons and text: every entity's name and icon resolve, the English names stay, no URLs in translations,
and the minimum Home Assistant version is the same in every place that states it."""

import json
from pathlib import Path
import re

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
import yaml

ROOT = Path(__file__).resolve().parents[1]
INTEGRATION = ROOT / "custom_components" / "yardian_local"
TRANSLATIONS = json.loads((INTEGRATION / "translations" / "en.json").read_text())
ICONS = json.loads((INTEGRATION / "icons.json").read_text())

# The English names users see. Changing one renames entities for everyone, so it's a deliberate change here too.
NAMES = {
    "binary_sensor": {"watering": "Watering", "standby": "Standby"},
    "button": {"stop_all": "Stop all"},
    "number": {"flow": "Flow rate", "zone_run_time": "{zone_name} run time", "zone_flow": "{zone_name} flow rate"},
    "sensor": {
        "active_zone": "Active zone",
        "last_watering": "Last watering",
        "rain_delay": "Rain delay",
        "water_total": "Water used",
        "zone_water": "{zone_name} water used",
    },
}
# Entities whose icon comes from their device class instead of icons.json.
ICON_FROM_DEVICE_CLASS = {("binary_sensor", "standby"), ("sensor", "rain_delay")}


def _strings(node):
    if isinstance(node, dict):
        for value in node.values():
            yield from _strings(value)
    elif isinstance(node, str):
        yield node


def test_english_names_unchanged() -> None:
    found = {
        platform: {key: value["name"] for key, value in entries.items() if "name" in value}
        for platform, entries in TRANSLATIONS["entity"].items()
    }
    assert found == NAMES


async def test_every_entity_resolves(hass: HomeAssistant, setup) -> None:
    """Every entity has a translation key with a name (zone switches are named after the zone) and an icon."""
    entries = er.async_entries_for_config_entry(er.async_get(hass), setup.entry_id)
    assert entries
    for entry in entries:
        key = entry.translation_key
        assert key, entry.entity_id
        if entry.domain != "switch":
            assert key in TRANSLATIONS["entity"][entry.domain], entry.entity_id
        if (entry.domain, key) not in ICON_FROM_DEVICE_CLASS:
            assert "default" in ICONS["entity"][entry.domain][key], entry.entity_id


def test_no_urls_in_translations() -> None:
    """hassfest rejects URLs in translation strings; links go in through description_placeholders."""
    assert [text for text in _strings(TRANSLATIONS) if re.search(r"https?://|www\.", text)] == []


def test_every_field_is_described() -> None:
    for step, form in TRANSLATIONS["config"]["step"].items():
        assert set(form.get("data", {})) == set(form.get("data_description", {})), step


def test_minimum_home_assistant_agrees() -> None:
    """hacs.json, the README and Installation "Needs" lines, the blueprint and CONTRIBUTING.md name one version."""
    minimum = json.loads((ROOT / "hacs.json").read_text())["homeassistant"]
    short = minimum.removesuffix(".0")
    blueprint = (ROOT / "blueprints/automation/yardian/yardian_lawn_schedule.yaml").read_text()
    blueprint = blueprint.replace("!input", "")
    assert yaml.safe_load(blueprint)["blueprint"]["homeassistant"]["min_version"] == minimum
    for page in ("README.md", "docs/Installation.md"):
        assert f"**Needs:** Home Assistant {short} or newer" in (ROOT / page).read_text(), page
    contributing = (ROOT / "CONTRIBUTING.md").read_text()
    marketplace = contributing.split("### The Marketplace", 1)[1].split("\n## ", 1)[0].split("\n### ", 1)[0]
    assert f"`{minimum}`" in marketplace


def test_every_docs_page_linked_from_readme() -> None:
    readme = (ROOT / "README.md").read_text()
    for page in sorted((ROOT / "docs").glob("*.md")):
        assert f"](docs/{page.name})" in readme, page.name
        assert page.read_text().startswith("# "), page.name
