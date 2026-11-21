<!--
FILE: docs/EXPERIMENTS_RESULTS.md
ROLE: Experiments and results of the AI Software Factory on the wordfreq task: setup, per-run numbers, single-agent baselines and conclusions.
ARCH REF: M1-M5; docs/FIRST_REAL_RUN.md
OWNS: The experiment record and its numbers
DOES NOT OWN: Code, the execution plan
CONNECTS TO (external boundaries only):
  - imports from none: none
  - emits/consumes: none
INSTRUCTIONS (strict, imperative):
  1. Implement only this file. If this file's contract with another file must change, stop and report; do not edit the other file.
  2. Keep every public name and signature declared below exactly as written; they are the contract other files rely on.
  3. Use only the standard library, the pinned dependencies in pyproject.toml, and the files listed under CONNECTS TO. Ask before adding a dependency.
  4. Open text files with encoding="utf-8" explicitly.
FORBIDDEN: shell=True; os.system; hardcoded absolute paths; container runtimes; importing project modules not listed under CONNECTS TO; printing secrets or API keys
ERRORS: Raise a subclass of asf.contracts.errors.AsfError with an actionable message; never swallow exceptions silently.
DONE WHEN: (1) `uv run python scripts/check_headers.py` reports no problem for this file.
-->

# Experiments and results

## 1. Setup

| item | value |
|---|---|
| Task | `wordfreq`: a small Python CLI. 3 numbered requirements in `SPEC.md` (a `top_words` function with 5 rules, a `main` CLI with a positional path, `--top N` and exit code 2 for a missing file, and tests). Intake expands the spec into 23 traced requirement ids. |
| Hardware | One Windows 11 laptop. Local models served by llama.cpp. |
| T1 (local) | qwen3-1.7B: rubric scoring, failure classification, compaction |
| T2 (local) | qwen2.5-coder-7B-instruct Q4_K_M: first-attempt coder |
| reviewer (remote) | gpt-oss-20b on Groq free tier: help-ladder rung 2 (coder on attempt 2) |
| T3 (remote) | gpt-oss-120b on Groq free tier (Gemini as fallback): planner, test author, decision agent, supervisor, spec reviewer, help-ladder rung 3 |
| Money spent | $0 (free tiers and local models only) |
| Measurement | Every number comes from the run's own trace (`.factory/logs/trace.jsonl`: one event per model call with role, provider, tokens in and out, latency). Product quality uses one fixed scorer (`docs/experiments/score_product.py`, 10 checks taken from the spec), applied the same way to every system. |

## 2. Pipeline evolution across real runs (autonomous mode, free profile)

Each run started from a clean copy of the demo project. Between runs, the failures the trace showed were fixed in code. Token columns are the sums of all model calls in the run.

| run | change made before this run | status | tasks verified | total tokens | planner split calls | share of tokens spent coding |
|---|---|---|---|---|---|---|
| A1 | autonomous decisions and report | FAILED: the decision model rejected the plan; 0 tasks | 0 / 0 | 19,806 | 0 | 0 % |
| A2 | a model objection no longer ends the run | stopped by me: idle for 23 min (escalation answers were never applied) | 1 (task count not kept) | not kept (the next reset wiped the trace) | n/a | n/a |
| A3 | escalation answers applied; a run stuck behind abandoned tasks ends | FAILED | 0 / 30 | 116,089 | 63 | 2.3 % |
| A4 | tiny tasks become leaves; stuck check | FAILED | 1 / 6 | 68,560 | 6 | 49.9 % |
| A5 | a coder that gives up climbs the help ladder | FAILED | 2 / 8 | 227,707 | 4 | 79.4 % |
| A6 | fenced-block file writes, one tech stack and an import gate, spec wording for the test author | FAILED | 1 / 5 | 75,122 | 0 | 76.2 % |
| **A7** | tests run after every write; out-of-turns climbs the ladder; coders see the user's spec | **DONE** | **9 / 9** | **268,759** | **0** | **79.5 %** |

