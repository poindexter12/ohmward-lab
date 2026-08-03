# Home Assistant Voice PE

Off-the-shelf [Home Assistant Voice Preview Edition](https://github.com/esphome/home-assistant-voice-pe)
units (Nabu Casa, ESP32-S3). No custom hardware — this project exists so the
units build through the same GitOps flow as everything else (see
`docs/esphome-deploy.md`) instead of hand-edited yamls on the server.

## Units

| Device name | Friendly name | Config |
|-------------|---------------|--------|
| `home-assistant-voice-090597` | Home Assistant Voice - Max | root `/home-assistant-voice-090597.yaml` (instance) |

Each unit's config is a thin overlay on the upstream firmware package, pinned
to a release tag. All voice/audio behavior comes from upstream; locally we set
only the device identity, WiFi secrets, and the API encryption key.

## Updating firmware

Bump the `@<tag>` on the `packages:` line to the latest
[upstream release](https://github.com/esphome/home-assistant-voice-pe/releases)
via PR, merge, then Install from the dashboard. Don't drop the tag — an
unpinned `github://` package tracks the upstream `dev` branch.

## Expected build warnings (benign)

- `GPIO0/GPIO3/GPIO45 is a strapping PIN` — inherent to the Voice PE board
  design; upstream uses these pins deliberately.
- `register_action('voice_kit.flash', ...) is missing the synchronous=
  parameter` — upstream component lagging a new ESPHome API; harmless.
- `cos_LSF_QA may be used uninitialized` in Opus — upstream codec code;
  compiler false positive.

## Gotchas

- The API encryption key must remain the exact value each device was flashed
  with, or Home Assistant drops it and the device must be re-added.
- Adding a unit = copy the yaml with new `name`/`friendly_name`/key secret,
  plus a root-level wrapper yaml (see `docs/esphome-deploy.md`).
