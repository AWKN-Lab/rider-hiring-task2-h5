"""Playwright fixtures：自建 page fixture（不依赖 pytest-playwright 插件）。"""
from __future__ import annotations

import os

import pytest
from playwright.sync_api import sync_playwright

PLAYWRIGHT_BROWSERS = os.environ.get("PLAYWRIGHT_BROWSERS_PATH", "")


@pytest.fixture(scope="session")
def pw():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        yield browser
        browser.close()


@pytest.fixture()
def page(pw):
    context = pw.new_context(viewport={"width": 390, "height": 800},
                             locale="zh-CN")
    page = context.new_page()
    yield page
    context.close()
