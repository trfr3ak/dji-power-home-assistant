"""Constants for the DJI Power Station integration."""

from __future__ import annotations

from datetime import timedelta

DOMAIN = "dji_power"

CONF_USER_TOKEN = "user_token"
CONF_DEVICE_SN = "device_sn"
CONF_DEVICE_NAME = "device_name"
CONF_LOCALE = "locale"
CONF_API_URL = "api_url"

DEFAULT_API_URL = "https://home-api-vg.djigate.com"
DEFAULT_LOCALE = "en_US"
DEFAULT_DEVICE_NAME = "DJI Power"

# Die Powerstation liegt im "/dy/"-Namespace und sendet auf forward/dy/...
MQTT_PROPERTY_TOPIC = "forward/dy/thing/product/{sn}/property"
MQTT_EVENTS_TOPIC = "forward/dy/thing/product/{sn}/events"

# REST
PATH_MQTT_TOKEN = "/app/api/v1/users/auth/token"
PATH_SETTINGS = "/dy/app/api/v1/devices/{sn}/settings"

# Coordinator pollt nur die langsamen REST-Settings; Live-Werte kommen per MQTT-Push.
UPDATE_INTERVAL = timedelta(minutes=30)
MQTT_CREDENTIAL_LIFETIME = timedelta(hours=4)
MQTT_CREDENTIAL_REFRESH_MARGIN = timedelta(minutes=15)

# Wenn länger als das keine OSD-Nachricht kam, gilt das Gerät als offline.
OFFLINE_AFTER = timedelta(minutes=3)
