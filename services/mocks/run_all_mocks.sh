#!/usr/bin/env bash
# Start all mock publishers + ZMQ proxy for local development.
# Run from repo root: bash services/mocks/run_all_mocks.sh

set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV="$SCRIPT_DIR/.venv"

if [ ! -d "$VENV" ]; then
    echo "Creating venv..."
    python3 -m venv "$VENV"
fi

if ! "$VENV/bin/python" -c "import zmq" 2>/dev/null; then
    echo "Installing dependencies..."
    "$VENV/bin/pip" install -q --upgrade pip
    "$VENV/bin/pip" install -q -r "$SCRIPT_DIR/requirements.txt"
fi

echo "Starting ZMQ proxy on 5550/5551 (telemetry)..."
"$VENV/bin/python" "$SCRIPT_DIR/zmq_proxy.py" &
PROXY_PID=$!
sleep 0.2

echo "Starting mock publishers..."
"$VENV/bin/python" "$SCRIPT_DIR/mock_cog.py" &
"$VENV/bin/python" "$SCRIPT_DIR/mock_pose.py" &
"$VENV/bin/python" "$SCRIPT_DIR/mock_state.py" &

echo "All mocks running. Ctrl+C to stop."
trap "kill 0" INT
wait
