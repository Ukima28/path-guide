"""Step 15: offline app. Manifest + service worker; after the first visit the site works with
the network off: all four references and Tools open, ICD-O search works."""

import json

import pytest
from playwright.sync_api import Browser, expect

from pathguide import offline
from tests.conftest import SITE


def test_precache_list_is_up_to_date():
    current = (SITE / "precache.js").read_text(encoding="utf-8")
    assert current == offline.precache_js(SITE), "run `uv run pathguide precache`"


def test_precache_lists_every_site_file():
    data = json.loads(offline.precache_js(SITE).split("=", 1)[1].rstrip().rstrip(";"))
    files = set(data["files"])
    for f in ["./", "index.html", "fonts/FreePixel.ttf", "manifest.webmanifest"]:
        assert f in files
    for f in ["morphology", "topography", "who", "tnm"]:
        assert f"data/{f}.json" in files
    assert "sw.js" not in files


def test_manifest_is_installable():
    m = json.loads((SITE / "manifest.webmanifest").read_text(encoding="utf-8"))
    assert m["display"] == "standalone" and m["start_url"] == "./"
    sizes = {i["sizes"] for i in m["icons"]}
    assert {"192x192", "512x512"} <= sizes
    for i in m["icons"]:
        assert (SITE / i["src"]).is_file(), i["src"]


@pytest.fixture
def offline_page(browser: Browser, base_url: str):
    context = browser.new_context(base_url=base_url, service_workers="allow")
    page = context.new_page()
    page.goto("/")
    # First visit: wait until the service worker has cached everything and controls the page.
    page.evaluate("navigator.serviceWorker.ready.then(() => null)")
    page.wait_for_function("navigator.serviceWorker.controller !== null")
    context.set_offline(True)
    yield page
    context.close()


def test_site_works_offline(offline_page):
    page = offline_page
    assert page.evaluate("navigator.onLine") is False
    page.goto("/#morphology")
    expect(page.locator(".gh").first).to_be_visible()
    box = page.locator(".classifier input[type=search]")
    box.fill("8140/3")
    expect(page.locator(".meta")).to_contain_text("found")
    expect(page.locator(".results .code", has_text="81400/3").first).to_be_visible()

    page.goto("/#topography")
    expect(page.locator(".gh").first).to_be_visible()
    page.goto("/#who")
    expect(page.get_by_text("Digestive").first).to_be_visible()
    page.goto("/#tnm")
    expect(page.get_by_text("Head and Neck Tumours").first).to_be_visible()
    page.goto("/#tools")
    expect(page.locator(".tcard")).to_have_count(39)
    page.goto("/#tools/her2")
    expect(page.locator(".tools")).to_be_visible()
    # the pixel font came from the cache too
    page.evaluate("document.fonts.ready.then(() => null)")
    loaded = page.evaluate(
        "[...document.fonts].filter(f => f.family.includes('Free Pixel')).map(f => f.status)"
    )
    assert loaded and set(loaded) == {"loaded"}, loaded
