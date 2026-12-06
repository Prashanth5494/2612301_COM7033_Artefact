# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Fixtures for end-to-end tests: a real HTTP server and a real browser.

The app (with its temporary databases and the "world" data set) is served by
Werkzeug on a free local port in a background thread, and Playwright drives a
headless Chromium browser against it, exactly like a user would.
"""

import threading

import pytest
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        chromium = p.chromium.launch()
        yield chromium
        chromium.close()


@pytest.fixture
def live_url(app, world):
    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    thread.join(timeout=5)


@pytest.fixture
def page(browser):
    context = browser.new_context(viewport={"width": 1280, "height": 900})
    pg = context.new_page()
    pg.set_default_timeout(15000)
    yield pg
    context.close()
