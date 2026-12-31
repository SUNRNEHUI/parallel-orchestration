---
name: parallel-orchestration
description: >-
  Orchestrate multi-agent parallel execution, native Plan-to-Wave dispatch, and
  write isolation for complex tasks with >=2 independent slices. Don't use for
  small/coupled edits, broad web research (use deep-research), or branch code
  reviews (use code-review).
---

# Multi-Agent Parallel Orchestration

This skill governs **reuse-first routing, break-even gating, cognitive-tier model selection, native Plan-to-Wave dispatch, and parallel write safety**. Avoid reinventing built-in or installed capabilities.

## 1. Admission Gate & Cold-Start Tax Avoidance

- **Admit only when**: Goals, scope, and any high-risk or billed choices are already aligned, AND the work splits into **>=2 independent, context-heavy slices** or requires multi-wave execution across phases.
- **Keep in the main thread (do NOT split)**: Small edits, tasks completable in 3-5 steps (~2 minutes) in the main thread, strong sequential chains, or tightly coupled edits to the same core files. For simple multi-file reads or searches, use **L0 single-turn parallel tool calls** without spawning subagents.
- **Eliminate Cold-Start Tax**: When slice boundaries are already clear, bundle **read + implement + self-test** into the same slice subagent so it uses its warm context once instead of running a separate scouting wave that forces authors to re-read the codebase. Run an upfront light scouting pass only when you cannot yet determine how to split the work.

## 2. Reuse-First Decision Routing

| Task Shape | Routing Action |
| :--- | :--- |
| Broad multi-angle research or comparisons | Reuse installed research skill if available (e.g. `deep-research` / `research`); otherwise run L1 read-only subagents with distinct angles |
| Branch / PR / diff code review | Reuse installed two-axis review skill if available (e.g. `code-review`); otherwise spawn a fresh read-only reviewer subagent |
| Multi-session spec / issue-tracker / PR codebase pipeline | Reuse installed spec-to-ticket engineering workflow if available; otherwise use Plan-to-Wave below |
| Connected multi-file work without clean independent splits | Stay in the main thread; suggest **Orchestrator** mode if not already active |
| Deep single-point bug, race condition, or hard algorithm | Pause and recommend `/boost` to the user |
| Broad work whose slices must actively negotiate with peers | **Never invoke `swarm` unprompted**; recommend `/swarm` (offer wave-based fallback in this thread if the user prefers not to switch) |
| Multi-day, multi-milestone migration or heavy campaign | Recommend `/teamwork` (offer wave-based fallback in this thread if the user prefers not to switch) |
| **Medium clear parallel work** (2-5 cleanly bounded slices) | **L1 concurrent `invoke_subagent`** (Section 4.1) |
| **Bulk read-only fan-out** (6+ homogeneous audits / extractions) | **L2 `run_workflow`** (Section 5; pair with built-in `run-workflow` skill as needed) |
| **Single-session cross-phase large task** (code or non-code, dependent waves, no issue tracker) | **Plan-to-Wave** using native Plan Artifact (Section 4.2) |

## 3. Cognitive-Tier Model Selection & Dispatch Contract

- **Model tiering (user-approved policy overriding default `inherit`)**:
  - Mechanical scans, extraction, routine checks, bulk read-only fan-out -> `flash` (or `flash_lite` for trivial checks).
  - Architecture derivation, subtle root-cause investigation, critical code implementation, final adversarial review -> `inherit`.
  - Keep `browser` on its default `flash`; never override `/swarm` worker models unprompted.
- **Minimal dispatch contract**: Every subagent brief must include 4 items: **input scope or plan pointer**, **exclusive write boundary (what it must NOT touch)**, **verifiable completion criterion**, and **concise structured return format**.
- **Straggler & circuit-breaker rules**: On multi-track read-only research, if most tracks finish and one stalls, stop waiting and synthesize with noted gaps. Any subagent encountering broken upstream contracts, ambiguous scope, missing authorization, or new billed actions must **pause immediately and return evidence to the main agent**; stop retrying after two consecutive failed attempts on the same approach and re-diagnose root cause.

## 4. Medium Parallel (L1) & Cross-Phase Plan-to-Wave

### 4.1 Medium Parallel (2-5 Slices, No Plan Needed)
When direction, scope, and non-billed boundaries are clear: surface parallel slices in `update_steps`, state the split in one concise sentence, launch concurrent `invoke_subagent` calls in the same turn, then verify integrated results in the main thread before reporting done.

