"""
MCP Server — 25+ browser tools exposed via Model Context Protocol.

Lightpanda equivalent: src/mcp/tools.zig

How to use with Claude Desktop:
    Add to ~/Library/Application Support/Claude/claude_desktop_config.json:
    {
      "mcpServers": {
        "pybrowser": {
          "command": "python",
          "args": ["-m", "pybrowser.mcp"]
        }
      }
    }
"""
from __future__ import annotations

import asyncio
import base64
from typing import Any

from fastmcp import FastMCP  # type: ignore[import]

from pybrowser.browser.browser import Browser
from pybrowser.browser.page import Page


def create_server(
    name: str = "pybrowser",
    browser_type: str = "chromium",
    headless: bool = True,
) -> FastMCP:
    """
    Create and configure the MCP server with all browser tools.

    Returns a FastMCP instance ready to run.
    """
    mcp = FastMCP(name)
    browser = Browser(browser_type=browser_type, headless=headless)
    _page: Page | None = None

    async def get_page() -> Page:
        nonlocal _page
        if _page is None or _page._pw.is_closed():
            if not browser._pw_browser:
                await browser.launch()
            _page = await browser.new_page()
        return _page

    # ─── Navigation Tools ────────────────────────────────────────────────────

    @mcp.tool()
    async def goto(
        url: str,
        wait_until: str = "domcontentloaded",
        timeout: float = 30000,
    ) -> dict:
        """
        Navigate to a URL.

        Lightpanda equivalent: goto tool in tools.zig

        Args:
            url: URL to navigate to
            wait_until: When to consider navigation complete:
                        'domcontentloaded' | 'load' | 'networkidle' | 'commit'
            timeout: Maximum navigation time in ms
        """
        page = await get_page()
        return await page.goto(url, wait_until=wait_until, timeout=timeout)

    @mcp.tool()
    async def back() -> dict:
        """Go back in browser history."""
        page = await get_page()
        await page.back()
        return {"url": page.url}

    @mcp.tool()
    async def forward() -> dict:
        """Go forward in browser history."""
        page = await get_page()
        await page.forward()
        return {"url": page.url}

    @mcp.tool()
    async def reload(wait_until: str = "domcontentloaded") -> dict:
        """Reload the current page."""
        page = await get_page()
        await page.reload(wait_until=wait_until)
        return {"url": page.url, "title": await page.title()}

    # ─── Content Tools ───────────────────────────────────────────────────────

    @mcp.tool()
    async def markdown() -> str:
        """
        Convert current page to Markdown.

        Lightpanda equivalent: markdown tool in tools.zig
        Uses markdownify to convert HTML content to clean Markdown.
        """
        page = await get_page()
        return await page.to_markdown()

    @mcp.tool()
    async def links(include_text: bool = True) -> list[dict]:
        """
        Extract all hyperlinks from the current page.

        Lightpanda equivalent: links tool in tools.zig

        Returns list of {href, text, title} dicts.
        """
        page = await get_page()
        return await page.links(include_text=include_text)

    @mcp.tool()
    async def semantic_tree(
        max_depth: int = 5,
        selector: str = "body",
        include_text: bool = True,
    ) -> dict:
        """
        Get semantic DOM tree optimized for AI consumption.

        Lightpanda equivalent: semantic_tree tool in tools.zig
        Prunes invisible nodes, limits depth, extracts key attributes.

        Args:
            max_depth: Maximum tree depth to traverse
            selector: CSS selector for root element
            include_text: Include text content in leaf nodes
        """
        page = await get_page()
        return await page.semantic_tree(
            max_depth=max_depth,
            selector=selector,
            include_text=include_text,
        )

    @mcp.tool()
    async def interactive_elements() -> list[dict]:
        """
        Get all interactive elements (buttons, inputs, links, etc).

        Lightpanda equivalent: interactiveElements tool in tools.zig
        Returns tag, type, id, text, placeholder, disabled, visible for each element.
        """
        page = await get_page()
        return await page.interactive_elements()

    @mcp.tool()
    async def structured_data() -> dict:
        """
        Extract structured metadata from the page.

        Lightpanda equivalent: structuredData tool in tools.zig
        Extracts: JSON-LD, OpenGraph, Twitter cards, microdata.
        """
        page = await get_page()
        return await page.structured_data()

    @mcp.tool()
    async def get_page_info() -> dict:
        """Get current page URL, title, and basic metadata."""
        page = await get_page()
        return {
            "url": page.url,
            "title": await page.title(),
        }

    # ─── Action Tools ────────────────────────────────────────────────────────

    @mcp.tool()
    async def click(selector: str, timeout: float = 5000) -> dict:
        """
        Click an element.

        Lightpanda equivalent: click tool in tools.zig

        Args:
            selector: CSS selector of element to click
            timeout: Maximum wait time in ms
        """
        page = await get_page()
        await page.click(selector, timeout=timeout)
        return {"clicked": selector, "url": page.url}

    @mcp.tool()
    async def fill(selector: str, value: str, timeout: float = 5000) -> dict:
        """
        Fill a text input or textarea.

        Lightpanda equivalent: fill tool in tools.zig

        Args:
            selector: CSS selector of input element
            value: Text to enter
        """
        page = await get_page()
        await page.fill(selector, value, timeout=timeout)
        return {"filled": selector, "value": value}

    @mcp.tool()
    async def select_option(selector: str, value: str) -> dict:
        """Select an option from a <select> dropdown."""
        page = await get_page()
        selected = await page.select(selector, value)
        return {"selector": selector, "selected": selected}

    @mcp.tool()
    async def scroll(
        selector: str | None = None,
        delta_x: int = 0,
        delta_y: int = 500,
    ) -> dict:
        """
        Scroll the page or an element into view.

        Lightpanda equivalent: scroll tool in tools.zig

        Args:
            selector: Optional CSS selector to scroll element into view
            delta_x: Horizontal scroll amount in pixels
            delta_y: Vertical scroll amount in pixels
        """
        page = await get_page()
        await page.scroll(selector=selector, delta_x=delta_x, delta_y=delta_y)
        return {"scrolled": True}

    @mcp.tool()
    async def hover(selector: str) -> dict:
        """Hover over an element to trigger hover states."""
        page = await get_page()
        await page.hover(selector)
        return {"hovered": selector}

    @mcp.tool()
    async def press_key(key: str) -> dict:
        """
        Press a keyboard key.

        Examples: 'Enter', 'Tab', 'Escape', 'ArrowDown', 'Control+a'
        """
        page = await get_page()
        await page.press_key(key)
        return {"pressed": key}

    # ─── Wait Tools ──────────────────────────────────────────────────────────

    @mcp.tool()
    async def wait_for_selector(
        selector: str,
        state: str = "visible",
        timeout: float = 30000,
    ) -> dict:
        """
        Wait for a CSS selector to appear or match a state.

        Lightpanda equivalent: waitForSelector tool in tools.zig

        Args:
            selector: CSS selector to wait for
            state: 'visible' | 'hidden' | 'attached' | 'detached'
            timeout: Maximum wait time in ms
        """
        page = await get_page()
        await page.wait_for_selector(selector, state=state, timeout=timeout)
        return {"found": selector, "state": state}

    @mcp.tool()
    async def wait_for_load(state: str = "networkidle", timeout: float = 30000) -> dict:
        """Wait for the page to reach a load state."""
        page = await get_page()
        await page.wait_for_load_state(state, timeout=timeout)
        return {"state": state}

    # ─── JavaScript ──────────────────────────────────────────────────────────

    @mcp.tool()
    async def evaluate(expression: str) -> Any:
        """
        Execute JavaScript in the page context and return the result.

        Lightpanda equivalent: evaluate tool in tools.zig (Runtime.evaluate CDP)

        Args:
            expression: JavaScript expression or function to execute
        """
        page = await get_page()
        return await page.evaluate(expression)

    # ─── Screenshot & PDF (NOT in Lightpanda) ────────────────────────────────

    @mcp.tool()
    async def screenshot(
        selector: str | None = None,
        full_page: bool = False,
        encoding: str = "base64",
    ) -> str:
        """
        Capture a screenshot of the current page or element.

        ⚠️ NOT available in Lightpanda — pybrowser exclusive!

        Args:
            selector: Optional CSS selector to screenshot specific element
            full_page: Capture full scrollable page (ignored if selector given)
            encoding: 'base64' (default) or 'binary'
        """
        page = await get_page()
        img_bytes = await page.screenshot(selector=selector, full_page=full_page)
        if encoding == "base64":
            return base64.b64encode(img_bytes).decode()
        return img_bytes.hex()

    @mcp.tool()
    async def pdf(
        format: str = "A4",
        print_background: bool = True,
    ) -> str:
        """
        Export current page as PDF (base64 encoded).

        ⚠️ NOT available in Lightpanda — pybrowser exclusive!
        Only works with Chromium browser type.

        Args:
            format: Paper format ('A4', 'Letter', 'Legal', etc.)
            print_background: Include background graphics
        """
        page = await get_page()
        pdf_bytes = await page.pdf(format=format, print_background=print_background)
        return base64.b64encode(pdf_bytes).decode()

    # ─── Accessibility ───────────────────────────────────────────────────────

    @mcp.tool()
    async def accessibility_tree() -> dict:
        """
        Get ARIA accessibility tree for the current page.

        Lightpanda equivalent: Accessibility.getFullAXTree CDP domain.
        """
        page = await get_page()
        return await page.accessibility_tree()

    return mcp
