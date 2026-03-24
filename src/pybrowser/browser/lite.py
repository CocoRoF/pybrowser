"""
LiteBrowser — Lightweight mode (no JS, no Chromium).

Uses httpx + lxml/html5lib for pure-Python HTML fetching and parsing.
Corresponds to Lightpanda's lightweight fetch mode.

Performance profile:
  - Memory: ~30-50MB (vs Lightpanda's 24MB, vs Playwright's 200MB)
  - Speed: ~1-3s per page (comparable to Lightpanda)
  - Limitation: No JavaScript execution, static HTML only
"""
from __future__ import annotations

from dataclasses import dataclass, field
from urllib.parse import urljoin, urlparse

import httpx

from pybrowser.parser.html import HTMLDocument


@dataclass
class LitePage:
    """Result of a lightweight page fetch. No JS, pure HTML."""
    url: str
    status: int
    html: str
    headers: dict[str, str]
    _doc: HTMLDocument = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self._doc = HTMLDocument(self.html, base_url=self.url)

    def to_markdown(self) -> str:
        """Convert page content to Markdown."""
        return self._doc.to_markdown()

    def extract_links(self, absolute: bool = True) -> list[dict]:
        """Extract all hyperlinks from the page."""
        return self._doc.extract_links(absolute=absolute)

    def extract_text(self) -> str:
        """Extract visible text content."""
        return self._doc.extract_text()

    def query_selector(self, css_selector: str) -> list:
        """Query DOM elements by CSS selector."""
        return self._doc.query_selector(css_selector)

    def structured_data(self) -> dict:
        """Extract JSON-LD, OpenGraph metadata."""
        return self._doc.structured_data()

    def semantic_tree(self, max_depth: int = 5) -> dict:
        """Build semantic tree without JavaScript."""
        return self._doc.semantic_tree(max_depth=max_depth)


class LiteBrowser:
    """
    Lightweight HTTP-only browser — no Chromium, no JS.

    Inspired by Lightpanda's fetch mode but pure Python.
    Best for static pages (news, docs, blogs).

    Usage:
        async with LiteBrowser() as browser:
            page = await browser.fetch("https://example.com")
            print(page.to_markdown())
    """

    DEFAULT_HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (compatible; pybrowser/0.1; "
            "+https://github.com/your-org/pybrowser)"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
        "Accept-Encoding": "gzip, deflate, br",
    }

    def __init__(
        self,
        timeout: float = 30.0,
        follow_redirects: bool = True,
        max_redirects: int = 10,
        headers: dict[str, str] | None = None,
        proxy: str | None = None,
    ) -> None:
        self._timeout = timeout
        self._follow_redirects = follow_redirects
        self._max_redirects = max_redirects
        self._extra_headers = headers or {}
        self._proxy = proxy
        self._client: httpx.AsyncClient | None = None

    async def __aenter__(self) -> "LiteBrowser":
        await self._start()
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.close()

    async def _start(self) -> None:
        self._client = httpx.AsyncClient(
            headers={**self.DEFAULT_HEADERS, **self._extra_headers},
            timeout=self._timeout,
            follow_redirects=self._follow_redirects,
            max_redirects=self._max_redirects,
            http2=True,
            proxies=self._proxy,
        )

    async def close(self) -> None:
        if self._client:
            await self._client.aclose()

    async def fetch(self, url: str) -> LitePage:
        """
        Fetch a URL and return a LitePage.

        Lightpanda equivalent: fetch mode execution.
        """
        if self._client is None:
            raise RuntimeError("LiteBrowser not started. Use 'async with LiteBrowser()' or call _start().")

        response = await self._client.get(url)
        return LitePage(
            url=str(response.url),
            status=response.status_code,
            html=response.text,
            headers=dict(response.headers),
        )

    async def fetch_many(self, urls: list[str]) -> list[LitePage]:
        """Fetch multiple URLs concurrently."""
        import asyncio
        return await asyncio.gather(*[self.fetch(url) for url in urls])
