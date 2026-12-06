"""Current-price sensors, one per price type."""

from __future__ import annotations

from datetime import datetime

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_utc_time_change
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from . import GroupeEConfigEntry, GroupeECoordinator
from .api import PRICE_TYPES, price_at
from .const import DOMAIN


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GroupeEConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities(GroupeEPriceSensor(entry.runtime_data, t) for t in PRICE_TYPES)


class GroupeEPriceSensor(CoordinatorEntity[GroupeECoordinator], SensorEntity):
    """Price of the current 15-min slot; full forecast in the `prices` attribute."""

    _attr_has_entity_name = True
    _attr_native_unit_of_measurement = "CHF/kWh"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 4
    # The forecast is ~10 KB; keep it out of the recorder database.
    _unrecorded_attributes = frozenset({"prices"})

    def __init__(self, coordinator: GroupeECoordinator, price_type: str) -> None:
        super().__init__(coordinator)
        self._price_type = price_type
        entry_id = coordinator.config_entry.entry_id
        self._attr_translation_key = price_type.replace("-", "_")
        self._attr_unique_id = f"{entry_id}_{self._attr_translation_key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            name=f"Groupe E {coordinator.tariff.upper()}",
            manufacturer="Groupe E",
            entry_type=DeviceEntryType.SERVICE,
        )

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        # Slots change every quarter hour; data only changes hourly.
        self.async_on_remove(
            async_track_utc_time_change(
                self.hass, self._on_quarter, minute=[0, 15, 30, 45], second=0
            )
        )

    @callback
    def _on_quarter(self, _now: datetime) -> None:
        self.async_write_ha_state()

    @property
    def native_value(self) -> float | None:
        return price_at(self.coordinator.data, self._price_type, dt_util.utcnow())

    @property
    def available(self) -> bool:
        # feed-in has no data yet: unavailable rather than a fake 0.
        return super().available and self.native_value is not None

    @property
    def extra_state_attributes(self) -> dict:
        # Local time, so templates can compare with now().isoformat() as strings.
        local = lambda d: dt_util.as_local(d).isoformat()  # noqa: E731
        return {
            "prices": [
                {"start": local(s["start"]), "end": local(s["end"]), "value": s[self._price_type]}
                for s in self.coordinator.data
                if self._price_type in s
            ]
        }
