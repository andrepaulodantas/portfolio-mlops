#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_DIR="${ROOT_DIR}/backend"
FRONTEND_DIR="${ROOT_DIR}/frontend"
VENV_DIR="${BACKEND_DIR}/.venv"
BACKEND_HOST="${BACKEND_HOST:-127.0.0.1}"
BACKEND_PORT="${BACKEND_PORT:-8000}"
FRONTEND_PORT="${FRONTEND_PORT:-3000}"

cleanup() {
  if [[ -n "${BACKEND_PID:-}" ]] && kill -0 "${BACKEND_PID}" 2>/dev/null; then
    kill "${BACKEND_PID}" 2>/dev/null || true
  fi
  if [[ -n "${FRONTEND_PID:-}" ]] && kill -0 "${FRONTEND_PID}" 2>/dev/null; then
    kill "${FRONTEND_PID}" 2>/dev/null || true
  fi
}

trap cleanup EXIT INT TERM

echo "Creating isolated Python virtual environment..."
if [[ ! -d "${VENV_DIR}" ]]; then
  python3 -m venv "${VENV_DIR}"
fi

# shellcheck disable=SC1091
source "${VENV_DIR}/bin/activate"
python -m pip install --upgrade pip >/dev/null
python -m pip install -r "${BACKEND_DIR}/requirements.txt"

echo "Installing frontend dependencies..."
cd "${FRONTEND_DIR}"
if [[ ! -d node_modules ]]; then
  npm install
fi

echo "Starting FastAPI backend on ${BACKEND_HOST}:${BACKEND_PORT}..."
cd "${BACKEND_DIR}"
python -m uvicorn app.main:app --host "${BACKEND_HOST}" --port "${BACKEND_PORT}" &
BACKEND_PID=$!

for _ in $(seq 1 40); do
  if curl -fsS "http://${BACKEND_HOST}:${BACKEND_PORT}/health" >/dev/null 2>&1; then
    break
  fi
  sleep 0.5
done

echo "Starting Next.js frontend on port ${FRONTEND_PORT}..."
cd "${FRONTEND_DIR}"
BACKEND_URL="http://${BACKEND_HOST}:${BACKEND_PORT}" npm run dev -- --port "${FRONTEND_PORT}" &
FRONTEND_PID=$!

echo
echo "PulseML is starting:"
echo "  Dashboard: http://127.0.0.1:${FRONTEND_PORT}"
echo "  API:       http://${BACKEND_HOST}:${BACKEND_PORT}"
echo "  Health:    http://${BACKEND_HOST}:${BACKEND_PORT}/health"
echo
echo "Press Ctrl+C to stop both services."

wait
