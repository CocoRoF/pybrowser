"""
cdp/ — CDP WebSocket server (Puppeteer/Playwright/chromedp compatible).

Lightpanda equivalent: src/cdp/ (17 domains, WebSocket JSON-RPC 2.0)

Lightpanda CDP architecture:
  Server.zig:        Thread-per-connection WebSocket server
  cdp.zig:           CDPT struct, BrowserContext, domain dispatcher
  domains/*.zig:     17 domain implementations
  Notification.zig:  Observer pattern (14 event types)
  Node.zig:          DOM ↔ CDP nodeId registry

pybrowser CDP architecture:
  server.py:         asyncio WebSocket server (websockets library)
  dispatcher.py:     Domain router (dict-based, simpler than Zig's bitcast trick)
  domains/*.py:      Domain implementations (delegate to Playwright)
  session.py:        CDP session ↔ Playwright page mapping

Use case: Allow Puppeteer/chromedp to connect to pybrowser as if it were Chrome.
"""
from pybrowser.cdp.server import CDPServer

__all__ = ["CDPServer"]
