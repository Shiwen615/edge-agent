# edgeagent

Run one LLM (Qwen2.5-3B-Instruct) on the dGPU, NPU and CPU of one Windows laptop, measure
latency / memory / energy, run a tool-calling agent on each device, and test workload-placement
policies (interactive work on the GPU, background work on the NPU).

All backends (llama.cpp `llama-server` on the GPU, OpenVINO Model Server on the NPU/CPU) are reached
through the OpenAI-compatible streaming chat API; timing is measured client-side, identically for
every backend. Decisions are recorded in [`docs/adr/`](docs/adr/) — start with
[ADR 0001](docs/adr/0001-project-baseline.md). Project rules for contributors and Claude Code are in
[`CLAUDE.md`](CLAUDE.md).

> Status: P0 (project skeleton). No backends, benchmarks or agent yet.

## Requirements
- Windows 11, PowerShell (no WSL, no Docker)
- Python 3.11 (conda env `edge-agent`)
- Model files and server binaries live outside the repo; their paths come from config / env vars.

## Install
```powershell
conda create -n edge-agent python=3.11
conda activate edge-agent
python -m pip install -e ".[dev]"
pre-commit install
edgeagent --version
```

## Development
| Task | Command |
|---|---|
| Lint (with fixes) | `ruff check . --fix` |
| Format | `ruff format .` |
| Unit tests (no hardware; what CI runs) | `pytest -m "not hw"` |
| Hardware tests (local only) | `pytest -m hw` |
| All pre-commit hooks | `pre-commit run --all-files` |
| CLI | `edgeagent --version` (later: `edgeagent bench\|agent\|sched\|report --config configs/<name>.yaml`) |

Unit tests use a fake OpenAI-compatible streaming server
([`tests/fakes/openai_server.py`](tests/fakes/openai_server.py)), available as the
`fake_openai_server` pytest fixture:

```python
def test_something(fake_openai_server):
    fake_openai_server.config.n_tokens = 5
    fake_openai_server.config.token_delay_s = 0.01
    base_url = fake_openai_server.base_url  # http://127.0.0.1:<port>/v1
```

## Layout
```
src/edgeagent/
  backends/   Backend interface, concrete backends, registry
  bench/      latency / memory / energy benchmarks
  agent/      tool-calling agent
  sched/      workload-placement policies
  report/     reports built from results/*/raw.jsonl
  cli.py      `edgeagent` entry point
tests/
  fakes/      fake OpenAI-compatible server
  unit/       hardware-free tests (CI)
```
