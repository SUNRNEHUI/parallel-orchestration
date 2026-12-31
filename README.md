# Parallel Orchestration

English | [简体中文](README.zh-CN.md)

A lightweight, progressive **Antigravity Plugin** (and open [Agent Skills](https://agentskills.io/) package) that gives coding and knowledge-work agents a battle-tested decision layer for **multi-agent parallel execution, native Plan-to-Wave dispatch, write isolation, and fault-isolated read-only workflow fan-out**—without reinventing built-in platform features or bloating every conversation turn.

---

## Why This Exists

Out of the box, modern agent platforms already ship strong building blocks (subagents, dynamic workflows, native plans, Orchestrator mode, `/boost`, `/swarm`, `/teamwork`), yet everyday runs still hit four recurring failure modes:

1. **Routing variance**: Agents either brute-force wide parallel tasks serially, or spawn expensive subagents for tiny 2-minute tasks and pay the **Cold-Start Tax**.
2. **Quota burn from blind model inheritance**: Subagents default to inheriting flagship reasoning models even for mechanical scans or bulk read-only audits.
3. **Parallel write hazards**: Uncoordinated writers collide on shared configs/lockfiles, run concurrent builds against shared caches, accidentally target non-repo `$HOME` workspaces with `branch`/`share`, or lose edits inside ephemeral `run_workflow` worktrees.
4. **Cross-slice integration blind spots**: Individual slices can pass every unit test while breaking on cross-slice boundaries (e.g., timestamp normalization vs. lexicographical sorting, or mixed import styles).

**Parallel Orchestration** solves only the thin missing coordination layer (~20% gap) while routing ~80% of work directly to native tools and any specialized skills you already have installed.

---

## Architecture & Decision Tree

- **Two-Layer Single-Hop Progressive Design**:
  1. `rules/AGENTS.md` (~700 bytes always-on pointer) gates admission with near-zero context overhead.
  2. `skills/parallel-orchestration/SKILL.md` (~105 lines, single `read_file` hop—no multi-turn reference chain latency) loads only when a task genuinely qualifies for parallel or multi-wave orchestration.
- **Complements Orchestrator Mode**: Use Antigravity's native **Orchestrator** (strong planner + fast executor in one warm thread) for ~70% connected multi-file work with zero cold-start tax; let this plugin orchestrate the remaining ~30% genuinely parallel or cross-phase work.

```mermaid
flowchart TD
    Start["Incoming Task"] --> Q1{"Goals, scope, risk & billing aligned?"}
    Q1 -- "No" --> Align["Align options first (suggest /plan or /grill-me)"]
    Q1 -- "Yes" --> Q2{"Splits into >=2 heavy independent slices or waves?"}
    Q2 -- "No: small / coupled / <=2 min" --> Single{"Task shape?"}
    Single -- "Quick / multi-file read" --> L0["L0: Main thread + single-turn parallel tool calls"]
    Single -- "Connected multi-file dev" --> Orch["Main thread (suggest Orchestrator mode)"]
    Single -- "Deep single-point bug/algo" --> Boost["Recommend /boost"]

    Q2 -- "Yes" --> Q3{"Matches specialized skill or heavy orchestrator?"}
    Q3 -- "Broad research / branch review" --> Reuse["Reuse installed skill (deep-research / code-review)"]
    Q3 -- "Peer-negotiating broad work" --> Swarm["Recommend /swarm (never invoke unprompted)"]
    Q3 -- "Multi-day milestone campaign" --> TW["Recommend /teamwork"]

    Q3 -- "Parallel / Wave execution" --> Q4{"Execution tier?"}
    Q4 -- "2-5 clear slices" --> L1["L1: Concurrent invoke_subagent (read+edit+test bundled)"]
    Q4 -- "6+ read-only checks" --> L2["L2: run_workflow (flash + dynamic budget + fault isolation)"]
    Q4 -- "Cross-phase dependent waves" --> Wave["Plan-to-Wave: Native plan.md -> Approve -> Pointer Dispatch -> Wave Gate -> Final Review"]
```

---

## Installation

### Option 1: One-Command Install in Antigravity (Recommended)

Installs both the thin always-on routing rule (`rules/AGENTS.md`) and the progressive skill (`skills/parallel-orchestration/SKILL.md`) with zero manual edits to your `GEMINI.md`:

```bash
agy plugin install https://github.com/SUNRNEHUI/parallel-orchestration
```

Disable or uninstall cleanly at any time via `/plugin` or `agy plugin disable parallel-orchestration`.

### Option 2: Manual / Cross-Tool Agent Skills Install

Copy `skills/parallel-orchestration/` into your personal or project skills directory:

- **Antigravity (App + CLI + IDE)**: `~/.gemini/config/skills/parallel-orchestration/`
- **Cross-tool Agent Skills**: `~/.agents/skills/parallel-orchestration/` or `<repo>/.agents/skills/parallel-orchestration/`

Optionally add the concise routing snippet from [`rules/AGENTS.md`](rules/AGENTS.md) to your global `GEMINI.md` / `AGENTS.md`.

---

## Key Safeguards (Verified End-to-End)

Every guardrail in `SKILL.md` was empirically stress-tested in an isolated end-to-end simulation:

| Mechanism Tested | Empirical Result |
| :--- | :--- |
| **Cognitive-tier model selection** (`flash` vs. `inherit`) | Clear/mechanical slice on `flash` finished in **~18s** (8/8 tests green); deeper edge-case slice on `inherit` took **~1m45s** (11/11 tests green), confirming ~5x latency gain when routing routine slices to `flash`. |
| **L2 `run_workflow` fault isolation + dynamic budget** | 6-item parallel read-only fan-out with 1 real injected `WorkflowError` finished in **6s** (~89k total tokens including cache reads): `safe_check` isolated the failure with **0 cascading cancellations** across the other 5 workers. |
| **Strict enum schema** | Locking `"status": {"type": "string", "enum": ["ok", "warn", "error"]}` eliminates synonym drift (`success`/`done`/`complete`) across parallel workers. |
| **Final Wave independent adversarial review** | Caught a real high-severity cross-slice timestamp ordering bug and an import-style split **even after 21/21 slice + happy-path integration tests passed**, proving the necessity of Wave Gate risk cross-checks and clean-context final review. |
| **Workspace isolation safety** | Explicitly forbids `Workspace="share"|"branch"` on `$HOME`, `/`, or non-Git directories, and forbids using ephemeral `run_workflow` worktrees for generic code edits. |

---

## Local Validation

Run the bundled static, AST, and privacy-leak checks:

```bash
python3 scripts/validate.py
```

If you have Antigravity CLI installed, also run the official strict plugin validator:

```bash
agy plugin validate --strict .
```

---

## License

[MIT](LICENSE)
