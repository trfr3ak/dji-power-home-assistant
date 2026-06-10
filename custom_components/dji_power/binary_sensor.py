"""Binary sensor platform for the DJI Power Station."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import DjiPowerCoordinator, PowerSnapshot
from .entity import DjiPowerEntity


@dataclass(frozen=True, kw_only=True)
class DjiPowerBinaryDescription(BinarySensorEntityDescription):
    """Binary sensor with a value extractor."""

    value_fn: Callable[[PowerSnapshot], bool | None]


BINARY_SENSORS: tuple[DjiPowerBinaryDescription, ...] = (
    DjiPowerBinaryDescription(
        key="charging",
        name="Charging",
        device_class=BinarySensorDeviceClass.BATTERY_CHARGING,
        value_fn=lambda s: (s.input_power or 0) > 0,
    ),
    DjiPowerBinaryDescription(
        key="output_active",
        name="Output active",
        device_class=BinarySensorDeviceClass.POWER,
        value_fn=lambda s: (s.output_power or 0) > 0,
    ),
    DjiPowerBinaryDescription(
        key="problem",
        name="Problem",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=lambda s: s.problem,
    ),
    DjiPowerBinaryDescription(
        key="light_on",
        name="Light",
        device_class=BinarySensorDeviceClass.LIGHT,
        # Best-effort: Helligkeit > 0 gilt als an (off-State noch nicht sicher verifiziert)
        value_fn=lambda s: None if s.light_brightness is None else s.light_brightness > 0,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up DJI Power binary sensors."""
    coordinator: DjiPowerCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(DjiPowerBinarySensor(coordinator, desc) for desc in BINARY_SENSORS)


class DjiPowerBinarySensor(DjiPowerEntity, BinarySensorEntity):
    """A single DJI Power binary sensor."""

    entity_description: DjiPowerBinaryDescription

    def __init__(
        self, coordinator: DjiPowerCoordinator, description: DjiPowerBinaryDescription
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.device_sn}_{description.key}"

    @property
    def is_on(self) -> bool | None:
        if self.coordinator.data is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)
