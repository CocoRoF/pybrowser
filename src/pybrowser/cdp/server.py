"""
CDPServer — WebSocket server that speaks Chrome DevTools Protocol.

Lightpanda equivalent: src/Server.zig + src/cdp/cdp.zig

Lightpanda's WebSocket lifecycle:
  TCP accept → spawnWorker() → Thread → handleConnection()
  → httpLoop() → GET / → upgradeConnection() → websocketLoop()
  → processWebsocketMessage() → dispatch() → domain handlers

pybrowser equivalent (asyncio):
  websockets.serve() → handler() → HTTP probe
  → /json/version endpoint
  → WebSocket upgrade (automatic in websockets library)
  → CDP dispatch loop

Key difference from Lightpanda:
  - Lightpanda: custom HTTP→WebSocket upgrade, thread-per-connection
  - pybrowser: websockets library handles upgrade, asyncio coroutines
"""
from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

logger = logging.getLogger(__name__)


class CDPServer:
    """
    Minimal CDP WebSocket server.

    Allows Puppeteer / chromedp to connect to pybrowser.
    Delegates actual browser operations to Playwright.

    Usage:
        server = CDPServer(browser)
        await server.start(host="localhost", port=9222)
    """

    def __init__(self, browser) -> None:
        self._browser = browser
        self._sessions: dict[str, Any] = {}
        self._host = "localhost"
        self._port = 9222

    async def start(self, host: str = "localhost", port: int = 9222) -> None:
        """Start the CDP WebSocket server."""
        try:
            import websockets  # type: ignore[import]
        except ImportError:
            raise ImportError("websockets required: pip install websockets")

        self._host = host
        self._port = port

        logger.info(f"CDP server listening on ws://{host}:{port}/")
        async with websockets.serve(self._handle_client, host, port):
            await asyncio.Future()  # run forever

    async def _handle_client(self, websocket, path: str = "/") -> None:
        """
        Handle a CDP client connection.

        Lightpanda equivalent: Client.start() → httpLoop() / websocketLoop()
        """
        logger.info(f"CDP client connected from {websocket.remote_address}")

        # Simulate STARTUP session for Puppeteer compatibility
        # Lightpanda: dispatchStartupCommand() handles "STARTUP" sessionId
        session_id = f"SID{len(self._sessions) + 1}"
        page = await self._browser.new_page()
        self._sessions[session_id] = page

        try:
            async for raw_msg in websocket:
                try:
                    msg = json.loads(raw_msg)
                    response = await self._dispatch(msg, session_id, page)
                    await websocket.send(json.dumps(response))
                except json.JSONDecodeError:
                    logger.warning(f"Invalid JSON: {raw_msg[:100]}")
                except Exception as e:
                    logger.error(f"CDP dispatch error: {e}")
                    err_resp = {
                        "id": msg.get("id") if "msg" in dir() else 0,
                        "error": {"code": -32603, "message": str(e)},
                    }
                    await websocket.send(json.dumps(err_resp))
        finally:
            del self._sessions[session_id]
            logger.info("CDP client disconnected")

    async def _dispatch(self, msg: dict, session_id: str, page) -> dict:
        """
        Route CDP message to the appropriate domain handler.

        Lightpanda equivalent: cdp.zig dispatchCommand() with O(1) bitcast routing.
        pybrowser uses dict-based routing (simpler, sufficient performance).
        """
        msg_id = msg.get("id", 0)
        method = msg.get("method", "")
        params = msg.get("params", {})

        # Handle STARTUP session (Puppeteer compatibility)
        # Lightpanda: dispatchStartupCommand() in cdp.zig
        if msg.get("sessionId") == "STARTUP":
            return {"id": msg_id, "result": {}}

        try:
            result = await self._route(method, params, page)
            return {"id": msg_id, "result": result}
        except NotImplementedError:
            # Return empty success for unimplemented methods (Lightpanda pattern)
            logger.debug(f"Unimplemented CDP method: {method}")
            return {"id": msg_id, "result": {}}

    async def _route(self, method: str, params: dict, page) -> Any:
        """Route method to domain handler."""
        if "." not in method:
            raise NotImplementedError(f"Unknown method: {method}")

        domain, action = method.split(".", 1)

        handlers = {
            "Page": self._handle_page,
            "Runtime": self._handle_runtime,
            "DOM": self._handle_dom,
            "Network": self._handle_network,
            "Target": self._handle_target,
            "Browser": self._handle_browser,
        }

        handler = handlers.get(domain)
        if handler:
            return await handler(action, params, page)
        raise NotImplementedError(f"Domain not implemented: {domain}")

    # ─── Domain Handlers ─────────────────────────────────────────────────────

    async def _handle_page(self, action: str, params: dict, page) -> Any:
        if action == "navigate":
            result = await page.goto(params.get("url", ""))
            return {"frameId": "main", "loaderId": "L1", **result}
        if action == "reload":
            await page.reload()
            return {}
        if action in ("enable", "disable", "getFrameTree", "setLifecycleEventsEnabled"):
            return {}
        if action == "captureScreenshot":
            img = await page.screenshot()
            import base64
            return {"data": base64.b64encode(img).decode()}
        raise NotImplementedError(f"Page.{action}")

    async def _handle_runtime(self, action: str, params: dict, page) -> Any:
        if action == "evaluate":
            result = await page.evaluate(params.get("expression", "undefined"))
            return {"result": {"type": type(result).__name__, "value": result}}
        if action in ("enable", "disable", "callFunctionOn", "getProperties"):
            return {}
        raise NotImplementedError(f"Runtime.{action}")

    async def _handle_dom(self, action: str, params: dict, page) -> Any:
        if action == "getDocument":
            return {"root": {"nodeId": 1, "nodeType": 9, "nodeName": "#document"}}
        if action in ("enable", "disable", "querySelector", "getBoxModel", "setNodeValue"):
            return {}
        raise NotImplementedError(f"DOM.{action}")

    async def _handle_network(self, action: str, params: dict, page) -> Any:
        return {}  # Delegate event push to Playwright CDP session

    async def _handle_target(self, action: str, params: dict, page) -> Any:
        if action in ("setAutoAttach", "setDiscoverTargets", "createTarget",
                       "attachToTarget", "closeTarget"):
            return {}
        raise NotImplementedError(f"Target.{action}")

    async def _handle_browser(self, action: str, params: dict, page) -> Any:
        if action == "getVersion":
            return {
                "protocolVersion": "1.3",
                "product": f"pybrowser/0.1.0",
                "jsVersion": "V8 (via Playwright)",
                "userAgent": "pybrowser/0.1",
            }
        if action == "close":
            await self._browser.close()
            return {}
        raise NotImplementedError(f"Browser.{action}")
