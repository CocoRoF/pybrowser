"""
HTMLDocument — lxml-backed DOM wrapper.

Lightpanda equivalent: html5ever callbacks + DOM Factory + Slab nodes.

Parsing strategy:
  1. Try lxml.html (fast, lenient) → handles real-world HTML well
  2. Fall back to html5lib (slow, 100% spec compliant) if lxml fails
"""
from __future__ import annotations

import re
from typing import Any
from urllib.parse import urljoin


class HTMLDocument:
    """Parsed HTML document with content extraction methods."""

    def __init__(self, html: str, base_url: str = "") -> None:
        self.base_url = base_url
        self._html = html
        self._root = self._parse(html)

    def _parse(self, html: str):
        """Parse HTML with lxml, fallback to html5lib."""
        try:
            from lxml import etree  # type: ignore[import]
            from lxml.html import fromstring, HtmlElement  # type: ignore[import]
            root = fromstring(html)
            if root is None:
                raise ValueError("lxml returned None")
            return root
        except Exception:
            try:
                import html5lib  # type: ignore[import]
                from lxml import etree
                doc = html5lib.parse(html, treebuilder="lxml", namespaceHTMLElements=False)
                return doc
            except ImportError:
                # Minimal fallback: return raw html string for text extraction
                return None

    def to_markdown(self) -> str:
        """
        Convert HTML to Markdown.

        Lightpanda equivalent: src/mcp/markdown.zig
        """
        try:
            from markdownify import markdownify  # type: ignore[import]
            return markdownify(
                self._html,
                heading_style="ATX",
                strip=["script", "style", "noscript"],
            )
        except ImportError:
            # Fallback: strip all tags
            return re.sub(r'<[^>]+>', '', self._html)

    def extract_text(self) -> str:
        """Extract all visible text content."""
        if self._root is None:
            return re.sub(r'<[^>]+>', ' ', self._html).strip()
        try:
            # Use trafilatura for high-quality text extraction
            import trafilatura  # type: ignore[import]
            result = trafilatura.extract(self._html)
            return result or ""
        except ImportError:
            # lxml text_content
            try:
                return self._root.text_content()  # type: ignore[union-attr]
            except AttributeError:
                return ""

    def extract_links(self, absolute: bool = True) -> list[dict]:
        """Extract all hyperlinks from the page."""
        if self._root is None:
            # Regex fallback
            pattern = re.compile(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', re.IGNORECASE)
            return [
                {"href": m.group(1), "text": re.sub(r'<[^>]+>', '', m.group(2)).strip()}
                for m in pattern.finditer(self._html)
            ]

        links = []
        try:
            for el in self._root.cssselect("a[href]"):
                href = el.get("href", "")
                if not href or href.startswith(("javascript:", "#")):
                    continue
                if absolute and self.base_url:
                    href = urljoin(self.base_url, href)
                text = (el.text_content() or "").strip()[:200]
                link: dict[str, str] = {"href": href}
                if text:
                    link["text"] = text
                if el.get("title"):
                    link["title"] = el.get("title", "")
                links.append(link)
        except Exception:
            pass
        return links

    def query_selector(self, css_selector: str) -> list:
        """Query elements by CSS selector."""
        if self._root is None:
            return []
        try:
            return self._root.cssselect(css_selector)
        except Exception:
            return []

    def structured_data(self) -> dict:
        """
        Extract structured data (JSON-LD, OpenGraph, microdata).

        Lightpanda equivalent: src/mcp/structured_data.zig
        """
        try:
            import extruct  # type: ignore[import]
            return extruct.extract(
                self._html,
                base_url=self.base_url,
                uniform=True,
                syntaxes=["json-ld", "opengraph", "microdata", "dublincore"],
            )
        except ImportError:
            # Minimal JSON-LD extraction
            result: dict[str, list] = {"json-ld": [], "opengraph": {}}
            import json
            for m in re.finditer(
                r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
                self._html,
                re.DOTALL | re.IGNORECASE,
            ):
                try:
                    result["json-ld"].append(json.loads(m.group(1)))
                except json.JSONDecodeError:
                    pass
            return result

    def semantic_tree(self, max_depth: int = 5) -> dict:
        """
        Build a pruned semantic tree for AI consumption.

        Lightpanda equivalent: SemanticTree.zig
        """
        if self._root is None:
            return {"tag": "html", "text": self.extract_text()[:500]}

        SKIP_TAGS = {"script", "style", "noscript", "svg", "path", "head", "meta", "link"}

        def build(el: Any, depth: int) -> dict | None:
            if depth > max_depth:
                return None
            tag = el.tag
            if not isinstance(tag, str):  # comments, PIs
                return None
            tag = tag.lower()
            if tag in SKIP_TAGS:
                return None

            attrs: dict[str, str] = {}
            KEEP_ATTRS = {"id", "class", "href", "src", "type", "name",
                          "placeholder", "aria-label", "role"}
            for attr in KEEP_ATTRS:
                val = el.get(attr)
                if val:
                    attrs[attr] = val

            # Text content (only if leaf-ish)
            text = None
            if len(el) == 0 and el.text:
                text = el.text.strip()[:200]

            children = []
            for child in el:
                subtree = build(child, depth + 1)
                if subtree:
                    children.append(subtree)

            node: dict[str, Any] = {"tag": tag}
            if attrs:
                node["attrs"] = attrs
            if text:
                node["text"] = text
            if children:
                node["children"] = children
            return node

        return build(self._root, 0) or {"tag": "html"}