Reading the table:
- Coordination overhead (planning, critique, splitting, rubric, test authoring, compaction) fell from 97.7 % of all tokens (A3) to 20.5 % (A7).
- Wasted decomposition fell from 63 split calls to 0. In A3 the planner kept splitting 300 to 600-token tasks, and the validator rejected every proposal.
- The A1 to A6 failures were orchestration bugs (deadlocks, dropped answers, ladder never reached, broken JSON salvage), not model ability. Each one is visible in that run's trace.

## 3. The successful run (A7) in detail

| metric | value |
|---|---|
| Status | DONE: root integrated, 9 of 9 tasks verified (7 leaf tasks plus 2 roots, including one re-plan round after final acceptance found untraced requirements) |
| Wall clock | 9 min 02 s |
| Model calls | 94 |
| Tokens | 268,759 (225,599 in, 43,160 out) |
| On local free hardware | 145,272 tokens (54 %): T2 coder 140,691, T1 4,581 |
| Remote (Groq free tier) | 123,487 tokens (46 %): T3 50,594, reviewer (20B) 72,893 |
| Coder attempts | 10: 7 first attempts and 3 second attempts |
| First-attempt success of the local 7B coder | 4 of 7 leaf tasks (57 %) |
| Help ladder | 3 tasks failed with the 7B and were rescued by the 20B on attempt 2 (3 of 3). The 120B coder was never needed. |
| Decisions taken without a person | 6, each recorded with who decided and why (plan approvals by the model; contract-version questions) |
| Rate limits | 35 HTTP 429 responses, absorbed by key rotation and fallback without failing the run |
| Coder turns | 57 (37 tool calls, 9 done, 11 blocked; refused blocks were pushed back) |

Tokens by role and purpose in A7:

| role | purpose | calls | tokens |
|---|---|---|---|
| T2 (local 7B) | code_step | 39 | 140,691 |
| reviewer (20B) | code_step | 21 | 72,893 |
| T3 (120B) | plan | 11 | 28,313 |
| T3 (120B) | plan_critique | 8 | 14,165 |
| T3 (120B) | acceptance_tests | 4 | 8,116 |
| T1 (local 1.7B) | compaction | 4 | 2,892 |
| T1 (local 1.7B) | rubric | 7 | 1,689 |

## 4. Baseline comparison: the factory against one model in one prompt

Single-agent baseline (`docs/experiments/baseline.py`): one model gets the same `SPEC.md` in one prompt and writes every file. Three trials per model. All products are judged by the same scorer.

| system | trials | spec score (out of 10) | tokens per product | remote tokens | wall clock |
|---|---|---|---|---|---|
| Single-shot gpt-oss-120b | 3 | 9, 10, 9 (mean 9.33) | 2,907 / 2,516 / 2,409 (mean 2,611) | mean 2,611 | 6 to 8 s |
| Single-shot qwen2.5-coder-7B (local) | 3 | 7, 7, 6 (mean 6.67) | 1,294 / 1,200 / 1,104 (mean 1,199) | 0 | 23 to 29 s |
| Factory, A7 (7B coder, 20B/120B helpers) | 1 | 8 | 268,759 | 123,487 | 9 min |

What each system missed:
- **120B single shot:** in 2 of 3 trials its own tests could not import the package (no path setup for the `src` layout). All behaviour checks passed.
- **7B single shot:** the alphabetical tie-break was wrong, and the CLI did not take a positional path, in all 3 trials. One trial's own tests failed.
- **Factory A7:** all 6 `top_words` checks passed and its 15 tests pass. The CLI took `--file PATH` instead of a positional path, because the planner's contract said so and the tests followed the contract. The new spec-review step (120B compares the product with the spec; code keeps only findings citing a real requirement and file) flagged exactly this deviation afterwards. The missing-file check passed only because argparse exits with code 2.

## 5. Results

1. **Efficiency (worse).** On this small, fully specified task, the multi-agent factory used about 103 times the tokens of a single 120B call (268,759 vs 2,611), about 47 times the remote tokens (123,487 vs 2,611), and about 77 times the wall clock.
2. **Quality against the large model (not better).** 8/10 vs a mean of 9.33/10.
3. **Quality against the small model (better).** The factory raised the 7B from 6.67/10 to 8/10. It also produced a runnable test suite in a `src` layout, which the 120B single shot did not in 2 of 3 trials.
4. **Where the tokens go.**
   - 79.5 % of A7's tokens were coding turns: the per-turn tool loop resends the growing transcript.
   - 54 % ran on free local hardware.
   - Orchestration overhead fell from 97.7 % (A3) to 20.5 % (A7) through deterministic rules.