### 4.2 Cross-Phase Large Task (Plan-to-Wave)
1. **Reuse native Plan Artifact (Single Source of Truth)**: If a plan already exists in this session (e.g. from `/plan`), refine it in place; otherwise write `<appDataDir>/brain/<conversation-id>/plan.md` (`UserFacing: true, RequestFeedback: true`) containing 4 sections: **Shared Contracts (including cross-slice format, normalization, and import conventions)**, **Wave 0/1/2 DAG**, **Exclusive Ownership per Slice**, and **Acceptance Criteria**.
2. **Explicit approval gate**: In Always Proceed / Turbo artifact review modes, **end the turn after writing the plan** and wait for user approval or inline comments (unless the user explicitly authorized end-to-end unattended execution). Apply any inline edits to the same `plan.md` before dispatching.
3. **Single approval drives all authorized waves**: Once approved, advance through authorized waves without pausing between waves unless a circuit-breaker triggers.
   - **Wave 0**: Land small shared schemas, public interfaces, or shared config via a single owner (or main agent) and pass baseline checks first.
   - **Wave 1+ Pointer Dispatch**: Launch unblocked slices concurrently; **never paste long chat history**—pass only the absolute `plan.md` path, target section, and exclusive file boundaries. If shared contracts shift during a wave, update `plan.md` before dispatching the next wave.
   - **Wave Gate (merge every wave)**: After a wave returns, inspect diffs, **cross-check every slice's reported risks against sibling slices**, merge into the main workspace, and run cross-slice boundary integration tests before unlocking the next wave.
4. **Final Wave adversarial review & main-agent verification**: After all waves integrate, run an independent read-only review (pass `plan.md` as spec to `code-review` if configured, or launch a fresh clean-context read-only `research` subagent on `inherit` to audit `git diff` against `plan.md`). Fix real defects and **personally execute final build/test verification** in the main thread—subagent self-reports do not count as final acceptance.
5. **Headless / plain CLI fallback**: In CLI environments lacking native Artifacts, `invoke_subagent`, or `run_workflow`, fall back gracefully to an in-chat concise plan and single-thread concurrent tool calls.

## 5. Parallel Write Safety & Safe `run_workflow` Skeleton

- **Disjoint ownership**: Two writing subagents must never edit the same file. Shared configs, public interfaces, entrypoints, lockfiles, and generated files belong to one designated owner.
- **No lock contention**: Never run concurrent subagent builds sharing the same cache/lock (`xcodebuild`, `cargo`, `npm`) or concurrent `git` write operations in the same working tree.
- **Isolated workspace rules (prevent data loss & accidental home cloning)**:
  - Enable `Workspace="share"` or `"branch"` **only when the active workspace is a standalone Git repository** (never on `$HOME`, `/`, or non-repo directories; use `Workspace="inherit"` + disjoint file ownership otherwise).
  - Use `invoke_subagent(Workspace="share"|"branch")` for isolated parallel writes—finished subagents stay `Idle` with intact workspaces so the **main agent inspects diffs, merges, and verifies before calling `kill`** (if `share` is unsupported, fall back immediately to `inherit` on disjoint files).
  - **Never use `run_workflow` for generic isolated code edits**: its `branch`/`share` workspaces are ephemeral and deleted immediately on `await` exit, risking lost edits.
- **Verified `run_workflow` read-only fan-out skeleton (6+ items, dynamic budget + fault isolation)**:

```python
async def run(scope):
    async def safe_check(item):
        try:
            return await agent(
                f"Inspect {item}: <concise check>. Reply concisely.",
                schema={
                    "type": "object",
                    "properties": {
                        "item": {"type": "string"},
                        "status": {"type": "string", "enum": ["ok", "warn", "error"]},
                        "finding": {"type": "string"},
                    },
                    "required": ["item", "status", "finding"],
                },
                role=f"Check {item}",
                type_name="research",
                model="flash",
            )
        except BudgetExceeded:
            raise
        except Exception as e:
            return {"item": str(item), "status": "error", "finding": str(e)}

    results = await parallel(args["items"], safe_check)
    log("tokens:", tokens_used(scope)["total_tokens"])
    return results

out = await with_budget(
    run,
    max_tokens=max(300_000, len(args["items"]) * 100_000),  # total_tokens includes cache_read_tokens
    max_agents=len(args["items"]),
    max_seconds=300,
)
print(out)
```
