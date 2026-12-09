#!/usr/bin/env bash
set -euo pipefail
ROOT="/media/jph/dddfd381-f301-4b03-8307-54916e94bc03/Applications/ResearchWorkbench/projects/skill-evolution"
AW_BIN="/media/jph/dddfd381-f301-4b03-8307-54916e94bc03/anaconda3/envs/appworld/bin"
export APPWORLD_ROOT="/media/jph/dddfd381-f301-4b03-8307-54916e94bc03/下载/benchmarks/appworld"
export PYTHONPATH="$ROOT:${PYTHONPATH:-}"
OUT_DIR="${1:-$ROOT/v200_clean/runs/pilot10_aw}"
shift || true
mkdir -p "$OUT_DIR/server_logs"

PORTS=(9371 9372 9373 9374)
PIDS=()

cleanup() {
  for p in "${PIDS[@]:-}"; do
    if [ -n "${p:-}" ] && kill -0 "$p" 2>/dev/null; then
      kill "$p" 2>/dev/null || true
    fi
  done
  wait 2>/dev/null || true
}
trap cleanup EXIT INT TERM

URLS=()
for port in "${PORTS[@]}"; do
  "$AW_BIN/appworld" serve environment --port "$port" --no-show-usage --root "$APPWORLD_ROOT" \
    >"$OUT_DIR/server_logs/env_${port}.log" 2>&1 &
  PIDS+=($!)
  URLS+=("http://127.0.0.1:${port}")
done

# 等待 4 个独立 AppWorld HTTP 服务全部就绪
for port in "${PORTS[@]}"; do
  for _ in $(seq 1 40); do
    if curl -sf -m 2 "http://127.0.0.1:${port}/" >/dev/null 2>&1; then
      break
    fi
    sleep 0.5
  done
done

export V200_AW_REMOTE_URLS="$(IFS=,; echo "${URLS[*]}")"
echo "[run_aw_pilot10] Started 4 isolated AppWorld servers: $V200_AW_REMOTE_URLS"

"$AW_BIN/python" -B -u "$ROOT/v200_clean/run_pilot10.py" \
  --env aw --n-tasks 10 --max-attempts 4 --seed 42 \
  --out-dir "$OUT_DIR" "$@"
