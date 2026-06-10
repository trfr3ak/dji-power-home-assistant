"""Data update coordinator for the DJI Power Station."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from datetime import UTC, datetime
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import (
    DjiMqttCredentials,
    DjiPowerApiClient,
    DjiPowerApiError,
    DjiPowerAuthError,
)
from .const import (
    MQTT_CREDENTIAL_LIFETIME,
    MQTT_CREDENTIAL_REFRESH_MARGIN,
    MQTT_EVENTS_TOPIC,
    MQTT_PROPERTY_TOPIC,
    OFFLINE_AFTER,
    UPDATE_INTERVAL,
)
from .mqtt import DjiPowerMqttClient

_LOGGER = logging.getLogger(__name__)


@dataclass(slots=True)
class PowerSnapshot:
    """Best-effort picture of the power station state."""

    battery_pct: float | None = None
    input_power: int | None = None
    output_power: int | None = None
    temperature: float | None = None
    remain_time: int | None = None
    charge_type: int | None = None
    mission_status: int | None = None
    problem: bool = False
    # LED-Leuchte (aus device_state)
    light_state: int | None = None
    light_brightness: int | None = None
    # aus REST-Settings
    capacity_wh: int | None = None
    firmware: str | None = None
    country: str | None = None
    # Meta
    interfaces: list[dict[str, Any]] = field(default_factory=list)
    last_osd: datetime | None = None
    last_updated: datetime | None = None


def _scale_pct(value: Any) -> float | None:
    try:
        return round(float(value) / 100.0, 1)
    except (TypeError, ValueError):
        return None


def _to_int(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


class DjiPowerCoordinator(DataUpdateCoordinator[PowerSnapshot]):
    """Coordinate REST settings polling and live MQTT push."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, api: DjiPowerApiClient) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name="DJI Power Station",
            update_interval=UPDATE_INTERVAL,
        )
        self.entry = entry
        self.api = api
        self.device_sn = api.device_sn
        self._mqtt = DjiPowerMqttClient(hass.loop, self._handle_mqtt_message)
        self._creds: DjiMqttCredentials | None = None
        self._creds_fetched: datetime | None = None

    @property
    def subscription_topics(self) -> list[str]:
        return [
            MQTT_PROPERTY_TOPIC.format(sn=self.device_sn),
            MQTT_EVENTS_TOPIC.format(sn=self.device_sn),
        ]

    @property
    def available(self) -> bool:
        """Online = vor Kurzem eine OSD-Nachricht empfangen."""
        snap = self.data
        if snap is None or snap.last_osd is None:
            return False
        return datetime.now(UTC) - snap.last_osd < OFFLINE_AFTER

    async def _async_update_data(self) -> PowerSnapshot:
        await self._async_ensure_mqtt()
        snapshot = deepcopy(self.data) if self.data else PowerSnapshot()
        try:
            settings = await self.api.async_get_settings()
        except DjiPowerAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except DjiPowerApiError as err:
            _LOGGER.warning("DJI Power settings refresh failed: %s", err)
            return snapshot

        base = (settings.get("base_info") or {}).get("data") or {}
        if (cap := _to_int(base.get("capacity"))) is not None:
            snapshot.capacity_wh = cap
        if base.get("firm_ver"):
            snapshot.firmware = base.get("firm_ver")
        if base.get("country"):
            snapshot.country = base.get("country")
        snapshot.last_updated = datetime.now(UTC)
        return snapshot

    async def _async_ensure_mqtt(self) -> None:
        now = datetime.now(UTC)
        needs_refresh = self._creds is None or (
            self._creds_fetched is not None
            and self._creds_fetched
            <= now - MQTT_CREDENTIAL_LIFETIME + MQTT_CREDENTIAL_REFRESH_MARGIN
        )
        if needs_refresh:
            try:
                self._creds = await self.api.async_get_mqtt_credentials()
                self._creds_fetched = now
            except DjiPowerAuthError as err:
                raise ConfigEntryAuthFailed(str(err)) from err
            except DjiPowerApiError as err:
                raise UpdateFailed(f"Failed to obtain MQTT credentials: {err}") from err

        try:
            await self._mqtt.async_connect(self._creds, self.subscription_topics)
        except (TimeoutError, OSError) as err:
            raise UpdateFailed(f"MQTT connection failed: {err}") from err

    async def async_shutdown(self) -> None:
        await self._mqtt.async_disconnect()
        await super().async_shutdown()

    def _handle_mqtt_message(self, topic: str, payload: Any) -> None:
        if not isinstance(payload, dict):
            return
        snapshot = deepcopy(self.data) if self.data else PowerSnapshot()
        host = (payload.get("data") or {}).get("host") or {}

        if topic.endswith("/events"):
            lst = (payload.get("data") or {}).get("list") or []
            snapshot.problem = bool(lst)
            snapshot.last_updated = datetime.now(UTC)
            self.async_set_updated_data(snapshot)
            return

        method = payload.get("method")

        # LED-Status kommt als 'device_state' (nur bei Änderung)
        if method == "device_state":
            light = (host.get("light") or {}).get("data") or {}
            if light:
                snapshot.light_state = _to_int(light.get("state"))
                snapshot.light_brightness = _to_int(light.get("pwm_v"))
                snapshot.last_updated = datetime.now(UTC)
                self.async_set_updated_data(snapshot)
            return

        if method != "device_osd" or not host:
            return

        battery = host.get("battery") or {}
        power = host.get("power_info") or {}
        mission = host.get("mission") or {}

        snapshot.battery_pct = _scale_pct(battery.get("charge_pct"))
        snapshot.temperature = _scale_pct(battery.get("temp"))
        snapshot.remain_time = _to_int(battery.get("remain_time"))
        snapshot.charge_type = _to_int(battery.get("charge_type"))
        snapshot.input_power = _to_int(power.get("input"))
        snapshot.output_power = _to_int(power.get("output"))
        snapshot.mission_status = _to_int(mission.get("mission_status"))
        if isinstance(power.get("interfaces"), list):
            snapshot.interfaces = power["interfaces"]
        snapshot.last_osd = datetime.now(UTC)
        snapshot.last_updated = datetime.now(UTC)
        self.async_set_updated_data(snapshot)
