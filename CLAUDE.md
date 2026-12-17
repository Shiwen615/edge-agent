# CLAUDE.md

Project rules for Claude Code. Keep this file short; details live in `docs/`.

## What this project is
`edgeagent`: run one LLM (Qwen2.5-3B-Instruct) on dGPU, NPU and CPU of one Windows laptop,
measure latency / memory / energy, run a tool-calling agent on each, and test workload-placement
policies (interactive on GPU, background on NPU). Decisions: `docs/adr/`. Plan: see README.

## Environment (Windows 11, no WSL, no Docker)
- Shell: PowerShell. Python 3.11 in conda env `edge-agent`. Install: `python -m pip install -e ".[dev]"`
- GPU: NVIDIA RTX PRO 1000 Blackwell 8 GB (sm_120) -> llama.cpp **CUDA 13** build only.
- NPU: Intel NPU 3 (13 TOPS) via OpenVINO Model Server `ovms.exe`. NPU models must be INT4 **symmetric**.
- Binaries and models live OUTSIDE the repo; paths come from config / env vars, never hardcoded.

## Commands
- Lint/format: `ruff check . --fix` and `ruff format .`
- Unit tests (no hardware, run by CI): `pytest -m "not hw"`
- Hardware tests (local only, Wen runs them): `pytest -m hw`
- CLI: `edgeagent bench|agent|sched|report --config configs/<name>.yaml`

## Architecture rules
- App code (bench/agent/sched) talks ONLY to the `Backend` interface in `src/edgeagent/backends/base.py`.
  Never import a concrete backend outside `backends/registry.py`.
- All backends are reached through the OpenAI-compatible streaming chat API. Timing (TTFT, tok/s) is
  measured client-side, identically for every backend.
- A new backend = one module implementing `Backend` + registry entry + a YAML config. No core changes.
- Every run writes `results/<UTC timestamp>_<experiment>/` with `manifest.json` (git commit, dirty flag,
  config, driver versions, model SHA-256, device, power state), `raw.jsonl` (one record per request),
  `summary.csv`. Reports are generated from `raw.jsonl` only; never hand-edit results.

## Coding rules
- Type hints on all public functions; small functions; no global state; no `print` in library code (use `logging`).
- Write or update tests in the same change. Unit tests use the fake server in `tests/fakes/`.
- Do not add a dependency without saying why; add it to `pyproject.toml`.
- Never commit models (`*.gguf`, OpenVINO IR), binaries, secrets, or large result files.

## Workflow
- Work on a branch `feat/…`, `fix/…`, `docs/…`; `main` changes only via PR with green CI.
- Conventional Commits (`feat:`, `fix:`, `test:`, `docs:`, `refactor:`, `chore:`).
- One feature per session. Start in plan mode; wait for approval before editing.
- After each step: run ruff + `pytest -m "not hw"`, show the result.
- Anything needing real hardware: give Wen the exact PowerShell command and wait for the output.
- A change to a decision in `docs/adr/` needs a NEW ADR, not an edit of the old one.
