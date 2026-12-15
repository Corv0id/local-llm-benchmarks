# Qwen4-35B-A3B on a 48 GB M5 Pro: oMLX + MTP vs oMLX + DFlash2

Two ways to serve the same model behind the same local server (oMLX), measured three ways: raw speed, a 19-task coding-agent suite, and the Aider Polyglot benchmark.

## TL;DR

| | **A: oMLX + MTP** (MLX 4-bit) | **C: oMLX + DFlash2** (GGUF Q4 via Splash) |
|---|---|---|
| Decode on a code prompt, 1K / 16K / 50K context | 88 / 85 / 77 tok/s | **124 / 119 / 107 tok/s** |
| Prefill on a code prompt, 16K / 50K | 2,580 / 2,496 tok/s | 2,712 / 2,562 tok/s |
| 19 coding tasks via the Pi agent, 3 runs | 57/57 passed, 202 s per run | 57/57 passed, **104 s per run** |
| Aider Polyglot pass@2 (225 exercises) | 61.8% (139) | 62.2% (140) |
| Aider Polyglot time per exercise / full run | 152 s / 9 h 36 min | **98 s / 6 h 15 min** |

- **C decodes 1.4× faster** on real code.
- **C finishes the agent suite 1.9× faster**, with the same pass rate.
- **C runs the full Polyglot benchmark 1.5× faster** (6 h 15 min vs 9 h 36 min) and **scores the same** (62.2% vs 61.8%, one exercise apart).
- **Prefill is close to a tie.**

## What was compared

| | A | C |
|---|---|---|
| Server | oMLX 0.8.6rc2 | oMLX 0.8.6rc2, which runs GGUF through Splash 1.8.1 |
| Weights | `omko-ai/Qwen4-35B-A3B-AppleSilicon-48GB-MLX` (~4-bit MLX, 34.9 GB) | `unsloth/Qwen4-35B-A3B-GGUF` UD-Q4_K_M (32.8 GB) |
| Speculative decoding | Qwen4's built-in MTP head | `incoai/Qwen4-35B-A3B-DFlash2` draft model (754 MB) |
| KV cache | oMLX default | Splash int8 |
| Other | SSD n-gram offload, trust remote code | n/a |

**Hardware:** MacBook Pro, Apple M5 Pro (18-core CPU, 20-core GPU), 48 GB unified memory, macOS 26.6.2.

**Settings shared by every run:**
- temperature 1.0, top_p 0.95, top_k 20, presence penalty 0 (oMLX applies these per model)
- 64K context, 32K max output
- thinking `high` for agent and Polyglot work, `off` for the speed benchmark
- one model loaded at a time, a fresh oMLX restart and an untimed warm-up before each setup

### This is a setup-vs-setup comparison

A and C differ in **two** ways: the speculative-decoding method (MTP vs DFlash2) and the weights file and runtime (MLX 4-bit in MLX vs GGUF Q4 in Splash).
I tried to isolate the method with a control (the same MLX file with DFlash2), but it isn't possible in oMLX 0.8.6rc2. Its Qwen4 model code turns MTP on whenever the weights contain an MTP head. The DFlash2 drafter attaches, but decoding still goes through the MTP path; the server log confirms this.
So the numbers below say which **setup** is faster. They don't say that DFlash2 beats MTP on its own.

Speculative decoding is lossless: the full model verifies every drafted token. Any quality difference between A and C therefore comes from the quantization and runtime, not from MTP or DFlash2.

## Results

### 1. Speed (`scripts/bench_endpoint.py`)
Each data point is 3 runs. Every request gets a unique prefix so the server's prompt cache can't help, max output is 256 tokens, and thinking is off.

There are two prompt types:
- **synthetic:** one English sentence repeated
- **code:** this repo's `bench_endpoint.py` source, repeated to length

Repetitive text makes drafting unrealistically easy, so **the code numbers are the ones to trust**.

