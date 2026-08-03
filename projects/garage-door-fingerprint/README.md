# Garage Door Fingerprint

ESP32 + Grow fingerprint reader guarding the garage door. Scan/enroll events
fire `esphome.garage_door_*` events into Home Assistant; enrollment is driven
from HA via API services. GPIO19 switch is reserved for direct door control.

- Config: `firmware/esphome/garage-door-fingerprint.yaml` (consumes common base + diagnostics)
- Garage wifi zone, static IP 192.168.30.153
