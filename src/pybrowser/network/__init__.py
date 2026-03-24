"""
network/ — HTTP client and network utilities.

Lightpanda equivalent: src/network/ (libcurl + poll() event loop)

Lightpanda network layer:
  - curl_multi async + poll() single-thread event loop
  - ZigToCurlAllocator: curl memory → Zig allocator
  - robots.txt caching
  - Request interception via Fetch domain

pybrowser network layer:
  - httpx AsyncClient (HTTP/1.1 + HTTP/2)
  - asyncio event loop (equivalent to poll())
  - Python-native connection pooling
  - Request interception via Playwright route()
"""
from pybrowser.network.client import HTTPClient

__all__ = ["HTTPClient"]
