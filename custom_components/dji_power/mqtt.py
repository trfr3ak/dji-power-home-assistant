"""MQTT session handling for the DJI Power Station (DJI cloud broker)."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
import json
import logging
import ssl
from typing import Any

import paho.mqtt.client as mqtt

from .client import DjiMqttCredentials

_LOGGER = logging.getLogger(__name__)

MessageCallback = Callable[[str, Any], None]


class DjiPowerMqttClient:
    """Manage a TLS MQTT session against DJI's cloud broker."""

    def __init__(
        self,
        loop: asyncio.AbstractEventLoop,
        on_message: MessageCallback,
    ) -> None:
        self._loop = loop
        self._on_message = on_message
        self._client: mqtt.Client | None = None
        self._connected = asyncio.Event()
        self._current: tuple[str, int, str, str, str] | None = None
        self._subscriptions: tuple[str, ...] = ()

    async def async_connect(
        self,
        credentials: DjiMqttCredentials,
        subscriptions: list[str],
    ) -> None:
        """Connect or reconnect if broker credentials changed."""
        new = (
            credentials.domain,
            credentials.port,
            credentials.client_id,
            credentials.username,
            credentials.password,
        )
        if (
            self._client is not None
            and self._current == new
            and self._subscriptions == tuple(subscriptions)
            and self._connected.is_set()
        ):
            return

        await self.async_disconnect()

        client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id=credentials.client_id,
            protocol=mqtt.MQTTv311,
        )
        client.enable_logger(_LOGGER)
        client.username_pw_set(credentials.username, credentials.password)
        client.tls_set_context(ssl.create_default_context())
        client.on_connect = self._on_connect
        client.on_disconnect = self._on_disconnect
        client.on_message = self._on_paho_message

        self._client = client
        self._connected.clear()
        self._subscriptions = tuple(subscriptions)
        self._current = new

        client.connect_async(credentials.domain, credentials.port, keepalive=60)
        client.loop_start()

        await asyncio.wait_for(self._connected.wait(), timeout=30)

    async def async_disconnect(self) -> None:
        if self._client is None:
            return
        client = self._client
        self._client = None
        self._connected.clear()
        self._current = None
        self._subscriptions = ()
        await self._loop.run_in_executor(None, client.disconnect)
        await self._loop.run_in_executor(None, client.loop_stop)

    def _on_connect(self, client, _userdata, _flags, reason_code, _properties=None) -> None:
        is_failure = getattr(reason_code, "is_failure", None)
        if is_failure is None:
            is_failure = str(reason_code) not in {"Success", "0"}
        if is_failure:
            _LOGGER.error("DJI Power MQTT connect failed: %s", reason_code)
            return
        _LOGGER.debug("DJI Power MQTT connected")
        for topic in self._subscriptions:
            client.subscribe(topic, qos=0)
        self._loop.call_soon_threadsafe(self._connected.set)

    def _on_disconnect(self, _client, _userdata, _flags, reason_code, _properties=None) -> None:
        _LOGGER.debug("DJI Power MQTT disconnected: %s", reason_code)
        self._loop.call_soon_threadsafe(self._connected.clear)

    def _on_paho_message(self, _client, _userdata, message) -> None:
        raw = message.payload.decode("utf-8", errors="ignore")
        try:
            payload: Any = json.loads(raw)
        except json.JSONDecodeError:
            payload = raw
        self._loop.call_soon_threadsafe(self._on_message, message.topic, payload)
