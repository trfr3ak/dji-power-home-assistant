# DJI Power Station – Home Assistant Integration

Liest eine **DJI Power** Powerstation (getestet: DJI Power 1000) über die
DJI-Home-Cloud aus – Ladestand, Ein-/Ausgangsleistung, Temperatur u. a. –
und legt sie per Config-Flow als Gerät in Home Assistant an.

> **Read-only.** Diese Integration liest nur. Sie schaltet **nichts** an der
> Powerstation (keine Ausgänge, keine Modi). Steuerung ist technisch möglich,
> aber bewusst nicht enthalten.

## Funktionsweise

Wie bei der Romo-Integration: Der langlebige **Account-Token** (`US_…`) holt
kurzlebige MQTT-Zugangsdaten von DJI; die Integration abonniert dann den
Live-Telemetrie-Stream `forward/dy/thing/product/<SN>/property` (TLS) und
pollt zusätzlich die REST-Settings. Der Token wird automatisch erneuert.

```
Powerstation ⇄ DJI-Cloud-MQTT (TLS) ⇄ [diese Integration] ⇄ Home Assistant
```

## Entitäten

| Entität | Quelle |
|---|---|
| Battery (%) | `host.battery.charge_pct` ÷100 |
| Output power (W) | `host.power_info.output` |
| Input power (W) | `host.power_info.input` |
| Temperature (°C) | `host.battery.temp` ÷100 |
| Remaining time (min) | `host.battery.remain_time` |
| Capacity (Wh), Firmware | REST-Settings |
| Charging / Output active / Problem | abgeleitet |
| Light / Light brightness / Light mode | `device_state.host.light` |

> **Steuerung (Switches) nicht enthalten:** Die App→Gerät-Kommandos sind durch
> DJIs Anti-Tamper (AppGuard, blockt u. a. Frida) nicht abgreifbar. Die LED-
> und Port-Zustände werden daher nur **gelesen**, nicht geschaltet.

Die einzelnen Anschluss-Zustände (AC/DC/USB) liegen als Attribut an
*Output power* (`interfaces`).

## Installation

### Variante A – HACS (Custom Repository)
1. Diesen Ordner in ein eigenes GitHub-Repo legen.
2. HACS → ⋮ → *Custom repositories* → URL eintragen, Kategorie *Integration*.
3. „DJI Power Station" installieren, Home Assistant neu starten.

### Variante B – manuell
Den Ordner `custom_components/dji_power/` nach
`<HA-config>/custom_components/dji_power/` kopieren und HA neu starten.

## Einrichtung

**Einstellungen → Geräte & Dienste → Integration hinzufügen → „DJI Power Station"**

| Feld | Wert |
|---|---|
| DJI User-Token | der vollständige `US_…` (langlebig) |
| Seriennummer | SN der Powerstation, z. B. `AJ8XP1V11100RK` |
| Anzeigename | frei, z. B. „Powerstation" |
| Locale | `en_US` |
| API-URL | `https://home-api-vg.djigate.com` (Standard) |

> Wichtig: den **kompletten** Token kopieren (nicht abgeschnitten) – ein
> unvollständiger Token lässt REST teils funktionieren, aber der MQTT-Login
> scheitert leise (dann bleiben die Live-Werte „unbekannt").

## Token erneuern
Der Token bleibt gültig, solange du in der DJI-Home-App eingeloggt bist. Nach
einem Logout neu extrahieren (siehe `dji_extract_phone.py`) und in den
Integrations-Optionen aktualisieren bzw. die Integration neu hinzufügen.
