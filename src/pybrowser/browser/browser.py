"""
Browser — Full mode browser using Playwright.

Lightpanda equivalent: src/browser/App.zig + Session.zig

Key differences from Lightpanda:
  - Lightpanda limits to 1 BrowserContext (hard limit in cdp.zig)
  - pybrowser supports N contexts and N pages natively
  - Lightpanda has no screenshot support; pybrowser has it built-in
"""
from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import AsyncIterator, Literal

from playwright.async_api import async_playwright, Browser as PWBrowser, Playwright

from pybrowser.browser.context import BrowserContext
from pybrowser.browser.page import Page


BrowserType = Literal["chromium", "firefox", "webkit"]


class Browser:
    """
    Full-featured headless browser backed by Playwright.

    Usage:
        async with Browser() as browser:
            page = await browser.new_page()
            await page.goto("https://example.com")
            screenshot = await page.screenshot()
    """

    def __init__(
        self,
        browser_type: BrowserType = "chromium",
        headless: bool = True,
        slow_mo: float = 0,
        args: list[str] | None = None,
    ) -> None:
        self._browser_type = browser_type
        self._headless = headless
        self._slow_mo = slow_mo
        self._args = args or []
        self._pw: Playwright | None = None
        self._pw_browser: PWBrowser | None = None
        self._contexts: list[BrowserContext] = []

    async def __aenter__(self) -> "Browser":
        await self.launch()
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.close()

    async def launch(self) -> None:
        """Launch the browser process."""
        self._pw = await async_playwright().start()
        launcher = getattr(self._pw, self._browser_type)
        self._pw_browser = await launcher.launch(
            headless=self._headless,
            slow_mo=self._slow_mo,
            args=self._args,
        )

    async def close(self) -> None:
        """Close all contexts and the browser process."""
        for ctx in list(self._contexts):
            await ctx.close()
        if self._pw_browser:
            await self._pw_browser.close()
        if self._pw:
            await self._pw.stop()

    async def new_context(
        self,
        viewport: dict | None = None,
        user_agent: str | None = None,
        extra_http_headers: dict[str, str] | None = None,
        ignore_https_errors: bool = False,
    ) -> BrowserContext:
        """
        Create a new browser context (isolated session).

        Equivalent to Lightpanda's BrowserContext, but without the 1-context limit.
        """
        if self._pw_browser is None:
            raise RuntimeError("Browser not launched. Use 'async with Browser()' or call launch().")

        pw_ctx = await self._pw_browser.new_context(
            viewport=viewport or {"width": 1280, "height": 720},
            user_agent=user_agent,
            extra_http_headers=extra_http_headers or {},
            ignore_https_errors=ignore_https_errors,
        )
        ctx = BrowserContext(pw_ctx)
        self._contexts.append(ctx)
        return ctx

    async def new_page(
        self,
        url: str | None = None,
        wait_until: str = "domcontentloaded",
    ) -> Page:
        """
        Convenience: create a new context + page in one call.

        Lightpanda equivalent: creating a BrowserContext + Page in one step.
        """
        ctx = await self.new_context()
        page = await ctx.new_page()
        if url:
            await page.goto(url, wait_until=wait_until)
        return page

    @asynccontextmanager
    async def page(self, url: str | None = None) -> AsyncIterator[Page]:
        """Context manager for auto-closing page and context."""
        ctx = await self.new_context()
        pg = await ctx.new_page()
        try:
            if url:
                await pg.goto(url)
            yield pg
        finally:
            await ctx.close()
            if ctx in self._contexts:
                self._contexts.remove(ctx)

    @property
    def version(self) -> str:
        """Browser version string."""
        if self._pw_browser:
            return self._pw_browser.version
        return "unknown"
