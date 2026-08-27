#!/usr/bin/env bash

set -euo pipefail

REPEATS="${1:?Usage: $0 <repeat-count>}"
MODEL="mlx-community/Qwen3-8B-4bit"
MAX_TOKENS=100
TEMP=0
SEED=42

uv run python -c \
"print(('In Python, explain this codebase design pattern and its tradeoffs. ' * ${REPEATS}))" \
| uv run mlx_lm.generate \
    --model "$MODEL" \
    --max-tokens "$MAX_TOKENS" \
    --temp "$TEMP" \
    --seed "$SEED" \
    --chat-template-config '{"enable_thinking": false}' \
    --prompt -
