#!/usr/bin/env bash
# sync_to_pi.sh — Send Pi-needed code (pipeline.py, OLED, MICs, pi_cam_client)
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

# Open the control socket + ensure remote base dir exists (single password prompt)
ssh "${SSH_OPTS[@]}" "${PI}" "mkdir -p '${REMOTE}'"

# --- PI-Side files ---
for item in \
  "pipeline.py" \
  "requirements.txt"; do
  echo "  ▶ ${item}"
  rsync -az --no-implied-dirs \
    -e "${RSYNC_SSH}" \
    "${BASE}/${item}" \
    "${PI}:${REMOTE}/${item}"
done

# OLED: copy *contents* into remote OLED/ (trailing slash = don't nest the folder)
echo "  ▶ OLED"
rsync -az \
  -e "${RSYNC_SSH}" \
  "${BASE}/OLED/" \
  "${PI}:${REMOTE}/OLED/"

# NoiseCancelling: copy *contents* into remote NoiseCancelling/
echo "  ▶ NoiseCancelling"
rsync -az \
  -e "${RSYNC_SSH}" \
  "${BASE}/NoiseCancelling/" \
  "${PI}:${REMOTE}/NoiseCancelling/"

# --- Server-Side: pi_cam_client.py ---
echo "  ▶ ../Server-Side/Sign2Speech-Server/pi_cam_client.py"
SERVER="$(cd "${BASE}/../Server-Side" && pwd)"
ssh "${SSH_OPTS[@]}" "${PI}" "mkdir -p '${REMOTE}/Sign2Speech-Server'"
rsync -az \
  -e "${RSYNC_SSH}" \
  "${SERVER}/Sign2Speech-Server/pi_cam_client.py" \
  "${PI}:${REMOTE}/Sign2Speech-Server/pi_cam_client.py"

echo "  ✓  Done."