5. **Help ladder.** It rescued 3 of 3 tasks the 7B failed, and only the 20B rung was needed. Escalating the model only on failure kept 120B coding tokens at 0.
6. **Transparency.**
   - Every run, failed or not, ended with `REPORT.md` (cause, probable fix and evidence per failed task), the list of autonomous decisions and their reasons, `SUPERVISOR.md` (recurring causes counted by code; agent proposals kept only when their evidence is in the facts) and `product.zip`.
   - Before the report was fixed, it once claimed "every task is verified" for a run with no tasks. That was corrected.

**Conclusion.** For a task that fits in one prompt, one call to a strong model is far cheaper and at least as good. The factory's value on this task is limited to:
- making a small local model usable (+1.33 points);
- a verified, runnable test suite;
- an honest account of every step.

Its advantages for tasks too large for one context (decomposition, per-task verification) are untested here.

## 6. Engineering findings (each one seen in a trace, fixed, and covered by a test)

| finding (run) | effect before the fix | fix |
|---|---|---|
| An accepted larger leaf was ignored by the scheduler (manual run 9) | the run idled | `reopen` an escalated task |
| An accepted answer was applied on every tick (manual run 12) | the task was reopened about 70 times | each answer is applied once per process |
| Escalation answers were never read (A2) | 23-minute deadlock | escalation answers are applied (abandon or retry) |
| Rubric risk forced splits of tiny tasks (A3) | 63 rejected split proposals, 2.3 % coding | tasks of at most 15 % of the context window are leaves |
| A coder that gave up escalated at once (A4) | the help ladder was never used | retry until the last attempt |
| Code inside JSON strings (A5) | syntax errors; a stray `"}` written into a file | the file goes in a fenced block after the JSON (aider "whole" format) |
| No shared tech stack (A5 review) | each agent could choose libraries | `stack.json` derived from the spec, in every prompt, enforced by an import gate |
| Tests invented formats (A5) | no model could pass them | the spec's own words go to the test author; a suspect-test diagnosis (CodeT idea) |
| The coder never ran tests (A6) | 12 rewrites, then out of turns | tests run automatically after every write |
| The tests followed the contract, not the spec (A7) | a passing product deviated from the spec | the 120B spec review in `REPORT.md` |

## 7. Threats to validity

- **One factory run per configuration (n = 1).** Model outputs vary between runs; the baselines have only 3 trials each.
- **One task, and a small one.** It fits in a single prompt, which favours the single-shot baseline.
- **The scorer** was written after seeing the earlier products, but it was fixed before the baselines ran and is applied identically to every system.
- **Free-tier rate limits** (35 HTTP 429 responses in A7) and local GPU speed affect wall-clock numbers.
- **Token counts include resent context.** The factory's tool loop resends the transcript each turn, so its tokens partly measure context re-reading.

## 8. Next experiments

1. Repeat the A7 configuration 5 times; report the mean and spread of score, tokens and wall clock.
2. Use a larger spec (several modules, more than one context window) where a single prompt cannot hold the project. This is the case decomposition is meant for.
3. Run the factory with the 120B as the only coder, to separate the effect of orchestration from the effect of the model.
4. Run ablations: help ladder off, auto-test-after-write off, stack gate off, spec words off, each measured in score and tokens.
5. Reduce coding tokens: send diffs or file summaries instead of the full transcript each turn.

## 9. Reproducing

- **Factory run:** `factory autopilot --profile free` in the demo project. Results land in `.factory/deliver/` as `REPORT.md`, `SUPERVISOR.md`, `product.zip` and `decisions.jsonl`. The trace is `.factory/logs/trace.jsonl`.
- **Baselines:** `uv run python docs/experiments/baseline.py T3 1`. Replace `T3` with `T2` for the local 7B.
- **Scoring a product:** `uv run python docs/experiments/score_product.py <product folder>`.
