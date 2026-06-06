#!/usr/bin/env bash
# sync_to_pi.sh — Send Pi-needed code (pipeline.py, OLED, MICs, Sign2Speech)
#
# Usage:
#   ./sync_to_pi.sh
#
# Override Pi address:
#   PI=192.168.1.100 ./sync_to_pi.sh
set -euo pipefail

PI="${PI:-smartglass-pi@192.168.1.65}"
BASE="$(cd "$(dirname "$0")" && pwd)"
REMOTE="/home/smartglass-pi/PI-Side"

# SSH connection multiplexing for speed
CTRL_DIR="$(mktemp -d /tmp/ssh-ctrl-XXXXXX)"
trap "rm -rf '${CTRL_DIR}'" EXIT

SSH_OPTS=(
  -o ControlMaster=auto
  -o ControlPath="${CTRL_DIR}/socket"
  -o ControlPersist=300
)

# rsync uses ssh under the hood — pass the same socket opts
RSYNC_SSH="ssh ${SSH_OPTS[*]}"

echo "  Syncing to ${PI} ..."

# Ensure remote base dir exists
ssh "${SSH_OPTS[@]}" "${PI}" "mkdir -p '${REMOTE}'"

# Common rsync flags: 
#  -a (archive), -z (compress), -v (verbose), --delete (remove stale files)
RSYNC_CMD=(rsync -az --delete -e "${RSYNC_SSH}")

# 1. Sync PI-Side core files and folders
echo "  ▶ Core PI-Side (OLED, NoiseCancelling, pipeline.py)"
# Use a filter/include approach or just sync the folders. 
# Here we sync specific items to keep the remote clean.
for item in pipeline.py requirements.txt OLED NoiseCancelling; do
    echo "    - ${item}"
    if [ -d "${BASE}/${item}" ]; then
        # For directories, ensure trailing slash to copy contents into destination
        "${RSYNC_CMD[@]}" "${BASE}/${item}/" "${PI}:${REMOTE}/${item}/"
    else
        "${RSYNC_CMD[@]}" "${BASE}/${item}" "${PI}:${REMOTE}/${item}"
    fi
done

# 2. Sync Sign2Speech-Server (Camera Client + potential deps)
echo "  ▶ Sign2Speech-Server"
SERVER_DIR="$(cd "${BASE}/../Server-Side/Sign2Speech-Server" && pwd)"

# We sync the whole folder contents to ensure any imports (inference.py, etc.) 
# or local assets are present on the Pi.
"${RSYNC_CMD[@]}" \
    --exclude "venv/" \
    --exclude "__pycache__/" \
    --exclude "*.keras" \
    --exclude "*.tflite" \
    --exclude "*.task" \
    "${SERVER_DIR}/" \
    "${PI}:${REMOTE}/Sign2Speech-Server/"

echo "  ✓  Done."
