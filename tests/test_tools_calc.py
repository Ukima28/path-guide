"""Tools: MORPHEOS's calculation tests, ported to tests/js/*.test.mjs, run with node --test.

They check the pure functions in site/js/tools/ (formulas, thresholds) with the same cases and
expected values as MORPHEOS (SPEC "Tests": "MORPHEOS's calculation tests are ported and pass").
"""

import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_ported_morpheos_calc_tests_pass():
    node = shutil.which("node")
    assert node, "node is needed to run the ported MORPHEOS tests (tests/js)"
    files = sorted(str(p) for p in (ROOT / "tests" / "js").glob("*.test.mjs"))
    assert len(files) >= 2
    run = subprocess.run(
        [node, "--test", *files], check=False, cwd=ROOT, capture_output=True, text=True, timeout=120
    )
    assert run.returncode == 0, run.stdout[-4000:] + run.stderr[-2000:]
    assert "# fail 0" in run.stdout
