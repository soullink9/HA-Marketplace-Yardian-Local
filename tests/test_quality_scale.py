"""quality_scale.yaml: every rule up to the tier manifest.json claims is done or exempt, and each exemption says why.

hassfest checks this file only for Home Assistant Core integrations, so this test does it here. The rule lists are
the developer docs' (docs/core/integration-quality-scale/_includes/tiers.json in home-assistant/developers.home-assistant,
read 2026-12-14): when Home Assistant adds a rule, add it here and to quality_scale.yaml.
"""

import json
from pathlib import Path

import yaml

INTEGRATION = Path(__file__).resolve().parents[1] / "custom_components" / "yardian_local"

TIERS = {
    "bronze": [
        "action-setup",
        "appropriate-polling",
        "brands",
        "common-modules",
        "config-flow-test-coverage",
        "config-flow",
        "dependency-transparency",
        "docs-actions",
        "docs-triggers",
        "docs-conditions",
        "docs-high-level-description",
        "docs-installation-instructions",
        "docs-removal-instructions",
        "entity-event-setup",
        "entity-unique-id",
        "has-entity-name",
        "runtime-data",
        "test-before-configure",
        "test-before-setup",
        "unique-config-entry",
    ],
    "silver": [
        "action-exceptions",
        "config-entry-unloading",
        "docs-configuration-parameters",
        "docs-installation-parameters",
        "entity-unavailable",
        "integration-owner",
        "log-when-unavailable",
        "parallel-updates",
        "reauthentication-flow",
        "test-coverage",
    ],
    "gold": [
        "devices",
        "diagnostics",
        "discovery-update-info",
        "discovery",
        "docs-data-update",
        "docs-examples",
        "docs-known-limitations",
        "docs-supported-devices",
        "docs-supported-functions",
        "docs-troubleshooting",
        "docs-use-cases",
        "dynamic-devices",
        "entity-category",
        "entity-device-class",
        "entity-disabled-by-default",
        "entity-translations",
        "exception-translations",
        "icon-translations",
        "reconfiguration-flow",
        "repair-issues",
        "stale-devices",
    ],
    "platinum": ["async-dependency", "inject-websession", "strict-typing"],
}


def test_every_rule_is_met() -> None:
    """Each rule of the claimed tier and the ones below it is done or exempt; an exemption always gives its reason."""
    claimed = json.loads((INTEGRATION / "manifest.json").read_text())["quality_scale"]
    tiers = list(TIERS)
    required = [rule for tier in tiers[: tiers.index(claimed) + 1] for rule in TIERS[tier]]
    rules = yaml.safe_load((INTEGRATION / "quality_scale.yaml").read_text())["rules"]

    assert sorted(rules) == sorted(rule for tier in TIERS.values() for rule in tier), "unknown or missing rules"
    for rule in required:
        value = rules[rule]
        status = value["status"] if isinstance(value, dict) else value
        assert status in {"done", "exempt"}, rule
        if status == "exempt":
            assert isinstance(value, dict) and value.get("comment"), f"{rule}: an exemption needs a reason"
