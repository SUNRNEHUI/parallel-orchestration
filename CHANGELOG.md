# Changelog

All notable changes to `parallel-orchestration` will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-12-31

### Added
- **Antigravity Plugin manifest (`plugin.json`) & vector logo (`assets/logo.svg`)**: Ready for one-command installation via `agy plugin install https://github.com/SUNRNEHUI/parallel-orchestration` and validated cleanly under `agy plugin validate --strict`.
- **Two-layer single-hop progressive architecture**:
  - `rules/AGENTS.md`: Minimal always-on routing pointer with near-zero context overhead.
  - `skills/parallel-orchestration/SKILL.md`: Concise single-hop orchestration playbook (~104 lines) covering admission gating, Cold-Start Tax avoidance, reuse-first routing, cognitive-tier model selection, native Plan-to-Wave dispatch, and parallel write safety.
- **Fault-isolated `run_workflow` read-only fan-out skeleton**: Dynamic token budget (`max(300_000, len(items) * 100_000)`), strict `status` enum (`["ok", "warn", "error"]`), and per-item exception isolation preserving `BudgetExceeded` propagation.
- **Static compliance, AST, version-sync & privacy-leak validator (`scripts/validate.py`)** plus GitHub Actions CI (`.github/workflows/validate.yml` and tag-based `.github/workflows/release.yml`).
- **Bilingual documentation**: `README.md` (English) and `README.zh-CN.md` (Simplified Chinese) with Mermaid decision flowcharts and end-to-end empirical results.
