"""
BrowserContext — Isolated browser session.

Lightpanda equivalent: src/cdp/cdp.zig BrowserContext struct.

Lightpanda BrowserContext (1 per CDP connection):
  - id: BID1, BID2, ...
  - session: *Session
  - node_registry: Node.Registry
  - notification: *Notification
  - intercept_state: InterceptState

pybrowser BrowserContext (Playwright-backed):
  - Multiple pages per context
  - Shared cookies/localStorage within context
  - Full network interception support
  - No nodeId registry needed (Playwright handles it)
"""
from __future__ import annotations

from playwright.async_api import BrowserContext as PWContext

from pybrowser.browser.page import Page


class BrowserContext:
    """
    Isolated browser context (session).
    Multiple pages can share cookies and storage within a context.
    """

    _id_counter: int = 0

    def __init__(self, pw_context: PWContext) -> None:
        BrowserContext._id_counter += 1
        self.id = f"BID{BrowserContext._id_counter}"
        self._pw_context = pw_context
        self._pages: list[Page] = []

    async def new_page(self) -> Page:
        """Open a new tab in this context."""
        pw_page = await self._pw_context.new_page()
        page = Page(pw_page, context=self)
        self._pages.append(page)
        return page

    async def close(self) -> None:
        """Close all pages and this context."""
        await self._pw_context.close()
        self._pages.clear()

    async def cookies(self, urls: list[str] | None = None) -> list[dict]:
        """Get cookies for this context."""
        return await self._pw_context.cookies(urls=urls)

    async def add_cookies(self, cookies: list[dict]) -> None:
        """Set cookies for this context."""
        await self._pw_context.add_cookies(cookies)

    async def clear_cookies(self) -> None:
        await self._pw_context.clear_cookies()

    async def set_extra_http_headers(self, headers: dict[str, str]) -> None:
        """Set additional HTTP headers sent with every request."""
        await self._pw_context.set_extra_http_headers(headers)

    async def route(self, pattern: str, handler) -> None:
        """
        Intercept network requests matching pattern.

        Equivalent to Lightpanda's Fetch domain intercept_state.

        Example:
            await ctx.route("**/*.png", lambda route: route.abort())
        """
        await self._pw_context.route(pattern, handler)

    @property
    def pages(self) -> list[Page]:
        return list(self._pages)

    def __repr__(self) -> str:
        return f"BrowserContext(id={self.id}, pages={len(self._pages)})"
