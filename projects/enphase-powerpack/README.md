# Enphase IQ PowerPack 1500 → Home Assistant

Local, cloud-free monitoring for the **Enphase IQ PowerPack 1500** portable power station,
via a small ESP32 that bridges the unit's Bluetooth telemetry into Home Assistant over ESPHome.

The PowerPack has no local WiFi API (it only talks outbound to Enphase's cloud/cellular), but it
**streams its full state as plaintext JSON over a BLE notify characteristic** — no pairing, no
encryption, no auth to read. This project subscribes to that stream and exposes ~18 HA sensors.

Built using:

- Any BLE-capable ESP32 devkit (WROOM `esp32dev`, or a BLE-5 C3/C6/S3 — see troubleshooting)
- USB power (no custom wiring — the ESP32 just needs to be within ~10 m of the unit)

The `powerpack_ble` ESPHome component (and the protocol/telemetry docs) live in their own
public repo, **[poindexter12/enphase-powerpack-1500](https://github.com/poindexter12/enphase-powerpack-1500)** — this
project just consumes it via `external_components` and keeps the home-specific config.

## Contents

- `docs/` – overview, troubleshooting, BOM (protocol + field map moved to the component repo)
- `firmware/` – ESPHome configuration (`enphase-powerpack.yaml`)
- `notes/` – experiments and logs

## Status

- [x] BLE protocol reverse-engineered (plaintext JSON telemetry)
- [x] ESPHome firmware (~38 sensors, full scalar telemetry)
- [x] Control (USB/12V outputs, fast charge, grid input limit) via plaintext writes — confirmed live
- [x] Component extracted to [poindexter12/enphase-powerpack-1500](https://github.com/poindexter12/enphase-powerpack-1500)
- [ ] Long-term reliability (BLE hold, reconnect behavior)
