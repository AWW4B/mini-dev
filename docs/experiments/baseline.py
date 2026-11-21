# FILE: docs/experiments/baseline.py
# ROLE: Experiment baseline: one model writes the whole wordfreq project from the spec in a single prompt; the scorer judges it.
# ARCH REF: docs/EXPERIMENTS_RESULTS.md
# OWNS: This experiment script
# DOES NOT OWN: Factory code
# CONNECTS TO (external boundaries only):
#   - imports from src/asf/contracts/budget.py: RunBudget (budget of the single call)
#   - imports from src/asf/m5_shared/gateway/gateway.py: ModelGateway (the same model routes the factory uses)
#   - emits/consumes: none
# INSTRUCTIONS (strict, imperative):
#   1. Implement only this file. If this file's contract with another file must change, stop and report; do not edit the other file.
#   2. Keep every public name and signature declared below exactly as written; they are the contract other files rely on.
#   3. Use only the standard library, the pinned dependencies in pyproject.toml, and the files listed under CONNECTS TO. Ask before adding a dependency.
#   4. Open text files with encoding="utf-8" explicitly.
# FORBIDDEN: shell=True; os.system; hardcoded absolute paths; container runtimes; importing project modules not listed under CONNECTS TO; printing secrets or API keys
# ERRORS: Raise a subclass of asf.contracts.errors.AsfError with an actionable message; never swallow exceptions silently.
# DONE WHEN: (1) it runs as documented in docs/EXPERIMENTS_RESULTS.md. (2) `uv run python scripts/check_headers.py` reports no problem for this file.

"""Single-agent baseline: one model gets the spec in one prompt and writes every file; then the shared scorer judges it.

usage: python baseline.py <role T3|T2> <trial> -> writes the product under $TEMP/baseline_<role>_<trial> and prints JSON metrics
"""
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

from asf.contracts.budget import RunBudget
from asf.m5_shared.gateway.gateway import ModelGateway

role, trial = sys.argv[1], sys.argv[2]
spec = Path(r"X:\University\Semester 7\Agentic AI\Proj\demo-wordfreq\SPEC.md").read_text(encoding="utf-8")
prompt = (
    "You are a software engineer. Build the whole project described below in one answer. For every file write a line "
    "`FILE: <path>` followed by the complete file in one fenced code block. Use only the Python standard library and pytest.\n\n" + spec
)
budget = RunBudget.model_validate({"run_id": "baseline", "max_remote_tokens": 100_000, "max_local_tokens": 100_000, "max_api_spend": 1.0, "max_wall_clock_s": 900, "max_task_nodes": 1})
gateway = ModelGateway("free", budget)
started = time.monotonic()
reply = gateway.model_for(role, purpose="baseline_single_agent").invoke(prompt)
latency = time.monotonic() - started
text = str(getattr(reply, "content", reply))
usage = getattr(reply, "usage_metadata", None) or {}
out = Path(os.environ["TEMP"]) / f"baseline_{role}_{trial}"
if out.exists():
    import shutil

    shutil.rmtree(out)
out.mkdir(parents=True)
files = re.findall(r"FILE:\s*`?([\w./-]+)`?\s*\n```[\w+-]*\n(.*?)```", text, re.S)
for path, body in files:
    target = out / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(body, encoding="utf-8")
scorer = Path(__file__).with_name("score_product.py")
score = json.loads(subprocess.run([sys.executable, str(scorer), str(out)], capture_output=True, text=True, check=False).stdout or "{}")  # noqa: S603 - argument list, our own scorer
print(json.dumps({"role": role, "trial": trial, "tokens_in": usage.get("input_tokens"), "tokens_out": usage.get("output_tokens"), "latency_s": round(latency, 1), "files": [p for p, _ in files], "score": score.get("score"), "own_tests": score.get("own_tests_summary"), "fails": [k for k, v in score.items() if v is False]}))
