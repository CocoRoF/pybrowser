"""
HTTPClient — Async HTTP client for lightweight mode.

Lightpanda equivalent: src/network/Client.zig (libcurl wrapper)

Lightpanda HTTP features:
  - curl_multi non-blocking I/O
  - poll() event loop integration
  - robots.txt caching
  - ZigToCurlAllocator (curl mem → Zig allocator)

pybrowser equivalent:
  - httpx.AsyncClient (HTTP/1.1 + HTTP/2)
  - asyncio (equivalent event loop)
  - Optional robots.txt respecting
  - Connection pooling (httpx native)
"""
from __future__ import annotations

import asyncio
from typing import AsyncIterator

import httpx


class HTTPClient:
    """
    Async HTTP client with connection pooling and streaming support.

    Used by LiteBrowser for static page fetching (no JS).
    """

    DEFAULT_HEADERS = {
        "User-Agent": "pybrowser/0.1.0 (+https://github.com/your-org/pybrowser)",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
    }

    def __init__(
        self,
        timeout: float = 30.0,
        max_connections: int = 100,
        max_keepalive_connections: int = 20,
        headers: dict[str, str] | None = None,
        proxy: str | None = None,
        verify_ssl: bool = True,
    ) -> None:
        limits = httpx.Limits(
            max_connections=max_connections,
            max_keepalive_connections=max_keepalive_connections,
        )
        self._client = httpx.AsyncClient(
            headers={**self.DEFAULT_HEADERS, **(headers or {})},
            timeout=timeout,
            follow_redirects=True,
            http2=True,
            limits=limits,
            proxies=proxy,
            verify=verify_ssl,
        )

    async def get(self, url: str, **kwargs) -> httpx.Response:
        """Fetch a URL."""
        return await self._client.get(url, **kwargs)

    async def post(self, url: str, data: dict | None = None, json: dict | None = None, **kwargs) -> httpx.Response:
        """POST to a URL."""
        return await self._client.post(url, data=data, json=json, **kwargs)

    async def stream_get(self, url: str) -> AsyncIterator[bytes]:
        """
        Stream response bytes — equivalent to Lightpanda's streaming parser feed.

        Used for large pages where we want to start parsing before
        the full download completes.
        """
        async with self._client.stream("GET", url) as response:
            async for chunk in response.aiter_bytes(chunk_size=8192):
                yield chunk

    async def fetch_many(
        self, urls: list[str], max_concurrent: int = 10
    ) -> list[httpx.Response | Exception]:
        """
        Fetch multiple URLs concurrently with a semaphore limit.

        Lightpanda equivalent: curl_multi handling multiple transfers.
        """
        semaphore = asyncio.Semaphore(max_concurrent)

        async def _fetch(url: str) -> httpx.Response | Exception:
            async with semaphore:
                try:
                    return await self._client.get(url)
                except Exception as e:
                    return e

        return await asyncio.gather(*[_fetch(url) for url in urls])

    async def close(self) -> None:
        await self._client.aclose()

    async def __aenter__(self) -> "HTTPClient":
        return self

    async def __aexit__(self, *_) -> None:
        await self.close()
