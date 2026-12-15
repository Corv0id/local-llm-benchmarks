#!/usr/bin/env bash
# What a low-memory Qwen4-35B-A3B costs: oMLX MoE expert offload on the MLX build.
# For each resident fraction (1.0 = offload off), restart oMLX, warm up, run the code-prompt
# speed benchmark at 1K and 16K, and record the oMLX server's physical memory footprint.
# Restores ~/.omlx/model_settings.json at the end.
# usage: benchmarks/run_offload.sh [fraction ...]   (default: 1.0 0.25 0.10)
set -uo pipefail
cd "$(dirname "$0")/.."

MODEL=omko-ai--Qwen4-35B-A3B-AppleSilicon-48GB-MLX
SETTINGS="$HOME/.omlx/model_settings.json"
BACKUP="$SETTINGS.bak-offload-$(date +%Y%m%d-%H%M)"
OUT=results/offload.csv
MEM=results/offload-memory.csv
if [ $# -gt 0 ]; then FRACTIONS=("$@"); else FRACTIONS=(1.0 0.25 0.10); fi
OPENAI_API_KEY=$("$HOME/.local/bin/omlx-api-key"); export OPENAI_API_KEY
log() { echo "[$(date '+%H:%M:%S')] $*"; }

cp "$SETTINGS" "$BACKUP"
trap 'cp "$BACKUP" "$SETTINGS"; omlx restart >/dev/null 2>&1; log "settings restored"' EXIT
[ -f "$MEM" ] || echo "resident_fraction,footprint_gb,free_pct" > "$MEM"

set_fraction() {  # $1 = resident fraction; 1.0 turns offload off
  python3 - "$SETTINGS" "$MODEL" "$1" <<'EOF'
import json, sys
path, model, frac = sys.argv[1], sys.argv[2], float(sys.argv[3])
d = json.load(open(path))
m = d["models"][model]
m["moe_expert_offload_enabled"] = frac < 1.0
if frac < 1.0:
    m["moe_expert_offload_resident_fraction"] = frac
json.dump(d, open(path, "w"), indent=2)
EOF
}

footprint_gb() {  # physical footprint of the oMLX server process, in GB
  footprint -p "$(pgrep -f omlx-server | head -1)" 2>/dev/null |
    awk '/Footprint:/ {for (i=1; i<NF; i++) if ($i=="Footprint:") {v=$(i+1); u=$(i+2)}
      if (u=="MB") v/=1024; if (u=="KB") v/=1048576; printf "%.1f", v; exit}'
}

for frac in "${FRACTIONS[@]}"; do
  log "resident fraction $frac"
  set_fraction "$frac"
  omlx restart >/dev/null 2>&1
  curl -s -m 5 --retry 60 --retry-delay 2 --retry-connrefused --retry-all-errors -o /dev/null 127.0.0.1:8000/v1/models
  uv run python scripts/bench_endpoint.py --model "$MODEL" --prompt-tokens 200 --max-tokens 32 --runs 1 \
    --label warmup --output /dev/null >/dev/null
  for n in 1000 16000; do
    uv run python scripts/bench_endpoint.py --model "$MODEL" --prompt-tokens "$n" --max-tokens 256 --runs 3 \
      --reasoning-effort off --prompt-file results/fixtures/code_prompt.txt \
      --label "offload-$frac|code" --output "$OUT"
  done
  echo "$frac,$(footprint_gb),$(memory_pressure | tail -1 | grep -oE '[0-9]+%' | tr -d %)" >> "$MEM"
  log "memory: $(tail -1 "$MEM")"
done
