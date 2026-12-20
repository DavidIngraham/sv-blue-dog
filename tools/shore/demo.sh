#!/usr/bin/env bash
# Explicitly started transient user service. Never enable boot-time startup.
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$root"
dir="$HOME/.local/share/blue-dog/shore-demo"
source_cart=${BLUE_DEMO_CARTRIDGE:-build/analysis/shore/browser/cartridge.json}
bundle="$dir/bundle"
data="$dir/station"
if [ -f "$dir/current" ]; then bundle=$(cat "$dir/current"); fi
unit="blue-dog-shore-demo"
run() {
  local web="$bundle/web"
  local geo="$bundle/geography"
  local cart="$dir/cartridge.json"
  if [ -s "$bundle/trial/cartridge.json" ]; then cart="$bundle/trial/cartridge.json"; fi
  if [ "${live:-0}" = 1 ]; then web="$root/projects/shore/web"; geo="$root/build/analysis/shore/geography"; cart="$root/build/analysis/shore/browser/cartridge.json"; fi
  systemd-run --user --unit="$unit" --collect --quiet --property=UMask=0077 \
    --property=NoNewPrivileges=yes --property=PrivateTmp=yes \
    "$bundle/blue-shore" serve --data "$data" --web "$web" \
    --cesium "$bundle/cesium" --geography "$geo" --brand "$bundle/brand" \
    --demo --http-local --listen 127.0.0.1:8170 --cartridge "$cart" || return 1
  for attempt in $(seq 1 100); do
    if curl --noproxy '*' --silent --fail --output /dev/null http://127.0.0.1:8170/api/v1/public/science &&
       systemctl --user is-active --quiet "$unit"; then
      echo 'Blue Dog local demo   http://127.0.0.1:8170/   /ops/   /sim/'
      return
    fi
    sleep 0.1
  done
  echo 'Demo did not start. Inspect journalctl --user -u blue-dog-shore-demo' >&2
  exit 1
}
verify_trial() {
  local staged=$1
  local cart=$2
  python3 tools/shore/check_pose.py "$staged/web/pose-geometry.js" "$cart" --fleet
  (cd "$staged" && sha256sum --quiet --check SHA256SUMS)
}
stage() {
  local next
  next=$(mktemp -d "$dir/package.XXXXXXXX")
  next="$next/bundle"
  bash tools/shore/package.sh "$next" --demo
  install -d -m700 "$next/trial"
  install -m600 "$source_cart" "$next/trial/cartridge.json"
  install -m600 "$(dirname "$source_cart")/river.js" "$next/trial/river.js"
  (cd "$next" && sha256sum trial/{cartridge.json,river.js} >> SHA256SUMS)
  verify_trial "$next" "$next/trial/cartridge.json"
  printf '%s\n' "$next" > "$dir/pending"
  sha256sum "$next/blue-shore" "$next/SHA256SUMS"
}
activate() {
  local prior="$bundle" next archive
  next=$(cat "$dir/pending")
  if [[ "$next" != "$dir"/package.????????/bundle || "$next" = "$prior" ]]; then echo 'Stage a new release first.' >&2; return 1; fi
  verify_trial "$next" "$next/trial/cartridge.json"
  archive="$(dirname "$next")/before"
  python3 tools/shore/check_upgrade.py "$data"
  if [[ -e "$archive" ]]; then echo 'A rollback snapshot exists. Stage a new release.' >&2; return 1; fi
  mkdir -m700 "$archive"
  printf '%s\n' "$prior" > "$archive/release"
  if systemctl --user is-active --quiet "$unit"; then systemctl --user stop "$unit"; fi
  # Migrations may prevent a prior binary from opening the new database.
  # Preserve the entire stopped volume before the first new executable runs.
  if ! cp -a "$data" "$archive/station"; then run; return 1; fi
  bundle=$next
  if run; then
    printf '%s\n' "$bundle" > "$dir/current"
    return
  fi
  # Only before readiness has been established. Keep both volumes if startup
  # failed. A later manual recovery must reconcile any post-upgrade records.
  systemctl --user stop "$unit" 2>/dev/null || true
  if [[ "$(realpath "$data")" != "$dir/station" || "$(realpath "$archive")" != "$dir"/package.????????/before ||
        ! -f "$archive/station/station.sqlite3" || -e "$archive/failed" ]]; then
    echo "Unrecognized rollback paths" >&2
    return 1
  fi
  mv -T -- "$data" "$archive/failed"
  mv -T -- "$archive/station" "$data"
  bundle=$prior
  run
  echo 'New installation failed. Restored the prior station and release.' >&2
  return 1
}
case "$1" in
  install)
    umask 077
    if [ -e "$data" ] || [ -e "$bundle" ]; then echo 'Demo installation exists. Use start or restart.' >&2; exit 2; fi
    cart="$source_cart"
    if [ ! -f "$cart" ]; then echo 'Prepare the browser cartridge first. See projects/shore/README.md.' >&2; exit 2; fi
    python3 tools/shore/check_pose.py projects/shore/web/pose-geometry.js "$cart" --fleet
    mkdir -p "$dir"
    bash tools/shore/package.sh "$bundle" --demo
    install -m600 "$cart" "$dir/cartridge.json"
    install -m600 "$(dirname "$cart")/river.js" "$dir/river.js"
    python3 tools/shore/sample.py "$bundle" "$data" "$dir/cartridge.json"
    run
    ;;
  start) run ;;
  stage|activate|update)
    umask 077
    if [ ! -f "$data/station.sqlite3" ]; then echo 'No demo installation.' >&2; exit 2; fi
    if [ "$1" != activate ]; then stage; fi
    if [ "$1" != stage ]; then activate; fi
    ;;
  preview)
    # Stage a new immutable bundle while the current station serves requests.
    # Keep the database, keys, pin approvals and sign-ins in their original home.
    umask 077
    if [ ! -f "$data/station.sqlite3" ]; then echo 'No demo installation.' >&2; exit 2; fi
    bundle="$(mktemp -d "$dir/package.XXXXXXXX")/bundle"
    bash tools/shore/package.sh "$bundle" --demo
    # The signed-in display and trial must refer to one hull. Check the
    # actual staged assets before interrupting a running operator session.
    python3 tools/shore/check_pose.py "$bundle/web/pose-geometry.js" build/analysis/shore/browser/cartridge.json
    live=1
    if systemctl --user is-active --quiet "$unit"; then systemctl --user stop "$unit"; fi
    printf '%s\n' "$bundle" > "$dir/current"
    run
    ;;
  stop) systemctl --user stop "$unit" ;;
  restart)
    if systemctl --user is-active --quiet "$unit"; then systemctl --user stop "$unit"; fi
    run
    ;;
  status) systemctl --user --no-pager status "$unit" ;;
  password) exec "$bundle/blue-shore" password --data "$data" --admin owner --demo ;;
  *) echo 'expected install, stage, activate, update, preview, password, start, stop, restart or status' >&2; exit 2 ;;
esac
