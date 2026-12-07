# Local LLM Benchmark Results

## Experiment Scope

This document records a small, reproducible local LLM inference experiment.

The goal was to observe how prompt/context length affected:

- Prompt processing throughput
- Generation throughput
- MLX-reported peak memory

The experiment was performed on one Apple Silicon machine using one model, one quantization, and one MLX software configuration. The results should not be generalized to all models, quantizations, runtimes, or Apple Silicon systems.

## Hardware

- Chip: Apple M5 Pro
- GPU: 20-core
- Unified memory: 48 GB

## Software Environment

- Python: 3.12.14
- MLX: 0.32.1
- mlx-metal: 0.32.1
- MLX-LM: 0.31.3
- Environment manager: uv

## Model

- Model: mlx-community/Qwen3-8B-4bit
- Model size: 8B parameters
- Quantization: 4-bit MLX quantization

## Controlled Inference Configuration

For the controlled benchmark runs:

- Temperature: 0
- Seed: 42
- Thinking disabled with:

    --chat-template-config '{"enable_thinking": false}'

The controlled long-context benchmarks used:

    --max-tokens 100

Prompt length was reported by MLX-LM after tokenization and is therefore recorded as the measured prompt token count rather than an estimate based on source text length.

## Metrics

### Prompt processing throughput

Prompt processing throughput measures how quickly the model processes the input prompt. This phase is also commonly called prefill.

### Generation throughput

Generation throughput measures how quickly the model generates output tokens after processing the prompt. This phase is also commonly called decode.

### Peak memory

Peak memory is the peak memory value reported by MLX-LM during the run. This experiment does not independently isolate model weights, KV cache memory, temporary buffers, or other individual memory components.

## Workloads

### Short coding workload

A short software-engineering prompt asked the model to implement a Python merge_intervals function:

    Write a Python function merge_intervals(intervals: list[list[int]]) -> list[list[int]] that merges all overlapping intervals and returns them sorted by start. Include a short docstring and an example.

It was run with `benchmarks/run_short_coding_benchmark.sh` using `--max-tokens 512`. The model stopped on its own after 360 tokens in both runs.

### Synthetic context-scaling workload

Long prompts were created by repeating the following text:

    In Python, explain this codebase design pattern and its tradeoffs.

The sentence was repeated 500 times for the approximately 7K-token workload and 1000 times for the approximately 14K-token workload.

This synthetic workload was intended to provide controlled context lengths for measuring inference resource behavior. It does not measure long-context reasoning quality or represent every type of real-world long document.

## Repeatability

The short coding, approximately 7K-token and approximately 14K-token workloads were each run twice using the same benchmark configuration.

Individual verified runs are preserved separately in the results below rather than being replaced by averages.

## Valid Benchmark Runs

| Workload | Prompt tokens | Run | Prompt processing (tok/s) | Generated tokens | Generation (tok/s) | Peak memory (GB) |
|---|---:|---:|---:|---:|---:|---:|
| Short coding | 51 | 1 | 314.530 | 360 | 60.733 | 4.809 |
| Short coding | 51 | 2 | 378.830 | 360 | 60.584 | 4.809 |
| Synthetic context | 7013 | 1 | 1682.343 | 100 | 48.857 | 6.296 |
| Synthetic context | 7013 | 2 | 1731.308 | 100 | 49.241 | 6.296 |
| Synthetic context | 14013 | 1 | 1549.363 | 100 | 40.618 | 7.308 |
| Synthetic context | 14013 | 2 | 1549.952 | 100 | 40.586 | 7.308 |

## Notes on the Results

The short coding workload is included as a practical short-context measurement. It used a different prompt and generated 360 tokens, so it should not be interpreted as a perfectly controlled context-scaling comparison with the synthetic 7K and 14K workloads.

With only 51 prompt tokens, prompt processing finishes in a fraction of a second, so its throughput figure is sensitive to fixed overheads and varied noticeably between runs (314 vs 379 tok/s). Generation throughput and peak memory were consistent across both runs.

The 7K and 14K synthetic workloads used the same prompt construction method, deterministic inference settings, and a maximum generation length of 100 tokens.

At both tested context sizes, the two runs reported identical peak memory and closely matching generation throughput. Prompt-processing throughput was nearly identical at approximately 14K tokens and varied by about 3% at approximately 7K tokens.

The results show an observed increase in MLX-reported peak memory and a decrease in generation throughput as the tested synthetic context increased from approximately 7K to 14K tokens.

This experiment does not isolate the KV cache from other sources of runtime memory usage. The observed memory increase should therefore be interpreted as total MLX-reported peak memory for the benchmark configuration, not as a direct measurement of KV cache size.

## Excluded Exploratory Runs

An earlier attempt to run the synthetic long-context benchmark used `python` instead of `uv run python`. The shell returned `command not found`, so the intended long prompt was not generated and MLX-LM processed only 12 prompt tokens. That run is excluded from the benchmark dataset.

An earlier short coding run (62 prompt tokens, 182 generated tokens) was replaced because its exact prompt was not recorded and it could not be reproduced.

Earlier exploratory runs also allowed Qwen3 thinking output or used different generation settings. Those runs were useful for investigating the model and chat-template configuration but are excluded from the controlled benchmark dataset.

## Limitations

- One model was tested.
- One quantization was tested.
- One MLX/MLX-LM software configuration was tested.
- One hardware configuration was tested.
- The long-context workload used synthetic repeated text.
- Only two runs were performed at each tested long-context size.
- The experiment measures performance and reported memory behavior, not response quality or long-context reasoning accuracy.

These results are best interpreted as measurements of this specific local inference configuration rather than general performance claims about all LLMs or Apple Silicon systems.