| Setup | Prompt | Tokens | TTFT | Prefill tok/s | Decode tok/s |
|---|---|---:|---:|---:|---:|
| A | code | 1,079 | 0.67 s | 1,824 | 88.3 ± 2.3 |
| A | code | 16,036 | 6.21 s | 2,580 | 84.7 ± 3.8 |
| A | code | 49,965 | 20.0 s | 2,496 | 76.9 ± 2.2 |
| C | code | 1,081 | 0.41 s | 2,674 | 124.1 ± 1.1 |
| C | code | 16,038 | 5.91 s | 2,712 | 118.9 ± 5.2 |
| C | code | 49,967 | 19.5 s | 2,562 | 107.4 ± 7.4 |
| A | synthetic | 1,217 | 0.52 s | 2,358 | 94.9 ± 0.4 |
| A | synthetic | 18,717 | 6.89 s | 2,716 | 84.6 ± 3.9 |
| A | synthetic | 58,379 | 22.5 s | 2,595 | 78.8 ± 1.6 |
| C | synthetic | 1,219 | 0.43 s | 2,860 | 155.6 ± 7.4 |
| C | synthetic | 18,719 | 6.80 s | 2,753 | 124.4 ± 5.6 |
| C | synthetic | 58,381 | 22.6 s | 2,578 | 118.4 ± 5.6 |

![Decode speed vs context](charts/decode_vs_context.png)
![Prefill speed vs context](charts/prefill_vs_context.png)

**Memory:** free system memory at the largest context was 24–25% for A and 24–29% for C (`engine-ab-memory.txt`). Both fit in 48 GB with room to spare at about 50K tokens.

**Draft efficiency:** C averaged 5.1 accepted tokens per draft cycle across all of its requests (from the Splash log). A's MTP averaged about 3.3 tokens per cycle with about 88% acceptance on a short code request (from the oMLX log).

