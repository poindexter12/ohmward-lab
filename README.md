# Ohmward Lab

> **ESPHome configs migrated (2026-08-09):** the deployable esphome yamls
> (root wrappers, `common/` packages, `projects/*/firmware/esphome/`) now
> live in `poindexter12/jacaranda-home-automation` under `esphome/` — edit
> them THERE; the copies here are frozen history. This repo remains the
> home for the project material itself: hardware docs, wiring, BOMs,
> enclosures, assets.

A collection of small to medium hardware builds: ESP32-based sensors, home
automation gadgets, measurement tools, and 3D-printed accessories.

Each project is self-contained with wiring diagrams, BOMs, firmware, and
enclosure files.

## Structure

- `projects/` – individual hardware builds
- `common/` – shared guides, parts, tools, and templates
- `docs/` – global documentation, standards, and diagrams
- `assets/` – shared images and logos

## Current Projects

- `trashcan-sensor` – ESP32 + dual HC-SR04 sensor to estimate trashcan fullness
- `enphase-powerpack` – ESP32 BLE bridge exposing Enphase IQ PowerPack 1500 telemetry to Home Assistant
- `home-assistant-voice` – off-the-shelf Home Assistant Voice PE units, built through the same GitOps flow
- `emporia-vue-3` – whole-panel energy monitor (16 CT clamps) with derived grid/solar/house sensors
- `jura-e6` – Jura E6 coffee machine bridge over the service UART
- `fingerprint` – ESP32 + Grow fingerprint reader family firing HA events (garage door unit)
- `nspanel` – Sonoff NSPanel via NSPanel-Easy (upstream-package overlay)
- `hat-display` – HAT OS marquee displays (ESP32 + ILI9341), multi-unit family

ESPHome conventions live in `projects/CLAUDE.md`; shared config packages in
`common/`; deploy flow in `docs/esphome-deploy.md`.

## Getting Started

1. Pick a project under `projects/`.
2. Read its local `README.md`.
3. Follow the wiring diagram and firmware instructions.