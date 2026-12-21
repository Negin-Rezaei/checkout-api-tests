"""Shared test setup: the API address, the Playwright request context and the API client."""

import os
import threading

import pytest
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright

from apis.payment_api import PaymentApi
from mock_server.server import create_server

load_dotenv()


@pytest.fixture(scope="session")
def base_url():
    """Use BASE_URL when it is set; otherwise start the mock server for this test run."""
    configured = os.getenv("BASE_URL", "").strip()
    if configured:
        yield configured.rstrip("/")
    else:
        server = create_server(port=0)  # Port 0 lets the system pick any free port
        threading.Thread(target=server.serve_forever, daemon=True).start()
        yield f"http://127.0.0.1:{server.server_port}"  # The same address the server listens on
        server.shutdown()
        server.server_close()


@pytest.fixture(scope="session")
def api_request(base_url):
    """Playwright's APIRequestContext, shared by every test in the run."""
    with sync_playwright() as playwright:
        context = playwright.request.new_context(base_url=base_url)
        yield context
        context.dispose()


@pytest.fixture
def payment_api(api_request):
    return PaymentApi(api_request)


def pytest_html_report_title(report):
    report.title = "Checkout payment methods API tests"
