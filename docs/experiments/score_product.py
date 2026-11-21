# FILE: docs/experiments/score_product.py
# ROLE: Experiment scorer: fixed, independent spec checks applied identically to every system's wordfreq product.
# ARCH REF: docs/EXPERIMENTS_RESULTS.md
# OWNS: This experiment script
# DOES NOT OWN: Factory code
# CONNECTS TO (external boundaries only):
#   - imports from none: none
#   - emits/consumes: none
# INSTRUCTIONS (strict, imperative):
#   1. Implement only this file. If this file's contract with another file must change, stop and report; do not edit the other file.
#   2. Keep every public name and signature declared below exactly as written; they are the contract other files rely on.
#   3. Use only the standard library, the pinned dependencies in pyproject.toml, and the files listed under CONNECTS TO. Ask before adding a dependency.
#   4. Open text files with encoding="utf-8" explicitly.
# FORBIDDEN: shell=True; os.system; hardcoded absolute paths; container runtimes; importing project modules not listed under CONNECTS TO; printing secrets or API keys
# ERRORS: Raise a subclass of asf.contracts.errors.AsfError with an actionable message; never swallow exceptions silently.
# DONE WHEN: (1) it runs as documented in docs/EXPERIMENTS_RESULTS.md. (2) `uv run python scripts/check_headers.py` reports no problem for this file.

"""Score a wordfreq product against the spec with fixed, independent checks (the same checks for every system).

usage: python score_product.py <product folder>   -> prints JSON {check: pass/fail, score}
"""
import contextlib
import io
import json
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(root / "src"), str(root)]
results: dict[str, bool | str] = {}


def check(name, fn):
    try:
        results[name] = bool(fn())
    except BaseException as err:  # noqa: BLE001 - a crash is a failed check
        results[name] = False
        results[name + "_error"] = f"{type(err).__name__}: {str(err)[:120]}"


try:
    from wordfreq.core import top_words
except BaseException as err:  # noqa: BLE001
    top_words = None
    results["import_core_error"] = repr(err)[:150]
try:
    from wordfreq.cli import main
except BaseException as err:  # noqa: BLE001
    main = None
    results["import_cli_error"] = repr(err)[:150]

check("core_lowercases", lambda: top_words("Apple apple APPLE", 1) == [("apple", 3)])
check("core_keeps_apostrophes_splits_rest", lambda: top_words("it's it's ok, ok-ok", 2) == [("ok", 3), ("it's", 2)])
check("core_empty_text", lambda: top_words("", 3) == [] and top_words(" ,, ;; ", 3) == [])
check("core_ranking", lambda: top_words("b b b a a c", 3) == [("b", 3), ("a", 2), ("c", 1)])
check("core_tie_alphabetical", lambda: top_words("pear apple pear apple fig", 2) == [("apple", 2), ("pear", 2)])
check("core_default_n_is_3", lambda: len(top_words("a b c d e")) == 3)

tmp = Path(tempfile.mkdtemp())
sample = tmp / "s.txt"
sample.write_text("the cat the dog the cat bird", encoding="utf-8")


def run_main(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = main(argv)
        except SystemExit as exc:
            code = exc.code
    return code, out.getvalue(), err.getvalue()


check("cli_positional_path_default_top", lambda: run_main([str(sample)]) == (0, "the 3\ncat 2\nbird 1\n", ""))
check("cli_top_option", lambda: run_main([str(sample), "--top", "1"])[:2] == (0, "the 3\n"))
check("cli_missing_file_returns_2_with_stderr", lambda: (lambda r: r[0] == 2 and r[2].strip() != "")(run_main([str(tmp / "nope.txt")])))
tests = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(root / "tests")], cwd=root, capture_output=True, text=True)  # noqa: S603
results["own_tests_pass"] = tests.returncode == 0
results["own_tests_summary"] = (tests.stdout.strip().splitlines() or [""])[-1][:120]
checks = [k for k, v in results.items() if isinstance(v, bool)]
results["score"] = f"{sum(1 for k in checks if results[k])}/{len(checks)}"
print(json.dumps(results, indent=1))
