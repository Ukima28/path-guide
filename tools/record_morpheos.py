"""Record MORPHEOS's results for the tool scenarios (tests/tools_scenarios.py).

Needs MORPHEOS's web app running locally (no API needed for /tools), e.g.
  cd ~/projects/MORPHEOS/apps/web && npx vite --port 5199 --strictPort
Then: uv run python tools/record_morpheos.py [base URL]  -> tests/tools_expected.json
Each tool starts from a fresh browser profile (empty localStorage), as in the tests.
"""

import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
from tools_scenarios import SCENARIOS, capture, run_steps

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5199"


def main() -> None:
    out = {}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for tool, steps in SCENARIOS.items():
            ctx = browser.new_context(viewport={"width": 1440, "height": 1000})
            page = ctx.new_page()
            page.goto(f"{BASE}/tools/{tool}")
            page.locator(".tl-out, table").first.wait_for()
            run_steps(page, steps)
            page.wait_for_timeout(200)
            out[tool] = capture(page, tool, "morpheos")
            ctx.close()
        browser.close()
    dest = ROOT / "tests" / "tools_expected.json"
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(out)} tools -> {dest.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