### 2. Coding-agent suite (`suite/`, `scripts/run_suite.py`)
- **The tasks:** 19 small Python repos, each with failing unit tests: 5 bug fixes, 5 features, 3 multi-file changes, 2 refactors and 4 hard tasks. Every task has a reference solution, and CI checks that its tests fail on the starting code and pass on the reference.
- **The agent:** the [Pi](https://pi.dev) coding agent ran each task non-interactively in a fresh git repo with thinking `high`.
- **Scoring:** a run passes if the original tests pass after the agent finishes. Test files are restored before checking, and edits to test files are recorded separately.

| Setup | Passed | Test files edited | Timeouts | Mean time for all 19 tasks |
|---|---:|---:|---:|---:|
| A | 57/57 | 0 | 0 | 202 s (runs: 202, 187, 216) |
| C | 57/57 | 0 | 0 | 104 s (runs: 112, 103, 98) |

![Suite wall time](charts/suite_wall_time.png)

Both setups solved everything, so this suite measures **speed at equal quality** but can't separate them on quality. That's what Polyglot is for.

### 3. Aider Polyglot (`benchmarks/run_polyglot.sh`)
- **The benchmark:** all 225 exercises across 6 languages.
- **Settings:** the `diff` edit format, 2 tries, reasoning `high`, one thread.
- **Isolation:** exercises run inside aider's Docker image.

| | A | C |
|---|---:|---:|
| Pass after 1st try | 20.0% | 17.3% |
| **Pass after 2nd try** | **61.8% (139/225)** | **62.2% (140/225)** |
| Well-formed edit responses | 96.0% | 97.3% |
| Malformed responses | 10 | 6 |
| Context window exhausted | 9 | 6 |
| Seconds per exercise | 151.6 | **98.3** |
| Total wall time | 9 h 36 min | **6 h 15 min** |
| Completion tokens generated | 2.71 M | 2.81 M |
| Effective generation rate (completion tokens / wall time) | ~79 tok/s | **~127 tok/s** |

![Polyglot pass rate](charts/polyglot_pass_rate.png)

**Per language (pass after 2nd try):**

| Language | A | C |
|---|---:|---:|
| C++ | 18/26 | 18/26 |
| Go | 22/39 | 25/39 |
| Java | 24/47 | 21/47 |
| JavaScript | 37/49 | 34/49 |
| Python | 22/34 | 22/34 |
| Rust | 16/30 | 20/30 |

**Same quality.**
- Both setups solved 111 exercises, and neither solved 57. A alone solved 28, C alone 29.
- With that many disagreements in each direction, the 0.4-point gap is noise: a McNemar test on 28 vs 29 is nowhere near significant.
- Per-language swings of 3–4 exercises go both ways, so they're also run-to-run variance at temperature 1.0, not a real difference.

**C is faster.** Its 1.5× wall-time advantage over the full benchmark matches the decode-speed gap above. The effective generation rate across all 225 exercises (~79 vs ~127 tok/s) lines up with the code-prompt decode numbers.

### 4. What does a low-memory setup cost? (`benchmarks/run_offload.sh`)
Posts claim Qwen4-35B-A3B "runs in 6–8 GB". Only about 3B parameters are active per token, but the router picks different experts for every token, so all 35B must be reachable. Low-memory setups keep some experts in memory and stream the rest from somewhere else (system RAM on a PC with a small GPU, the SSD on a Mac).

oMLX has this built in as **MoE expert offload**. It keeps a fraction of each layer's experts resident and reads the rest from the SSD on demand. The routing is unchanged, so output quality is the same; only speed changes.

I ran setup A's MLX build with offload off, at 25% resident and at 10% resident. Each configuration got the same code-prompt speed benchmark (3 runs per point). Memory is the oMLX server's physical footprint after the runs.

| Experts in memory | Memory footprint | Free system memory | Decode, 1K / 16K context | Prefill, 1K / 16K | TTFT at 1K |
|---|---:|---:|---:|---:|---:|
| 100% (offload off) | 27 GB | 33% | **90 / 82 tok/s** | 2,062 / 2,664 tok/s | 0.5 s |
| 25% | 20 GB | 50% | 29 / 31 tok/s | 438 / 1,491 tok/s | 2.5 s |
| 10% | 17 GB | 56% | 22 / 22 tok/s | 431 / 1,498 tok/s | 2.5 s |

- **Offload is 3–4× slower.** Decode dropped from about 90 tok/s to 29 (25% resident) and 22 (10% resident).
- **It barely shrinks the footprint.** Even with only 10% of experts resident, oMLX still used 17 GB: the attention layers, embeddings and KV cache stay in memory. Getting to 6–8 GB would take more than expert offload, such as a 2-bit quant.
- **It hammers the SSD.** Each request (prompt plus a 256-token reply) read far more than the model file from the SSD, according to the oMLX log. At 25% resident, the expert cache hit rate was 63–72% and each request read 28–30 GB at 1K context and 41–44 GB at 16K. At 10% resident, the hit rate fell to 45–54% and each request read 43–49 GB at 1K and 64–79 GB at 16K.

**Takeaway:** "fits in 6–8 GB" usually means 6–8 GB of *GPU* memory with the experts in 16–32 GB of system RAM, or SSD streaming at a fraction of the speed. It loads, but it isn't the experience the headline implies. On this Mac the full-speed setup needs about 27–33 GB.

## Limitations
- **One machine, one day, and a small number of runs** for speed (3 per point) and the suite (3 per task).
- **The confound** between method and weights/runtime described above.
- **The suite has a ceiling:** both setups scored 100%.
- **One Polyglot run per setup.** At temperature 1.0, a second run would move each score by a few points; the A/C difference is well inside that.
- **Pre-release software:** oMLX 0.8.6rc2 is a release candidate, and both weight builds are community quantizations that are days old.
- **Low-quantization caveat:** Polyglot scores with 4-bit weights and these sampling settings are not comparable to full-precision leaderboard entries.

## Reproduce
`benchmarks/run_final.sh speed-suite` and `benchmarks/run_final.sh polyglot` rerun everything. Raw data:
- `engine-ab.csv`
- `suite-results.csv`
- `engine-ab-memory.txt`
- `offload.csv`, `offload-memory.csv`, `offload.log`
- `polyglot/<setup>/`
- pilot runs: `engine-ab-pilot.csv`, `suite-pilot.csv`
