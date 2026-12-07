#!/usr/bin/env bash

set -euo pipefail

MODEL="mlx-community/Qwen3-8B-4bit"
MAX_TOKENS=512
TEMP=0
SEED=42
PROMPT="Write a Python function merge_intervals(intervals: list[list[int]]) -> list[list[int]] that merges all overlapping intervals and returns them sorted by start. Include a short docstring and an example."

uv run mlx_lm.generate \
    --model "$MODEL" \
    --max-tokens "$MAX_TOKENS" \
    --temp "$TEMP" \
    --seed "$SEED" \
    --chat-template-config '{"enable_thinking": false}' \
    --prompt "$PROMPT"
