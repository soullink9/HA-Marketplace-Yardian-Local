"""Static checks for the watering blueprint, the mistakes that are easy to make when editing it by hand.

- an input that is defined but never used, or used but never defined
- the trigger's start-time calculation drifting from the copy in the "start_ts" variable
- a Jinja template that doesn't parse
- an action other than the ones this blueprint is meant to call
"""

from pathlib import Path

import jinja2
import pytest
import yaml

BLUEPRINT = Path(__file__).resolve().parents[1] / "blueprints/automation/yardian/yardian_lawn_schedule.yaml"
ALLOWED_ACTIONS = {"button.press", "weather.get_forecasts", "yardian_local.start_irrigation", "yardian_local.notify"}


class _Input:
    """Placeholder for a !input tag."""

    def __init__(self, name: str) -> None:
        self.name = name


class _Loader(yaml.SafeLoader):
    """SafeLoader plus Home Assistant's !input tag."""


_Loader.add_constructor("!input", lambda loader, node: _Input(loader.construct_scalar(node)))


def _walk(node, path=""):
    """Yield (path, value) for every scalar in the document."""
    if isinstance(node, dict):
        for key, value in node.items():
            yield from _walk(value, f"{path}.{key}")
    elif isinstance(node, list):
        for i, value in enumerate(node):
            yield from _walk(value, f"{path}[{i}]")
    else:
        yield path, node


@pytest.fixture(scope="module")
def doc() -> dict:
    return yaml.load(BLUEPRINT.read_text(), Loader=_Loader)  # noqa: S506 - SafeLoader with one extra tag


def _body(doc: dict) -> dict:
    return {key: value for key, value in doc.items() if key != "blueprint"}


def test_inputs_used_and_defined(doc: dict) -> None:
    defined = {name for section in doc["blueprint"]["input"].values() for name in section["input"]}
    used = {value.name for _, value in _walk(_body(doc)) if isinstance(value, _Input)}
    assert sorted(defined - used) == [], "defined but never used"
    assert sorted(used - defined) == [], "used but not defined"


def test_start_time_calculated_the_same_way_twice(doc: dict) -> None:
    trigger = next(t for t in doc["triggers"] if t.get("id") == "schedule")["value_template"]
    variable = next(a["variables"]["start_ts"] for a in doc["actions"] if "start_ts" in a.get("variables", {}))
    assert trigger.rsplit("\n", 1)[0] == variable.rsplit("\n", 1)[0]


def test_templates_parse_and_actions_allowed(doc: dict) -> None:
    env = jinja2.Environment(extensions=["jinja2.ext.loopcontrols", "jinja2.ext.do"])
    for path, value in _walk(_body(doc)):
        if isinstance(value, str) and ("{{" in value or "{%" in value):
            env.parse(value)  # raises TemplateSyntaxError, naming the template
        if path.endswith(".action") and isinstance(value, str):
            assert value in ALLOWED_ACTIONS, f"unexpected action {value} at {path}"


def test_source_url_on_github(doc: dict) -> None:
    url = doc["blueprint"]["source_url"]
    assert url.startswith("https://github.com/soullink9/HA-Marketplace-Yardian-Local/")
    assert url.endswith(BLUEPRINT.relative_to(BLUEPRINT.parents[3]).as_posix())
