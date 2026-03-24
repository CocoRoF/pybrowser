"""
pybrowser — Python headless browser with built-in MCP server.

Inspired by Lightpanda (https://github.com/lightpanda-io/browser).

Modes:
  Browser     — Full mode: Playwright-powered (Chromium/Firefox/WebKit)
  LiteBrowser — Lightweight mode: httpx + lxml (no JS, no Chromium)

Quick start:
    from pybrowser import Browser, LiteBrowser

    async with Browser() as b:
        page = await b.new_page()
        await page.goto("https://example.com")
        print(await page.to_markdown())
"""

from pybrowser.browser.browser import Browser
from pybrowser.browser.lite import LiteBrowser
from pybrowser.browser.page import Page
from pybrowser.browser.context import BrowserContext

__version__ = "0.1.0"
__all__ = [
    "Browser",
    "LiteBrowser",
    "Page",
    "BrowserContext",
]
