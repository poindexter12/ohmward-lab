#!/bin/bash
# setup-esphome-gitops.sh — one-time setup on the Unraid host "thomas".
#
# Converts the ESPHome container's config dir (/mnt/user/appdata/ESPHome) into
# a git checkout of poindexter12/ohmward-lab, so the dashboard builds straight
# from the repo instead of a hand-synced yaml copy. Installs a cron job that
# fast-forward pulls main every 10 minutes.
#
# PREREQ: the PR adding the top-level enphase-powerpack.yaml wrapper must be
# merged to main BEFORE running this — the script checks and warns if not.
#
# Run as root (web terminal or SSH):  bash setup-esphome-gitops.sh
# All git operations run INSIDE the ESPHome container (the Unraid host has no
# git; the esphome image ships one because external_components needs it).

set -euo pipefail

REPO_URL="${REPO_URL:-https://github.com/poindexter12/ohmward-lab.git}"
BRANCH="${BRANCH:-main}"
CONFIG_DIR="${CONFIG_DIR:-/mnt/user/appdata/ESPHome}"
CONTAINER="${CONTAINER:-ESPHome}"
FLASH_DIR="/boot/config/plugins/esphome-gitops"
PULL_INTERVAL_MIN="${PULL_INTERVAL_MIN:-10}"

log() { echo "[esphome-gitops] $*"; }
die() { echo "[esphome-gitops] ERROR: $*" >&2; exit 1; }

# ---- sanity checks ---------------------------------------------------------
[ "$(id -u)" -eq 0 ] || die "run as root"
[ -d "$CONFIG_DIR" ] || die "config dir not found: $CONFIG_DIR"
docker inspect "$CONTAINER" >/dev/null 2>&1 || die "container '$CONTAINER' not found"
docker exec "$CONTAINER" true 2>/dev/null || die "container '$CONTAINER' is not running — start it first"

# ---- backup (skip the multi-GB build cache) --------------------------------
BACKUP="${CONFIG_DIR%/}-backup-$(date +%Y%m%d-%H%M%S)"
log "backing up $CONFIG_DIR -> $BACKUP (excluding .esphome build cache)"
rsync -a --exclude '.esphome/' "$CONFIG_DIR/" "$BACKUP/"

# ---- turn /config into a checkout (in place, via the container) ------------
# reset --hard only touches files that exist in the repo tree: the old
# hand-synced enphase-powerpack.yaml gets replaced by the repo's wrapper;
# untracked server-side files (secrets.yaml, .esphome/) are left alone.
log "converting /config into a checkout of $REPO_URL ($BRANCH)"
docker exec "$CONTAINER" bash -c "
  set -e
  git config --global --replace-all safe.directory /config
  cd /config
  if [ ! -d .git ]; then
    git init -b '$BRANCH'
    git remote add origin '$REPO_URL'
  fi
  git fetch origin '$BRANCH'
  git reset --hard 'origin/$BRANCH'
"

# ---- verify the deploy wrapper made it -------------------------------------
if [ ! -f "$CONFIG_DIR/enphase-powerpack.yaml" ]; then
  log "WARNING: no enphase-powerpack.yaml at repo root — the wrapper PR is not"
  log "on $BRANCH yet. Restoring the old copy from backup so the dashboard"
  log "keeps working. AFTER the PR merges, run:"
  log "  rm $CONFIG_DIR/enphase-powerpack.yaml && bash $FLASH_DIR/pull.sh"
  cp "$BACKUP/enphase-powerpack.yaml" "$CONFIG_DIR/enphase-powerpack.yaml"
fi

# ---- secrets ---------------------------------------------------------------
# Root secrets.yaml is canonical (it holds the OTA password devices were
# actually flashed with). Symlink it into every project's esphome dir so
# !secret resolves no matter which yaml ESPHome treats as the entry point.
# (pull.sh repeats this on every sync, covering projects added later.)
[ -f "$CONFIG_DIR/secrets.yaml" ] || log "WARNING: no $CONFIG_DIR/secrets.yaml — builds will fail until it exists"
for d in "$CONFIG_DIR"/projects/*/firmware/esphome; do
  [ -d "$d" ] && ln -sfn ../../../../secrets.yaml "$d/secrets.yaml"
done

# ---- pull script + cron on flash (survives reboot) -------------------------
log "installing pull script and cron entry under $FLASH_DIR"
mkdir -p "$FLASH_DIR"
cat > "$FLASH_DIR/pull.sh" <<EOF
#!/bin/bash
# Fast-forward /config to origin/$BRANCH. --ff-only means a dirty checkout
# (e.g. someone edited a tracked yaml via the dashboard editor) fails loudly
# instead of merging — fix by reverting the local edit, never by force.
docker exec '$CONTAINER' bash -c 'git config --global --replace-all safe.directory /config && git -C /config pull --ff-only origin $BRANCH'
# Re-ensure the canonical secrets.yaml symlink in every project's esphome dir,
# so projects added after initial setup work without a manual server visit.
for d in $CONFIG_DIR/projects/*/firmware/esphome; do
  if [ -d "\$d" ]; then ln -sfn ../../../../secrets.yaml "\$d/secrets.yaml"; fi
done
EOF

cat > "$FLASH_DIR/esphome-gitops.cron" <<EOF
# esphome-gitops: sync the ESPHome /config checkout from GitHub
*/$PULL_INTERVAL_MIN * * * * bash $FLASH_DIR/pull.sh >> /var/log/esphome-gitops.log 2>&1
EOF

# dynamix merges /boot/config/plugins/*/*.cron into root's crontab
if command -v update_cron >/dev/null 2>&1; then
  update_cron
else
  /usr/local/sbin/update_cron || die "update_cron not found — install/update the dynamix webGui"
fi

# ---- smoke test ------------------------------------------------------------
log "running first pull as a smoke test"
bash "$FLASH_DIR/pull.sh"

log "done. Summary:"
log "  - /config is now a checkout of $REPO_URL ($BRANCH)"
log "  - cron pulls every $PULL_INTERVAL_MIN min (log: /var/log/esphome-gitops.log)"
log "  - old config backed up at: $BACKUP"
log "  - flow: merge PR to $BRANCH -> wait for pull (or run pull.sh) -> dashboard 'Install'"
log "  - do NOT edit yamls via the dashboard editor; edits block the pull until reverted"
