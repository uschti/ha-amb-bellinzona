"""Sensors for the AMB Bellinzona dynamic tariff."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from amb_bellinzona import Tariff, TariffSchedule

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorEntityDescription
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .coordinator import AMBBellinzonaConfigEntry, AMBBellinzonaCoordinator
from .entity import AMBBellinzonaEntity

# Coordinator-driven: no parallel update limit needed.
PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class AMBBellinzonaSensorEntityDescription(SensorEntityDescription):
    """Sensor description with a value computed from the schedule at a given time."""

    value_fn: Callable[[TariffSchedule, datetime], str | datetime | None]
    attributes_fn: Callable[[TariffSchedule], dict[str, Any]] | None = None


def _next_change(schedule: TariffSchedule, now: datetime) -> datetime | None:
    change = schedule.next_change(now)
    return change.start if change else None


def _periods(schedule: TariffSchedule) -> dict[str, Any]:
    """Return the periods from today on, for dashboard charts (not recorded)."""
    today = dt_util.start_of_local_day()
    return {
        "periods": [
            {
                "start": dt_util.as_local(period.start).isoformat(),
                "end": dt_util.as_local(period.end).isoformat(),
                "tariff": period.tariff.value,
            }
            for period in schedule.periods()
            if period.end > today
        ]
    }


SENSORS: tuple[AMBBellinzonaSensorEntityDescription, ...] = (
    AMBBellinzonaSensorEntityDescription(
        key="tariff",
        translation_key="tariff",
        device_class=SensorDeviceClass.ENUM,
        options=[tariff.value for tariff in Tariff],
        value_fn=lambda schedule, now: schedule.tariff_at(now),
        attributes_fn=_periods,
    ),
    AMBBellinzonaSensorEntityDescription(
        key="next_change",
        translation_key="next_change",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=_next_change,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AMBBellinzonaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors."""
    async_add_entities(AMBBellinzonaSensor(entry.runtime_data, description) for description in SENSORS)


class AMBBellinzonaSensor(AMBBellinzonaEntity, SensorEntity):
    """A sensor derived from the tariff schedule and the current time."""

    entity_description: AMBBellinzonaSensorEntityDescription
    # The schedule is for the frontend only; recording it would bloat the database.
    _unrecorded_attributes = frozenset({"periods"})

    def __init__(self, coordinator: AMBBellinzonaCoordinator, description: AMBBellinzonaSensorEntityDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> str | datetime | None:
        """Compute the value for the current instant."""
        return self.entity_description.value_fn(self.coordinator.data, dt_util.utcnow())

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Expose the schedule for charts, if this sensor has one."""
        if (attributes_fn := self.entity_description.attributes_fn) is None:
            return None
        return attributes_fn(self.coordinator.data)
