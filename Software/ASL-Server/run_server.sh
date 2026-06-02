#!/usr/bin/env bash
# Quiet launcher for the ASL server — sets env vars before Python starts
# to suppress TF / MediaPipe / absl C++ log spam.
export TF_CPP_MIN_LOG_LEVEL=3
export GLOG_minloglevel=2
export TF_ENABLE_ONEDNN_OPTS=0
export ABSL_MIN_LOG_LEVEL=3
export PYTHONWARNINGS=ignore
# Suppress pygame welcome banner
export PYGAME_HIDE_SUPPORT_PROMPT=1
# Gemini API key — set in .env (GEMINI_API_KEY=...)
[ -f "$(dirname "$0")/.env" ] && source "$(dirname "$0")/.env"

exec "$(dirname "$0")/venv/bin/python" "$(dirname "$0")/asl_server.py" "$@"
