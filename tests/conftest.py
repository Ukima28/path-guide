"""Shared fixtures: serve site/ on a free local port for the browser tests."""

import functools
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

SITE = Path(__file__).resolve().parent.parent / "site"

# Widths from SPEC "Design": phone, tablet, desktop (+ the 360px minimum).
PHONE, TABLET, DESKTOP = 390, 820, 1440
WIDTHS = [360, PHONE, TABLET, DESKTOP]


class _QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


@pytest.fixture(scope="session")
def base_url():
    handler = functools.partial(_QuietHandler, directory=str(SITE))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}/"
    server.shutdown()
    server.server_close()


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    # The offline service worker is tested on its own (test_offline.py); elsewhere it is
    # blocked so that every test talks to the server directly (and page.route works).
    return {**browser_context_args, "service_workers": "block"}
