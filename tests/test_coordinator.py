"""Saved water totals and last watering time: good files load, damaged ones are ignored, nothing becomes NaN."""

import math

from homeassistant.core import HomeAssistant
import pytest

from .conftest import FakeClient

CASES = [
    ("valid file", {"water": {"0": 12.5, "1": 3}, "last_start": "2026-11-20T06:00:00+00:00"}, {0: 12.5, 1: 3.0}, True),
    ("bare {zone: total} file", {"0": 4.0}, {0: 4.0}, False),
    ("NaN, infinity, negative", {"water": {"0": "nan", "1": "inf", "2": -3, "3": 1.0}}, {3: 1.0}, False),
    ("non-numeric total and zone", {"water": {"0": "lots", "x": 2, "4": None, "5": [1]}}, {}, False),
    ("negative zone", {"water": {"-1": 2}}, {}, False),
    ("water not a dict", {"water": [1, 2, 3]}, {}, False),
    ("file not a dict", [1, 2, 3], {}, False),
    ("bad last_start", {"water": {}, "last_start": "yesterday"}, {}, False),
    ("last_start not text", {"water": {}, "last_start": 12345}, {}, False),
    ("last_start in the future", {"water": {}, "last_start": "2999-01-01T06:00:00+00:00"}, {}, False),
    ("last_start without a time zone", {"water": {}, "last_start": "2026-11-20T06:00:00"}, {}, False),
]


@pytest.mark.parametrize(("saved", "water", "has_start"), [case[1:] for case in CASES], ids=[case[0] for case in CASES])
async def test_saved_data(
    hass: HomeAssistant, entry, client: FakeClient, hass_storage, saved, water, has_start
) -> None:
    """Each saved file loads as the totals that make sense, and setup never fails on it."""
    key = f"yardian_local.{entry.entry_id}.water"
    hass_storage[key] = {"version": 1, "minor_version": 1, "key": key, "data": saved}
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    coordinator = entry.runtime_data
    assert coordinator.water == water
    assert (coordinator.last_start is not None) == has_start
    assert all(math.isfinite(total) and total >= 0 for total in coordinator.water.values())
    await hass.config_entries.async_unload(entry.entry_id)


async def test_no_saved_file(hass: HomeAssistant, setup) -> None:
    """A first start has no totals and no last watering."""
    assert setup.runtime_data.water == {}
    assert setup.runtime_data.last_start is None
