#!/usr/bin/env bash
# sync_to_pi.sh — Send all Smart Glasses code to the Pi in one command
#
# Usage:
#   ./sync_to_pi.sh
#
# Override Pi address:
#   PI=192.168.1.100 ./sync_to_pi.sh

set -euo pipefail

PI="${PI:-smartglass-pi@192.168.1.65}"
BASE="$(cd "$(dirname "$0")" && pwd)"
REMOTE="/home/smartglass-pi/Software"

CTRL_DIR="$(mktemp -d /tmp/ssh-ctrl-XXXXXX)"
trap "rm -rf '${CTRL_DIR}'" EXIT

# Connection sharing — only one password prompt for all ssh/scp calls
SSH_OPTS=(
    -o ControlMaster=auto
    -o ControlPath="${CTRL_DIR}/socket"
    -o ControlPersist=300
)

echo "  Syncing to ${PI} ..."

# First connection (password prompt appears here)
ssh "${SSH_OPTS[@]}" "${PI}" "mkdir -p '${REMOTE}/NoiseCancelling'"

for item in \
    "CAM" \
    "OLED" \
    "pipeline.py" \
    "requirements.txt"; do
    echo "  ▶ ${item}"
    scp "${SSH_OPTS[@]}" -rq "${BASE}/${item}" "${PI}:${REMOTE}/${item}"
done

echo "  ▶ NoiseCancelling/Reducer-Connector"
scp "${SSH_OPTS[@]}" -rq "${BASE}/NoiseCancelling/Reducer-Connector" "${PI}:${REMOTE}/NoiseCancelling/"

echo "  ✓  Done."
