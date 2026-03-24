"""
browser/ — Core browser layer.

Maps to Lightpanda's src/browser/ layer.

Lightpanda structure:
  Page.zig (140KB)    → page.py     (Page class)
  App.zig             → browser.py  (Browser/BrowserContext)
  Session.zig         → context.py  (BrowserContext lifecycle)

Key design decisions vs Lightpanda:
  - Lightpanda: 1 BrowserContext per CDP connection (hard limit)
  - pybrowser:  N BrowserContext, N Pages (Playwright native multi-tab)

  - Lightpanda: Custom Slab allocator, manual memory
  - pybrowser:  Python GC, asyncio context managers

  - Lightpanda: Single-thread poll() event loop
  - pybrowser:  asyncio event loop (equivalent pattern)
"""
from pybrowser.browser.browser import Browser
from pybrowser.browser.lite import LiteBrowser
from pybrowser.browser.page import Page
from pybrowser.browser.context import BrowserContext

__all__ = ["Browser", "LiteBrowser", "Page", "BrowserContext"]
