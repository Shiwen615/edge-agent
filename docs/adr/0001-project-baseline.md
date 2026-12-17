# ADR 0001: Project baseline

- Status: Accepted
- Date: 2026-12-17

## Context
Personal project on an HP ZBook Fury G1i 16 (Core Ultra 7 255HX with Intel NPU 3 at 13 TOPS,
NVIDIA RTX PRO 1000 Blackwell 8 GB, 32 GB RAM, Windows 11). WSL is not available. Drivers:
NVIDIA 596.58 (CUDA 13.2), NPU 32.0.100.4841. Confirmed not to involve company matters.
Time budget: about 2 hours per day, about 16 sessions.

## Decisions
1. Model: Qwen2.5-3B-Instruct on all devices. NPU version exported locally as OpenVINO INT4
   symmetric. If export or NPU compile fails, fall back to an official OpenVINO NPU model (new ADR).
2. Backends: GPU = llama.cpp `llama-server` CUDA 13 build (Q4_K_M, Q8_0, F16);
   NPU = OpenVINO Model Server `ovms.exe` on Windows (INT4); CPU = OVMS or llama.cpp CPU (INT4).
3. One interface: all apps use the OpenAI-compatible streaming chat API through a `Backend`
   abstraction; metrics are computed client-side.
4. Memory: GPU via NVML (dedicated VRAM); NPU/CPU via server process memory (psutil).
   Reported separately, not compared directly.
5. Energy: GPU power via NVML; whole-system power via battery discharge rate on battery,
   minus idle baseline.
6. Success criterion: "NPU is only suitable for background work" is an acceptable result.
7. Tooling: conda (Python 3.11), pyproject.toml, ruff, pytest, pre-commit, GitHub Actions.
8. Process: private GitHub repo `edge-agent` (public after a review for company info);
   one Issue per phase, one PR per feature, Conventional Commits, ADRs for decisions.
9. Roles: Claude Code writes code; Wen runs hardware steps, verifies and reviews.

## Out of scope
Training or fine-tuning, WSL/Docker, iGPU (possible later backend).

## Consequences
- Every result is traceable to a commit, config, driver and model hash.
- NPU prompt limit (default 1024 tokens) makes context management a required agent feature.
- Adding a backend does not touch app code.
