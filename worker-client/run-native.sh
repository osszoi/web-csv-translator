#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")"; pwd -P)"
ENV_FILE="$SCRIPT_DIR/.env"
LT_VENV="$SCRIPT_DIR/.venv-lt"
WORKER_VENV="$SCRIPT_DIR/.venv-worker"
LT_LOG="$SCRIPT_DIR/libretranslate.log"

# load .env
if [ -f "$ENV_FILE" ]; then
  set -a; source "$ENV_FILE"; set +a
fi
[ -z "$LT_LOAD_ONLY" ] && unset LT_LOAD_ONLY

SERVER_URL="${SERVER_URL:?set it in $ENV_FILE}"
WORKER_TOKEN="${WORKER_TOKEN:?set it in $ENV_FILE}"
WORKER_NAME="${WORKER_NAME:-$(hostname)}"

# ---- setup libretranslate venv ----
if [ ! -f "$LT_VENV/bin/libretranslate" ]; then
  echo "Setting up LibreTranslate environment (first time, may take a while)..."
  python3 -m venv "$LT_VENV"
  "$LT_VENV/bin/pip" install --upgrade pip -q
  "$LT_VENV/bin/pip" install libretranslate -q
fi

# ---- setup worker venv ----
if [ ! -f "$WORKER_VENV/bin/python" ]; then
  echo "Setting up worker environment..."
  python3 -m venv "$WORKER_VENV"
  "$WORKER_VENV/bin/pip" install --upgrade pip -q
  "$WORKER_VENV/bin/pip" install -r "$SCRIPT_DIR/requirements.txt" -q
fi

# ---- build libretranslate args ----
LT_ARGS="--host 127.0.0.1 --port 5000 --req-limit 0"
[ -n "$LT_LOAD_ONLY" ] && LT_ARGS="$LT_ARGS --load-only $LT_LOAD_ONLY"

INSTALLED_MODELS=$("$LT_VENV/bin/python" -c "import argostranslate.package; print(len(argostranslate.package.get_installed_packages()))")
[ "$INSTALLED_MODELS" = "0" ] && LT_ARGS="$LT_ARGS --force-update-models"

# Metal/MPS on Apple Silicon — ctranslate2 picks this up automatically
export ARGOS_DEVICE_TYPE=auto

# ---- start libretranslate in background ----
echo "Starting LibreTranslate (logs → $LT_LOG)..."
echo "  args: $LT_ARGS"
"$LT_VENV/bin/libretranslate" $LT_ARGS > "$LT_LOG" 2>&1 &
LT_PID=$!

cleanup() {
  echo ""
  echo "Shutting down..."
  kill "$LT_PID" "$WORKER_PID" 2>/dev/null || true
  wait "$LT_PID" "$WORKER_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

# ---- wait for LT to be ready ----
echo "Waiting for LibreTranslate to be ready (first run downloads models, can take 5-10 min)..."
until "$LT_VENV/bin/python" -c \
  "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/languages')" 2>/dev/null; do
  if ! kill -0 "$LT_PID" 2>/dev/null; then
    echo "LibreTranslate crashed. Check $LT_LOG"
    exit 1
  fi
  printf "."
  sleep 3
done
echo ""
echo "LibreTranslate ready."

# ---- start worker (foreground so you can see its logs) ----
echo "Starting worker (${WORKER_NAME})..."
LIBRETRANSLATE_URL="http://127.0.0.1:5000" \
SERVER_URL="$SERVER_URL" \
WORKER_NAME="$WORKER_NAME" \
WORKER_TOKEN="$WORKER_TOKEN" \
  "$WORKER_VENV/bin/python" "$SCRIPT_DIR/main.py" &
WORKER_PID=$!

wait "$WORKER_PID"
