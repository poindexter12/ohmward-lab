---
name: esphome-device
description: Add, change, or update an ESPHome device in this repo — project scaffold, common packages, root wrapper, secrets, pin bumps, validation, and the thomas deploy flow. Use whenever creating a new device config, migrating a hand-managed yaml into the repo, bumping an upstream package/component pin, or debugging a thomas build.
---

# ESPHome device workflow

Conventions contract: `projects/CLAUDE.md`. Deploy mechanics: `docs/esphome-deploy.md`.
Builds happen ONLY on thomas (repo checkout at /config); local esphome is for
validation via `uvx esphome`.

## Add a device

1. Pick the class (see projects/CLAUDE.md): custom-hardware (consume
   `common/esphome/base.yaml` + `diagnostics.yaml`) or upstream-package overlay
   (vendor package + thin overlay, NO common base). New unit of an existing
   family (hat, voice): copy a sibling unit yaml instead.
2. Create `projects/<project>/firmware/esphome/<device-name>.yaml`:
   - `substitutions:` first (name, friendly_name, tunables)
   - `packages:` with pinned refs (tag if upstream tags, else FULL 40-char SHA)
   - `api: encryption: key: !secret <device_snake>__encryption-key`
   - wifi zone is picked in the ROOT WRAPPER (step 4), not here; the device
     wifi: block holds only domain/manual_ip/tuning
3. `.gitignore` in that dir: `/.esphome/` and `/secrets.yaml`. Short README.md
   in the project root.
4. Root wrapper `/<device-name>.yaml` (copy an existing one): a single
   packages stanza composing base + ONE wifi zone (default | kitchen |
   garage | main) + diagnostics + the project yaml. Overlay devices (voice,
   nspanel) compose only the project yaml. Device yamls never use `../`
   includes — common includes belong in the wrapper.
5. Add new secret NAMES to `common/esphome/secrets.yaml.example`; add
   VALUES to `/config/secrets.yaml` on thomas by hand (user does this — no SSH).
   New device: generate key `openssl rand -base64 32`. Existing/flashed device:
   MUST reuse the exact flashed key.
6. Validate: dummy secrets.yaml at repo root from the example (base64 keys),
   then `uvx esphome config <wrapper>.yaml`. Delete the dummy or leave —
   root .gitignore covers it.
7. Branch → PR → squash-merge to main. Sync thomas's /config from main (see
   docs/esphome-deploy.md), then dashboard → Install. Flashing is always a
   deliberate human action.

## Bump an upstream pin

One-line change of the tag/SHA in the device yaml → validate → PR. Find
latest: `gh api repos/<owner>/<repo>/releases/latest --jq .tag_name`, or for
untagged repos `gh api repos/<owner>/<repo>/branches/<branch> --jq .commit.sha`.

## Gotchas

- Short SHA pins fail ("couldn't find remote ref") — always full 40 chars.
- Never rename a flashed device's `name:`; entity renames change unique_ids.
- Encryption keys are immutable per flashed device; regenerating breaks HA.
- Server builds pick up component changes only after merge to main; our own
  component repos use `refresh: 0s`, vendor pins don't need refresh.
- Dashboard web-editor edits dirty the /config checkout and block the pull —
  revert with `git -C /config checkout -- <file>` (inside the container).
- The powerpack OTA password on thomas is canonical; historical local copies
  differed.
