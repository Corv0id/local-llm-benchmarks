#!/usr/bin/env bash
# Final engine A/B runs: speed + task suite for each setup, then Aider Polyglot.
# usage: benchmarks/run_final.sh [speed-suite|polyglot|all]
# Each setup starts from a fresh oMLX restart and an untimed warm-up request.
set -uo pipefail
cd "$(dirname "$0")/.."

PHASE=${1:-all}
SETUPS=("A-mlx-mtp:omko-ai--Qwen4-35B-A3B-AppleSilicon-48GB-MLX" "C-gguf-dflash2:Qwen4-35B-A3B-UD-Q4_K_M")
OPENAI_API_KEY=$("$HOME/.local/bin/omlx-api-key"); export OPENAI_API_KEY
log() { echo "[$(date '+%H:%M:%S')] $*"; }

fresh_start() {  # $1 = oMLX model id
  omlx restart >/dev/null 2>&1
  curl -s -m 5 --retry 60 --retry-delay 2 --retry-connrefused --retry-all-errors -o /dev/null 127.0.0.1:8000/v1/models
  uv run python scripts/bench_endpoint.py --model "$1" --prompt-tokens 200 --max-tokens 32 --runs 1 \
    --label warmup --output /dev/null >/dev/null
}

speed_suite() {
  for entry in "${SETUPS[@]}"; do
    label=${entry%%:*}; id=${entry#*:}
    log "$label: fresh start"; fresh_start "$id"
    for kind in synthetic code; do
      extra=(); [ "$kind" = code ] && extra=(--prompt-file results/fixtures/code_prompt.txt)
      for n in 1000 16000 50000; do
        log "$label speed $kind $n"
        uv run python scripts/bench_endpoint.py --model "$id" --prompt-tokens "$n" --max-tokens 256 \
          --runs 3 --reasoning-effort off --label "$label|$kind" --output results/engine-ab.csv ${extra[@]+"${extra[@]}"}
        echo "$label|$kind|$n|$(memory_pressure | tail -1 | grep -oE '[0-9]+%')" >> results/engine-ab-memory.txt
      done
    done
    log "$label suite"
    uv run python scripts/run_suite.py --label "$label" --model "omlx/$id:medium" --runs 3 \
      --output results/suite-results.csv
  done
}

polyglot() {
  for entry in "${SETUPS[@]}"; do
    label=${entry%%:*}; id=${entry#*:}
    log "$label: fresh start for polyglot"; fresh_start "$id"
    benchmarks/run_polyglot.sh "$label" "$id" > /dev/null 2>&1
    log "$label polyglot done: $(grep -E 'pass_rate_2' "results/polyglot/$label/stats.txt" | tr -s ' ')"
  done
}

case "$PHASE" in
  speed-suite) speed_suite ;;
  polyglot) polyglot ;;
  all) speed_suite; polyglot ;;
esac
log "phase $PHASE finished"
