"""
Page — Core page/tab abstraction.

Lightpanda equivalent: src/browser/Page.zig (140KB — the heart of Lightpanda)

Lightpanda Page.zig features mapped to Python:
  - navigate()           → goto()
  - SemanticTree         → semantic_tree()
  - markdown.zig         → to_markdown()
  - structured_data.zig  → structured_data()
  - actions.zig          → click(), fill(), scroll()
  - waitForSelector      → wait_for_selector()
  - screenshot           → screenshot() [NOT in Lightpanda!]
  - evaluate (V8)        → evaluate()

Memory model difference:
  Lightpanda: Page.zig has 29 lazy LookupTables, Slab allocator, O(1) reset
  pybrowser:  Python GC handles memory; Playwright manages DOM lifecycle
"""
from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

from playwright.async_api import Page as PWPage

if TYPE_CHECKING:
    from pybrowser.browser.context import BrowserContext


class Page:
    """
    A single browser tab/page.

    All Lightpanda MCP tools are available as methods here,
    making it easy to use pybrowser programmatically or via the MCP server.
    """

    def __init__(self, pw_page: PWPage, context: "BrowserContext") -> None:
        self._pw = pw_page
        self.context = context

    # ─── Navigation ──────────────────────────────────────────────────────────

    async def goto(
        self,
        url: str,
        wait_until: str = "domcontentloaded",
        timeout: float = 30_000,
    ) -> dict:
        """
        Navigate to URL and wait for load.

        Lightpanda equivalent: Page.navigate() + notification.dispatch(.page_navigated)
        """
        response = await self._pw.goto(url, wait_until=wait_until, timeout=timeout)
        return {
            "url": self._pw.url,
            "status": response.status if response else None,
            "ok": response.ok if response else False,
        }

    async def back(self) -> None:
        await self._pw.go_back()

    async def forward(self) -> None:
        await self._pw.go_forward()

    async def reload(self, wait_until: str = "domcontentloaded") -> None:
        await self._pw.reload(wait_until=wait_until)

    # ─── Content Extraction ──────────────────────────────────────────────────

    async def to_markdown(self) -> str:
        """
        Convert page content to Markdown.

        Lightpanda equivalent: src/mcp/markdown.zig
        Uses markdownify on the page's inner HTML.
        """
        from markdownify import markdownify  # type: ignore[import]

        html = await self._pw.inner_html("body")
        return markdownify(html, heading_style="ATX", strip=["script", "style"])

    async def semantic_tree(
        self,
        max_depth: int = 5,
        selector: str = "body",
        include_text: bool = True,
        max_text_length: int = 200,
    ) -> dict:
        """
        Build an AI-friendly semantic DOM tree.

        Lightpanda equivalent: src/mcp/SemanticTree.zig
        Prunes invisible nodes and limits depth for LLM consumption.
        """
        return await self._pw.evaluate(
            """
            ({selector, maxDepth, includeText, maxTextLen}) => {
                const SKIP_TAGS = new Set([
                    'script', 'style', 'noscript', 'svg', 'path',
                    'head', 'meta', 'link', 'br', 'hr'
                ]);

                function isVisible(el) {
                    const style = window.getComputedStyle(el);
                    return style.display !== 'none'
                        && style.visibility !== 'hidden'
                        && style.opacity !== '0';
                }

                function buildTree(el, depth) {
                    if (!el || depth > maxDepth) return null;
                    if (SKIP_TAGS.has(el.tagName?.toLowerCase())) return null;
                    if (!isVisible(el)) return null;

                    const tag = el.tagName?.toLowerCase() || '#text';
                    const attrs = {};
                    for (const attr of (el.attributes || [])) {
                        if (['id', 'class', 'href', 'src', 'type',
                             'name', 'placeholder', 'aria-label',
                             'role', 'data-testid'].includes(attr.name)) {
                            attrs[attr.name] = attr.value;
                        }
                    }

                    const text = includeText && el.childNodes.length === 1
                        && el.childNodes[0].nodeType === 3
                        ? el.textContent?.trim().slice(0, maxTextLen)
                        : null;

                    const children = [];
                    for (const child of (el.children || [])) {
                        const subtree = buildTree(child, depth + 1);
                        if (subtree) children.push(subtree);
                    }

                    const node = { tag, attrs };
                    if (text) node.text = text;
                    if (children.length) node.children = children;
                    return node;
                }

                const root = document.querySelector(selector);
                return buildTree(root, 0);
            }
            """,
            {
                "selector": selector,
                "maxDepth": max_depth,
                "includeText": include_text,
                "maxTextLen": max_text_length,
            },
        )

    async def links(
        self,
        base_url: str | None = None,
        include_text: bool = True,
    ) -> list[dict]:
        """
        Extract all links from the page.

        Lightpanda equivalent: src/mcp/tools.zig links tool.
        """
        return await self._pw.evaluate(
            """
            ({baseUrl, includeText}) => {
                return Array.from(document.querySelectorAll('a[href]')).map(a => {
                    const href = a.href;
                    const node = { href };
                    if (includeText && a.textContent?.trim()) {
                        node.text = a.textContent.trim().slice(0, 200);
                    }
                    if (a.title) node.title = a.title;
                    if (a.target) node.target = a.target;
                    return node;
                }).filter(l => l.href && !l.href.startsWith('javascript:'));
            }
            """,
            {"baseUrl": base_url or self._pw.url, "includeText": include_text},
        )

    async def interactive_elements(self) -> list[dict]:
        """
        Get all interactive elements (buttons, inputs, selects, textareas, links).

        Lightpanda equivalent: src/mcp/tools.zig interactiveElements tool.
        """
        return await self._pw.evaluate(
            """
            () => {
                const SELECTORS = 'button, input, select, textarea, a[href], [role=button], [role=link], [tabindex]';
                return Array.from(document.querySelectorAll(SELECTORS)).map(el => {
                    const rect = el.getBoundingClientRect();
                    return {
                        tag: el.tagName.toLowerCase(),
                        type: el.type || null,
                        id: el.id || null,
                        name: el.name || null,
                        class: el.className || null,
                        text: el.textContent?.trim().slice(0, 100) || null,
                        placeholder: el.placeholder || null,
                        value: el.value || null,
                        href: el.href || null,
                        ariaLabel: el.getAttribute('aria-label') || null,
                        disabled: el.disabled || false,
                        visible: rect.width > 0 && rect.height > 0,
                    };
                });
            }
            """
        )

    async def structured_data(self) -> dict:
        """
        Extract structured data: JSON-LD, OpenGraph, Twitter cards, microdata.

        Lightpanda equivalent: src/mcp/structured_data.zig
        """
        try:
            import extruct  # type: ignore[import]
            html = await self._pw.content()
            base_url = self._pw.url
            return extruct.extract(html, base_url=base_url, uniform=True)
        except ImportError:
            # Fallback: JavaScript-based extraction
            return await self._pw.evaluate(
                """
                () => {
                    const jsonLd = Array.from(
                        document.querySelectorAll('script[type="application/ld+json"]')
                    ).map(s => { try { return JSON.parse(s.textContent); } catch { return null; } })
                     .filter(Boolean);

                    const og = {};
                    document.querySelectorAll('meta[property^="og:"]').forEach(m => {
                        og[m.getAttribute('property')] = m.getAttribute('content');
                    });

                    return { "json-ld": jsonLd, "opengraph": og };
                }
                """
            )

    # ─── Actions ─────────────────────────────────────────────────────────────

    async def click(
        self,
        selector: str,
        timeout: float = 5_000,
        force: bool = False,
    ) -> None:
        """Click an element. Lightpanda equivalent: actions.zig click."""
        await self._pw.click(selector, timeout=timeout, force=force)

    async def fill(self, selector: str, value: str, timeout: float = 5_000) -> None:
        """Fill a form field. Lightpanda equivalent: actions.zig fill."""
        await self._pw.fill(selector, value, timeout=timeout)

    async def select(self, selector: str, value: str) -> list[str]:
        """Select a dropdown option."""
        return await self._pw.select_option(selector, value)

    async def hover(self, selector: str) -> None:
        await self._pw.hover(selector)

    async def scroll(
        self,
        selector: str | None = None,
        delta_x: int = 0,
        delta_y: int = 500,
    ) -> None:
        """Scroll the page or an element. Lightpanda equivalent: actions.zig scroll."""
        if selector:
            await self._pw.locator(selector).scroll_into_view_if_needed()
        else:
            await self._pw.evaluate(
                f"window.scrollBy({delta_x}, {delta_y})"
            )

    async def press_key(self, key: str) -> None:
        """Press a keyboard key."""
        await self._pw.keyboard.press(key)

    # ─── Wait ─────────────────────────────────────────────────────────────────

    async def wait_for_selector(
        self,
        selector: str,
        state: str = "visible",
        timeout: float = 30_000,
    ) -> None:
        """
        Wait for selector to appear/disappear.

        Lightpanda equivalent: tools.zig waitForSelector tool.
        """
        await self._pw.wait_for_selector(selector, state=state, timeout=timeout)

    async def wait_for_load_state(
        self, state: str = "networkidle", timeout: float = 30_000
    ) -> None:
        await self._pw.wait_for_load_state(state, timeout=timeout)

    # ─── JavaScript ──────────────────────────────────────────────────────────

    async def evaluate(self, expression: str, arg: Any = None) -> Any:
        """
        Execute JavaScript and return result.

        Lightpanda equivalent: Runtime.evaluate CDP command + V8 evaluate().
        """
        if arg is not None:
            return await self._pw.evaluate(expression, arg)
        return await self._pw.evaluate(expression)

    # ─── Screenshot & PDF (NOT in Lightpanda) ────────────────────────────────

    async def screenshot(
        self,
        selector: str | None = None,
        full_page: bool = False,
        path: str | None = None,
    ) -> bytes:
        """
        Capture screenshot. **Not available in Lightpanda.**

        Returns PNG bytes.
        """
        if selector:
            locator = self._pw.locator(selector)
            return await locator.screenshot(path=path)
        return await self._pw.screenshot(full_page=full_page, path=path)

    async def pdf(
        self,
        path: str | None = None,
        format: str = "A4",
        print_background: bool = True,
    ) -> bytes:
        """
        Export page as PDF. **Not available in Lightpanda.**

        Only works with Chromium.
        """
        return await self._pw.pdf(
            path=path,
            format=format,
            print_background=print_background,
        )

    # ─── Page Info ───────────────────────────────────────────────────────────

    async def title(self) -> str:
        return await self._pw.title()

    async def content(self) -> str:
        """Return full HTML content."""
        return await self._pw.content()

    @property
    def url(self) -> str:
        return self._pw.url

    async def accessibility_tree(self) -> dict:
        """
        Get ARIA accessibility tree.

        Lightpanda equivalent: Accessibility.getFullAXTree CDP domain.
        """
        snapshot = await self._pw.accessibility.snapshot()
        return snapshot or {}

    def __repr__(self) -> str:
        return f"Page(url={self.url!r})"
