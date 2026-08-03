# Fingerprint

Generic ESP32 + Grow fingerprint reader build. The family package
`firmware/esphome/fingerprint.yaml` carries the full firmware (UART, sensors,
aura-LED feedback, HA events, HA-driven enrollment services); each unit yaml
is a thin overlay (name, API key, wifi net details, `event_prefix` for its
`esphome.<prefix>_*` HA events).

| Device name | Location | Config |
|-------------|----------|--------|
| `garage-door-fingerprint` | Garage door | `firmware/esphome/garage-door-fingerprint.yaml` |

Adding a unit: copy a unit yaml, change `devicename`/`friendly_name`/
`event_prefix`/key secret, add a root wrapper picking its wifi zone, add the
`<device>__encryption-key` secret on thomas.
