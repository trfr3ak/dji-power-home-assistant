"""Base entity for the DJI Power Station integration."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_DEVICE_NAME, DOMAIN
from .coordinator import DjiPowerCoordinator


class DjiPowerEntity(CoordinatorEntity[DjiPowerCoordinator]):
    """Base entity wiring the device info + availability."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: DjiPowerCoordinator) -> None:
        super().__init__(coordinator)
        sn = coordinator.device_sn
        name = (
            coordinator.entry.options.get(CONF_DEVICE_NAME)
            or coordinator.entry.data.get(CONF_DEVICE_NAME)
            or "DJI Power"
        )
        snap = coordinator.data
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, sn)},
            manufacturer="DJI",
            name=name,
            model="DJI Power",
            serial_number=sn,
            sw_version=getattr(snap, "firmware", None) if snap else None,
        )

    @property
    def available(self) -> bool:
        return super().available and self.coordinator.available
