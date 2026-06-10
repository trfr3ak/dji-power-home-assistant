"""REST client for the DJI Power Station integration."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import aiohttp

from .const import DEFAULT_API_URL, DEFAULT_LOCALE, PATH_MQTT_TOKEN, PATH_SETTINGS


class DjiPowerApiError(Exception):
    """Generic API error."""


class DjiPowerAuthError(DjiPowerApiError):
    """Authentication failed (token invalid/expired)."""


@dataclass(slots=True)
class DjiMqttCredentials:
    """Short-lived MQTT credentials returned by the DJI cloud."""

    domain: str
    port: int
    client_id: str
    username: str
    password: str
    expire: int


class DjiPowerApiClient:
    """Thin async wrapper around the DJI Home REST API for power stations."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        token: str,
        device_sn: str,
        *,
        api_url: str = DEFAULT_API_URL,
        locale: str = DEFAULT_LOCALE,
    ) -> None:
        self._session = session
        self._token = token
        self._sn = device_sn
        self._api_url = api_url.rstrip("/")
        self._locale = locale

    @property
    def device_sn(self) -> str:
        return self._sn

    def _headers(self) -> dict[str, str]:
        return {"x-member-token": self._token, "X-DJI-locale": self._locale}

    async def _get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        url = f"{self._api_url}{path}"
        try:
            async with self._session.get(
                url, headers=self._headers(), params=params, timeout=aiohttp.ClientTimeout(total=30)
            ) as resp:
                if resp.status in (401, 403):
                    raise DjiPowerAuthError(f"HTTP {resp.status} for {path}")
                text = await resp.text()
                if resp.status == 404:
                    raise DjiPowerApiError(f"HTTP 404 for {path}: {text[:120]}")
                try:
                    data = await resp.json(content_type=None)
                except Exception as err:  # noqa: BLE001
                    raise DjiPowerApiError(f"Non-JSON response for {path}: {text[:120]}") from err
        except aiohttp.ClientError as err:
            raise DjiPowerApiError(f"Request to {path} failed: {err}") from err

        result = data.get("result", {})
        code = result.get("code")
        if code in (121010, 100401) or (isinstance(code, int) and code in (401, 403)):
            raise DjiPowerAuthError(result.get("message", "Authentication failed"))
        if code not in (0, None):
            raise DjiPowerApiError(f"{path}: code={code} {result.get('message')}")
        return data.get("data", {}) if "data" in data else data

    async def async_get_mqtt_credentials(self) -> DjiMqttCredentials:
        data = await self._get(PATH_MQTT_TOKEN, params={"reason": "mqtt"})
        return DjiMqttCredentials(
            domain=data["mqtt_domain"],
            port=int(data["mqtt_port"]),
            client_id=data["client_id"],
            username=data["user_uuid"],
            password=data["user_token"],
            expire=int(data.get("expire", 14400)),
        )

    async def async_get_settings(self) -> dict[str, Any]:
        return await self._get(PATH_SETTINGS.format(sn=self._sn))
