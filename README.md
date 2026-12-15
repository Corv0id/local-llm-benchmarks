# Local LLM Benchmarks on Apple Silicon

Reproducible benchmarks of local LLM inference on Apple Silicon: serving setups, speculative decoding, coding-agent quality and memory trade-offs.

The project started as a controlled MLX experiment on how prompt/context length affects speed and MLX-reported peak memory for a local 8B model. It has grown into a comparison of how to serve a 35B mixture-of-experts model locally, measured on raw speed, a coding-agent task suite and the Aider Polyglot benchmark.

It is also intended as a foundation for future experiments in local LLM engineering and, eventually, LLM security and AI security.

## Experiments

| # | Experiment | Model | Question | Write-up |
|---|---|---|---|---|
| 2 | Serving setups and MoE offload | Qwen4-35B-A3B (MoE) | MLX + MTP vs GGUF + DFlash2: which is faster, and is quality the same? What does expert offload cost? | [`results/engine-ab.md`](results/engine-ab.md) |
| 1 | Context length | Qwen3-8B (4-bit MLX) | How do prompt length, speed and peak memory interact? | [below](#experiment-1-context-length-with-qwen3-8b) and [`results/benchmark-results.md`](results/benchmark-results.md) |

## Experiment 2: Qwen4-35B-A3B, oMLX + MTP vs oMLX + DFlash2

The full write-up is in [`results/engine-ab.md`](results/engine-ab.md). It compares two ways to serve Qwen4-35B-A3B on a 48 GB M5 Pro: the MLX build with its built-in MTP head, and the Unsloth GGUF with a DFlash2 draft model (run through Splash).

| | MLX + MTP | GGUF + DFlash2 |
|---|---:|---:|
| Decode on code, 1K / 50K context | 88 / 77 tok/s | 124 / 107 tok/s |
| 19-task coding-agent suite | 57/57, 202 s | 57/57, 104 s |
| Aider Polyglot pass@2 (225 exercises) | 61.8% | 62.2% |
| Polyglot full run | 9 h 36 min | 6 h 15 min |

Both score the same; the DFlash2 setup is 1.4–1.9× faster. The two setups differ in both weights/runtime and speculative-decoding method, so this is a setup-vs-setup result. The write-up explains why.

![Decode speed vs context](results/charts/decode_vs_context.png)

![Polyglot pass rate](results/charts/polyglot_pass_rate.png)

### What does a low-memory setup cost?

Posts claim Qwen4-35B-A3B "runs in 6–8 GB". oMLX's MoE expert offload keeps a fraction of each layer's experts in memory and streams the rest from the SSD. Output quality is unchanged; only speed changes.

| Experts in memory | Memory footprint | Decode, 1K / 16K context |
|---|---:|---:|
| 100% (offload off) | 27 GB | 90 / 82 tok/s |
| 25% | 20 GB | 29 / 31 tok/s |
| 10% | 17 GB | 22 / 22 tok/s |

Offload is 3–4× slower, barely shrinks the footprint (attention layers, embeddings and KV cache stay in memory) and reads tens of GB from the SSD per request. On this Mac the full-speed setup needs about 27–33 GB. Details are in [section 4 of the write-up](results/engine-ab.md#4-what-does-a-low-memory-setup-cost-benchmarksrun_offloadsh).

### Reproducing experiment 2

These scripts expect a local oMLX server on 127.0.0.1:8000 with both models installed:

    benchmarks/run_final.sh speed-suite   # speed benchmark + coding-agent suite for both setups
    benchmarks/run_final.sh polyglot      # Aider Polyglot for both setups (needs aider's Docker image)
    benchmarks/run_offload.sh             # MoE expert offload at 100%, 25% and 10% resident

Charts are regenerated with:

    uv run python scripts/plot_engine_ab.py

Raw data (CSV files, logs and per-exercise Polyglot records) is in [`results/`](results/).

## Why This Project Exists

I built this environment to better understand how local LLM inference works in practice, including:

- Running LLMs locally on Apple Silicon
- MLX and Metal-based inference
- Tokenization and context length
- Prompt processing, also called prefill
- Token generation, also called decode
- Quantization
- KV cache and context-related memory costs
- Performance measurement and repeatability
- Reproducible experimental methodology

This benchmark project is infrastructure and learning work. It is not itself an LLM security experiment.

The longer-term goal is to use this local environment as a foundation for experiments involving topics such as prompt injection, jailbreak evaluation, RAG security, and agent/tool security.

## Hardware

- Apple M5 Pro
- 18-core CPU, 20-core GPU
- 48 GB unified memory

## Software Stack

Experiment 1:

- Python 3.12.14
- MLX 0.32.1
- mlx-metal 0.32.1
- MLX-LM 0.31.3
- uv for Python environment and dependency management

Experiment 2:

- oMLX 0.8.6rc2 (OpenAI-compatible local server), running GGUF through Splash 1.8.1
- [Pi](https://pi.dev) coding agent for the task suite
- [Aider](https://github.com/Aider-AI/aider) and the [Polyglot benchmark](https://github.com/Aider-AI/polyglot-benchmark), run inside aider's Docker image

## Experiment 1: Context Length with Qwen3 8B

### Model

- Model: mlx-community/Qwen3-8B-4bit
- Size: 8B parameters
- Quantization: 4-bit MLX quantization

### Benchmark Configuration

Controlled benchmark runs used:

- Temperature: 0
- Seed: 42
- Thinking disabled
- 100 maximum generated tokens for the controlled long-context workloads
- 512 maximum generated tokens for the short coding workload

Thinking was disabled using:

    --chat-template-config '{"enable_thinking": false}'

Prompt length was recorded from the token count reported by MLX-LM after tokenization.

### Key Results

| Workload | Prompt tokens | Prompt processing | Generation | Peak memory |
|---|---:|---:|---:|---:|
| Short coding, run 1 | 51 | 314.530 tok/s | 60.733 tok/s | 4.809 GB |
| Short coding, run 2 | 51 | 378.830 tok/s | 60.584 tok/s | 4.809 GB |
| Synthetic context, run 1 | 7,013 | 1,682.343 tok/s | 48.857 tok/s | 6.296 GB |
| Synthetic context, run 2 | 7,013 | 1,731.308 tok/s | 49.241 tok/s | 6.296 GB |
| Synthetic context, run 1 | 14,013 | 1,549.363 tok/s | 40.618 tok/s | 7.308 GB |
| Synthetic context, run 2 | 14,013 | 1,549.952 tok/s | 40.586 tok/s | 7.308 GB |

### Observations

Within this specific benchmark configuration:

- MLX-reported peak memory increased as the tested synthetic context increased.
- Generation throughput decreased from approximately 49 tok/s at approximately 7K prompt tokens to approximately 41 tok/s at approximately 14K prompt tokens.
- Peak memory was identical across the two runs at each tested long-context size.
- Generation throughput was closely reproduced across repeat runs.
- Prompt-processing throughput showed some run-to-run variation at approximately 7K tokens.

The results are consistent with longer context introducing additional inference resource costs beyond the model weights alone.

This experiment does not independently measure the KV cache. The reported peak memory includes the total memory reported by MLX-LM during each run and should not be interpreted as a direct measurement of KV cache size.

### Methodology

The long-context workload used synthetic repeated text:

    In Python, explain this codebase design pattern and its tradeoffs.

The sentence was repeated:

- 500 times for the approximately 7K-token workload
- 1000 times for the approximately 14K-token workload

This provided controlled prompt lengths for observing performance and memory behavior.

The experiment measures local inference performance and reported memory behavior. It does not evaluate long-context reasoning quality or represent every type of real-world document.

Detailed methodology, individual runs, excluded exploratory runs, and limitations are documented in:

- [Detailed benchmark results](results/benchmark-results.md)

### Reproducibility

The project uses uv and includes:

- pyproject.toml
- uv.lock
- .python-version

The exact benchmark configuration and individual measurements are preserved in the results documentation.

The controlled long-context workloads can be rerun with the benchmark script below.

#### Running the Context Benchmark

The synthetic context benchmark can be reproduced with:

    ./benchmarks/run_context_benchmark.sh 500

This generates the repeated-text workload used for the approximately 7K-token benchmark.

For the approximately 14K-token workload:

    ./benchmarks/run_context_benchmark.sh 1000

The script uses the controlled benchmark configuration:

- Model: mlx-community/Qwen3-8B-4bit
- Maximum generated tokens: 100
- Temperature: 0
- Seed: 42
- Thinking: disabled

The exact prompt token count should be taken from the MLX-LM output for each run.

The short coding workload can be reproduced with:

    ./benchmarks/run_short_coding_benchmark.sh

#### Regenerating the Charts

Charts are generated from `results/benchmark-results.csv`:

    uv run python scripts/plot_results.py

![Context length vs peak memory](results/charts/context_vs_peak_memory.png)

![Context length vs generation speed](results/charts/context_vs_generation_speed.png)

### Limitations

These measurements apply only to this specific experiment:

- One hardware configuration
- One model
- One quantization
- One MLX/MLX-LM software configuration
- Synthetic repeated-text long-context workloads
- Two runs at each tested long-context size

The results should not be generalized to all models, quantizations, runtimes, or Apple Silicon machines.

## Project Structure

    .
    ├── README.md
    ├── pyproject.toml
    ├── uv.lock
    ├── benchmarks/
    │   ├── run_context_benchmark.sh       # experiment 1
    │   ├── run_short_coding_benchmark.sh  # experiment 1
    │   ├── run_final.sh                   # experiment 2: speed, suite, Polyglot
    │   ├── run_polyglot.sh
    │   └── run_offload.sh
    ├── scripts/
    │   ├── plot_results.py                # experiment 1 charts
    │   ├── bench_endpoint.py              # OpenAI-compatible endpoint speed benchmark
    │   ├── run_suite.py                   # coding-agent suite runner
    │   └── plot_engine_ab.py              # experiment 2 charts
    ├── suite/tasks/                       # 19 coding tasks with failing tests
    ├── tests/
    └── results/
        ├── benchmark-results.csv / .md    # experiment 1
        ├── engine-ab.md                   # experiment 2 write-up
        ├── engine-ab.csv, suite-results.csv, offload.csv, ...
        ├── polyglot/
        └── charts/

The tests check the endpoint benchmark, the chart script and that every suite task fails on its starting code and passes on its reference solution:

    uv run python -m unittest discover tests

## Future Work

Potential next steps include:

- Additional controlled inference experiments
- Local LLM security experiments
- Prompt injection evaluation
- Jailbreak evaluation
- RAG security experiments
- Agent and tool security experiments

## Scope

This repository documents a reproducible engineering and learning project. It is not presented as novel scientific research or as a comprehensive benchmark of Apple Silicon or large language model performance.
