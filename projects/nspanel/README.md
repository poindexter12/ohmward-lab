# NSPanel

Sonoff NSPanel running [NSPanel-Easy](https://github.com/edwardtfn/NSPanel-Easy) —
an upstream-package overlay device (like the Voice PE): the pinned upstream
package provides everything; our yaml sets identity, API key, and overrides.

- Config: `firmware/esphome/nspanel.yaml`
- Quirk: the device's OTA password IS the wifi password (NSPanel-Easy migration
  requirement) — don't "fix" it to the shared `ota_password`.
