"""Sensor platform for the DJI Power Station."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfEnergy,
    UnitOfPower,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import DjiPowerCoordinator, PowerSnapshot
from .entity import DjiPowerEntity


@dataclass(frozen=True, kw_only=True)
class DjiPowerSensorDescription(SensorEntityDescription):
    """Sensor description with a value extractor."""

    value_fn: Callable[[PowerSnapshot], Any]
    attr_fn: Callable[[PowerSnapshot], dict[str, Any]] | None = None


SENSORS: tuple[DjiPowerSensorDescription, ...] = (
    DjiPowerSensorDescription(
        key="battery",
        name="Battery",
        device_class=SensorDeviceClass.BATTERY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda s: s.battery_pct,
    ),
    DjiPowerSensorDescription(
        key="output_power",
        name="Output power",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda s: s.output_power,
        attr_fn=lambda s: {"interfaces": s.interfaces} if s.interfaces else {},
    ),
    DjiPowerSensorDescription(
        key="input_power",
        name="Input power",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda s: s.input_power,
    ),
    DjiPowerSensorDescription(
        key="temperature",
        name="Temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda s: s.temperature,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    DjiPowerSensorDescription(
        key="remain_time",
        name="Remaining time",
        native_unit_of_measurement=UnitOfTime.MINUTES,
        device_class=SensorDeviceClass.DURATION,
        value_fn=lambda s: s.remain_time,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    DjiPowerSensorDescription(
        key="capacity",
        name="Capacity",
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY_STORAGE,
        value_fn=lambda s: s.capacity_wh,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    DjiPowerSensorDescription(
        key="firmware",
        name="Firmware",
        value_fn=lambda s: s.firmware,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    DjiPowerSensorDescription(
        key="light_brightness",
        name="Light brightness",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda s: s.light_brightness,
        icon="mdi:lightbulb-on",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    DjiPowerSensorDescription(
        key="light_state",
        name="Light mode",
        value_fn=lambda s: s.light_state,
        icon="mdi:lightbulb",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up DJI Power sensors."""
    coordinator: DjiPowerCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(DjiPowerSensor(coordinator, desc) for desc in SENSORS)


class DjiPowerSensor(DjiPowerEntity, SensorEntity):
    """A single DJI Power sensor."""

    entity_description: DjiPowerSensorDescription

    def __init__(
        self, coordinator: DjiPowerCoordinator, description: DjiPowerSensorDescription
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.device_sn}_{description.key}"

    @property
    def native_value(self) -> Any:
        if self.coordinator.data is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.entity_description.attr_fn and self.coordinator.data is not None:
            return self.entity_description.attr_fn(self.coordinator.data) or None
        return None
