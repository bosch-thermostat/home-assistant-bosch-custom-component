"""last_reset of recording sensors (issue #606).

Home Assistant raises when an entity sets last_reset with a state_class other
than total. The temperature recording sensors are turned into measurements in
sensor/base.py, so they must not report one, or HA refuses to add them.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest
from homeassistant.components.sensor import SensorStateClass
from homeassistant.util import dt as dt_util

from custom_components.bosch.const import VALUE
from custom_components.bosch.sensor.recording import RecordingSensor

UTC = dt_util.UTC
NOW = datetime(2026, 12, 10, 14, 25, tzinfo=UTC)
LAST_HOUR = datetime(2026, 12, 10, 13, tzinfo=UTC)


@pytest.fixture(autouse=True)
def clock(monkeypatch: pytest.MonkeyPatch) -> None:
    """Freeze dt_util.now at NOW."""
    monkeypatch.setattr(dt_util, "now", lambda time_zone=None: NOW)


def _sensor(state_class: SensorStateClass) -> RecordingSensor:
    sensor = RecordingSensor.__new__(RecordingSensor)
    sensor._new_stats_api = False
    sensor._stale_logged = False
    sensor._attr_uri = "uri"
    sensor._attr_state_class = state_class
    sensor.entity_id = "sensor.recording"
    rows = [
        {"d": LAST_HOUR - timedelta(hours=1), VALUE: 1.0},
        {"d": LAST_HOUR, VALUE: 2.5},
    ]
    sensor._bosch_object = SimpleNamespace(get_property=lambda uri: {VALUE: rows})
    return sensor


def test_measurement_has_no_last_reset() -> None:
    """A temperature recording sensor is added without a ValueError."""
    sensor = _sensor(SensorStateClass.MEASUREMENT)

    assert sensor.last_reset is None
    assert sensor.state_attributes is None


def test_total_keeps_the_hour_of_its_row() -> None:
    """Energy recording sensors still name the hour their value covers."""
    sensor = _sensor(SensorStateClass.TOTAL)

    assert sensor.last_reset == LAST_HOUR
    assert sensor.state_attributes == {"last_reset": LAST_HOUR.isoformat()}
