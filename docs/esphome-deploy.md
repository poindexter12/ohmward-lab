# ESPHome deploy flow (gitops via thomas)

The ESPHome dashboard container (`ESPHome`) on the Unraid host **thomas.home.arpa**
(192.168.1.4) is the single build/flash home for all ESPHome devices. Its config
dir `/mnt/user/appdata/ESPHome` (mounted as `/config`) is a **git checkout of
this repo** — nothing is hand-copied to the server anymore, and no local
`esphome` install is needed on a workstation.

## How a change ships

1. Edit the project yaml (e.g. `projects/enphase-powerpack/firmware/esphome/enphase-powerpack.yaml`)
   on a branch, open a PR, squash-merge to `main`.
2. A cron job on thomas fast-forward pulls `main` into `/config` every 10 minutes
   (`bash /boot/config/plugins/esphome-gitops/pull.sh` to pull immediately;
   log at `/var/log/esphome-gitops.log`).
3. Open the ESPHome dashboard and hit **Install** on the device. Flashing stays
   a deliberate human action — the pull only syncs files.

## Layout on thomas

| Path | What it is |
|------|------------|
| `/config` (= `/mnt/user/appdata/ESPHome`) | checkout of this repo, `main` |
| `/config/enphase-powerpack.yaml` | thin wrapper (`packages: !include projects/...`) — the dashboard only lists top-level yamls |
| `/config/secrets.yaml` | **canonical** secrets, untracked; holds the OTA password devices were actually flashed with. Symlinked into the project dir. |
| `/boot/config/plugins/esphome-gitops/` | `pull.sh` + cron file (flash → survives reboot) |

One-time setup / disaster recovery: run `scripts/thomas/setup-esphome-gitops.sh`
as root on thomas. It backs up the old config dir first.

## Rules

- **Never edit yamls in the dashboard's web editor.** That dirties the tracked
  checkout and `git pull --ff-only` fails loudly until the edit is reverted
  (`git -C /config checkout -- <file>` inside the container). Edit via PR.
- Adding a device = add its project yaml under `projects/<name>/firmware/esphome/`
  plus a one-stanza wrapper yaml at repo root. Any new `!secret` values go in
  `/config/secrets.yaml` on thomas by hand (it's untracked); the per-project
  `secrets.yaml` symlink is re-ensured automatically by `pull.sh` on every sync.
- Pin `github://` package sources to a release tag (`...yaml@26.6.0`) — an
  unpinned source silently tracks the upstream `dev` branch.
- The `powerpack_ble` component is fetched by the yaml's `external_components`
  git source from this repo's `main` — merge component changes before expecting
  a server build to pick them up, and keep `refresh: 0s` on the source or
  ESPHome caches the clone for a day.

## Workstation (Mac) decommission

Local builds are retired; the Mac only edits yaml and merges PRs. Cleanup:

- Delete local build caches: `projects/*/firmware/esphome/.esphome/`.
- Local `secrets.yaml` copies are optional; if kept, note the local
  `ota_password` historically did NOT match the server's (server is canonical).
  Canonical values belong in 1Password (`esphome-prod` style item).
- Live logs: use the dashboard's **Logs** button (works over the API encryption
  key) instead of a local `esphome logs`.
