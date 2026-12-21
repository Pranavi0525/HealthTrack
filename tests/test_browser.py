"""End-to-end tests of the JavaScript UI against a real server."""
import socket
import threading
import time

import pytest
import uvicorn

from app.main import create_app

sync_api = pytest.importorskip("playwright.sync_api")


@pytest.fixture()
def page(tmp_path):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(
        create_app(str(tmp_path / "e2e.db")), port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    with sync_api.sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except sync_api.Error:
            server.should_exit = True
            pytest.skip("run: python -m playwright install --with-deps chromium")
        tab = browser.new_page()
        tab.goto(f"http://127.0.0.1:{port}")
        tab.fill("#patient-id", "ui1")
        yield tab
        browser.close()
    server.should_exit = True
    thread.join()


def save(page, text):
    page.fill("#description", text)
    page.click("#submit-btn")
    page.wait_for_selector("#status.ok")


def test_save_edit_delete(page):
    save(page, "Headache")
    assert page.is_visible("#chart")
    page.click("#history-table >> text=Edit")
    page.fill("#description", "Migraine")
    page.click("#submit-btn")
    page.wait_for_selector("#history-table >> text=Migraine")
    page.on("dialog", lambda d: d.accept())
    page.click("#history-table >> text=Delete")
    page.wait_for_selector("#status:text('Deleted.')")
    assert page.locator("#history-table tbody tr").count() == 0


def test_pagination(page):
    for i in range(11):
        save(page, f"symptom {i}")
        page.evaluate("document.querySelector('#status').className = ''")
    page.wait_for_selector("#page:text('Page 1 of 2')")
    page.click("#next")
    assert page.locator("#history-table tbody tr").count() == 1


def test_network_failure_keeps_text(page):
    page.context.set_offline(True)
    page.fill("#description", "Nausea")
    page.click("#submit-btn")
    page.wait_for_selector("#status.error")
    assert page.input_value("#description") == "Nausea"


def test_unknown_symptom_warns_but_saves(page):
    save(page, "xhoxck")
    assert "recognise" in page.inner_text("#status")
    assert page.locator("#history-table tbody tr").count() == 1
    save(page, "severe head ache")
    page.wait_for_selector("#status:text-is('Saved.')")
