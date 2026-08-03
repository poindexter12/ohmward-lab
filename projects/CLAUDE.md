# ESPHome device conventions (projects/)

Full add/change-a-device procedure: use the `esphome-device` skill. Deploy
mechanics: `docs/esphome-deploy.md`. This file is the contract every ESPHome
config in here follows.

## Two device classes

1. **Custom-hardware device** (emporia-vue-3, jura-e6, garage-door-fingerprint,
   hat-display, enphase-powerpack): our yaml owns the config. Consumes
   `common/esphome/base.yaml` (logger/ota/captive) + `common/esphome/diagnostics.yaml`
   (wifi signal, uptime, IP/SSID, restart) via `packages:`.
2. **Upstream-package overlay** (home-assistant-voice, nspanel): a vendor
   package provides everything; our yaml is a thin overlay (identity, API key,
   small overrides). These do NOT consume our base — the vendor package brings
   its own ota/logger and doubling up causes conflicts.

## Layout

- Generic build: `projects/<project>/firmware/esphome/<project>.yaml` — the
  device-family firmware, instance-agnostic (uses `${name}`/`${friendly_name}`
  and other substitutions; no api key, no wifi creds, no identity values).
- Instance: root `/<device-name>.yaml` — deployment manifest AND build entry
  point. Carries substitutions (identity + per-unit tunables), the `packages:`
  composition (base + ONE wifi zone + diagnostics + the generic build; overlay
  devices compose zone + generic build only), api encryption key, and
  instance-specific overrides (esphome comment, logger level, manual_ip).
  Generic = in the project. Instance = at the top level. Always.
- All common includes live in the wrappers, where paths are plain
  `common/esphome/...` / `projects/...` relative to the entry config. Device
  yamls never path-climb (`../../..` is banned); the only include they may
  contain is a same-dir family package (`!include hat-display.yaml`).

## Secrets (repo is PUBLIC — never commit a value)

- Canonical store: `/config/secrets.yaml` on thomas (untracked). The root
  wrappers are the build entry points, so the single root secrets.yaml covers
  every included file — no per-directory copies or symlinks needed (validated).
- API keys: `<device_name_snake_case>__encryption-key`, one per device. The
  value is immutable once a device is flashed — regenerating breaks the HA
  pairing.
- WiFi zone switcher: base carries NO wifi. Every instance includes exactly
  ONE zone package from `common/esphome/wifi/` (`default` | `kitchen` |
  `garage` | `main`), which carries the creds AND the fallback AP. `default`
  is the primary IoT network and keeps the plain `wifi_ssid`/`wifi_password`
  secret names (nspanel references those directly); `main` is a separate AP
  (`main_wifi_*`), included only when a device lives on it. Device-local
  `wifi:` blocks hold only net details (domain, manual_ip, tuning) — the
  includer wins per-key. `api:` stays OUT of base (per-device key).
- Shared: `ota_password`, `fallback_ap_password`. Exception: nspanel's OTA
  password is its wifi password (upstream migration requirement).
- All names are cataloged in `common/esphome/secrets.yaml.example`.

## Pinning (reproducible builds)

- Every remote `packages:` and `external_components:` source is pinned: a
  release tag when upstream tags (`@26.6.0`, `v2026.7.1`), else a full
  40-char commit SHA (short SHAs fail — ESPHome fetches the ref from GitHub).
- Never track `dev`/`main`/`latest`. Updates = deliberate one-line PR bumps.
- `refresh: 0s` only on our own actively-developed component repos.

## Renames are breaking

- Device `name:` is flashed identity (mDNS/OTA/HA pairing) — never rename.
- Entity `name:` changes the HA unique_id → old entity goes unavailable, new
  one appears. Batch such changes deliberately.

## Validation before PR

`esphome config <wrapper>.yaml` from repo root (via `uvx esphome`), with a
dummy `secrets.yaml` at root built from `common/esphome/secrets.yaml.example`
(API keys must be valid base64: `openssl rand -base64 32`).
