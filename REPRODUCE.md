# Reproduction

[← Back to the study summary](README.md)

The repository contains everything needed to rescore the study without running a model: the prompts as run, the aliased synthetic records, the response schema, the model settings, the reference and the raw text of every model answer.

## 1. Replay the scores

From the repository root, with Python 3 and its standard library only:

```bash
python3 -m unittest discover -s tests -v
python3 scripts/replay_scores.py
```

The replay runs both original scorers in score-only mode, in a new temporary directory. It rebuilds the reference and its label audit, compares both with the archived files, and checks the initial-extraction and self-review tables byte for byte. The tables report value-and-status correctness separately from correctness with the required citations. The replay makes no model call.

The response files keep each answer exactly as emitted, with its model, prompt and record identifiers and the elapsed time. Service timestamps, caches, tokenized context and auxiliary generations are not kept. The one truncated answer is kept as emitted.

## 2. Check file integrity

```bash
sha256sum -c SHA256SUMS
```

## 3. Redraw the figures

The figures need Matplotlib 3.10.8:

```bash
python3 -m pip install -r requirements.txt
python3 scripts/draw_methods.py
python3 scripts/render_results.py
```

`render_results.py` first checks the aggregate table, the response counts and the paired identity (after = before + fixed − broke), then writes PNG and SVG files from `results/review_summary.csv`. Tables show percentages to one decimal place; percentage-point differences are computed from the underlying counts, not from rounded percentages.

## 4. Runtime

The recorded runs used Ollama in a local Docker container that already existed on the host, so no container image was built for this study. [`input/models.json`](input/models.json) records the exact model tags, manifest digests and generation settings. The run scripts retain the recorded inference and scoring logic, including their Docker-based connection to Ollama. The extraction runner checks that the detailed template does not hard-code literal resource IDs.

New inference is not needed to check the results, and it may not reproduce the archived answers on other runtimes or hardware. The files in [`containers/`](containers/) are provided for convenience and were not used for the reported runs: a Dockerfile with [`compose.yaml`](compose.yaml), and an Apptainer recipe for systems that use Apptainer instead of Docker. Both pin the Ollama image and disable its cloud features. Keep model weights outside the repository.
