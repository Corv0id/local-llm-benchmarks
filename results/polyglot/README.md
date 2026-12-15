# Aider Polyglot results

Each subfolder holds one full run of the [Aider Polyglot benchmark](https://github.com/Aider-AI/polyglot-benchmark): 225 Exercism exercises in C++, Go, Java, JavaScript, Python and Rust.
The runs were made with `benchmarks/run_polyglot.sh` against a model served by local oMLX on 127.0.0.1:8000.

Every run uses the same settings:
- edit format `diff`
- 2 tries
- 1 thread
- `reasoning_effort: high`
- max output 32,768 tokens
- temperature 1.0, top_p 0.95, top_k 20 (applied by oMLX per model)

Exercises and their tests run only inside aider's `aider-benchmark` Docker image.

Files per run:
- `meta.txt`: the model id, aider and polyglot-benchmark commits, the oMLX version, and the start and finish times
- `stats.txt`: aider's stats report, including `pass_rate_1` and `pass_rate_2`
- `exercises/<language>/<exercise>.json`: per-exercise result records
- `run.log`: the full console log

To reproduce, clone `Aider-AI/aider` and `Aider-AI/polyglot-benchmark` into `~/bench`, run `./benchmark/docker_build.sh` inside `~/bench/aider`, then run:

    benchmarks/run_polyglot.sh <label> <omlx-model-id>
