#!/usr/bin/env bash
# Run the Aider Polyglot benchmark against a model served by local oMLX.
#
# usage: benchmarks/run_polyglot.sh <label> <omlx-model-id> [extra benchmark.py args]
#   RESUME=1 benchmarks/run_polyglot.sh <label> <id>   # continue an interrupted run
#
# Needs: ~/bench/aider (Aider-AI/aider), ~/bench/polyglot-benchmark, and the
# `aider-benchmark` Docker image (aider's benchmark/docker_build.sh). Exercises and
# tests run only inside Docker. Results are copied to results/polyglot/<label>/.
set -euo pipefail

LABEL=${1:?label}; MODEL_ID=${2:?omlx model id}; shift 2
REPO=$(cd "$(dirname "$0")/.." && pwd)
AIDER_DIR=${AIDER_DIR:-$HOME/bench/aider}
POLYGLOT_SRC=${POLYGLOT_SRC:-$HOME/bench/polyglot-benchmark}
BENCH_DIR="$AIDER_DIR/tmp.benchmarks"
RUN_NAME="engine-ab-$LABEL"
OUT="$REPO/results/polyglot/$LABEL"
SETTINGS="engine-ab-model-settings.yml"

mkdir -p "$BENCH_DIR" "$OUT"
[ -d "$BENCH_DIR/polyglot-benchmark" ] || cp -R "$POLYGLOT_SRC" "$BENCH_DIR/polyglot-benchmark"

# Fixed sampling for every setup.
cat > "$BENCH_DIR/$SETTINGS" <<EOF
- name: openai/$MODEL_ID
  edit_format: diff
  use_temperature: 1.0
  accepts_settings: ["reasoning_effort"]
  extra_params:
    max_tokens: 32768
    top_p: 0.95
    presence_penalty: 0.0
    extra_body:
      top_k: 20
EOF

if [ "${RESUME:-0}" = 1 ]; then MODE=--cont; else MODE=--new; fi

OPENAI_API_KEY=$("$HOME/.local/bin/omlx-api-key")
export OPENAI_API_KEY

{
  echo "label: $LABEL"
  echo "model_id: $MODEL_ID"
  echo "started: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "aider_commit: $(git -C "$AIDER_DIR" rev-parse HEAD)"
  echo "polyglot_commit: $(git -C "$POLYGLOT_SRC" rev-parse HEAD)"
  echo "omlx_version: $(omlx --version 2>/dev/null || echo unknown)"
  echo "args: --edit-format diff --tries 2 --threads 1 --reasoning-effort high $*"
} > "$OUT/meta.txt"

docker run --rm \
  --memory=8g --memory-swap=8g \
  --add-host=host.docker.internal:host-gateway \
  -v "$AIDER_DIR":/aider \
  -v "$BENCH_DIR":/benchmarks \
  -e OPENAI_API_KEY \
  -e OPENAI_API_BASE=http://host.docker.internal:8000/v1 \
  -e AIDER_DOCKER=1 \
  -e AIDER_BENCHMARK_DIR=/benchmarks \
  aider-benchmark \
  bash -c "pip install -q -e .[dev] >/dev/null && ./benchmark/benchmark.py $RUN_NAME $MODE \
    --model openai/$MODEL_ID --edit-format diff --threads 1 --tries 2 \
    --reasoning-effort high --read-model-settings /benchmarks/$SETTINGS \
    --exercises-dir polyglot-benchmark $*" 2>&1 | tee "$OUT/run.log"

RUN_DIR=$(ls -d "$BENCH_DIR"/*--"$RUN_NAME" | tail -1)
docker run --rm -v "$AIDER_DIR":/aider -v "$BENCH_DIR":/benchmarks -e AIDER_BENCHMARK_DIR=/benchmarks \
  aider-benchmark bash -c "pip install -q -e .[dev] >/dev/null && ./benchmark/benchmark.py --stats /benchmarks/$(basename "$RUN_DIR")" \
  > "$OUT/stats.txt" 2>&1 || true

# Keep the per-exercise result records (small JSON files) next to the stats.
(cd "$RUN_DIR" && find . -name .aider.results.json | while read -r f; do
  dest="$OUT/exercises/$(dirname "$f" | sed 's|^\./||; s|/exercises/practice/|/|').json"
  mkdir -p "$(dirname "$dest")"; cp "$f" "$dest"
done)
echo "finished: $(date -u +%Y-%m-%dT%H:%M:%SZ)" >> "$OUT/meta.txt"
echo "results in $OUT"
