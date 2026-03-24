"""Tests for LiteBrowser (no-JS, httpx-based mode)."""
import pytest

from pybrowser.parser.html import HTMLDocument


SAMPLE_HTML = """
<!DOCTYPE html>
<html>
<head><title>Test Page</title></head>
<body>
  <h1>Hello World</h1>
  <p>This is a <a href="/about">test page</a>.</p>
  <a href="https://example.com">External</a>
  <script>var x = 1;</script>
  <ul>
    <li>Item 1</li>
    <li>Item 2</li>
  </ul>
</body>
</html>
"""


def test_html_document_parse():
    doc = HTMLDocument(SAMPLE_HTML, base_url="https://example.com")
    assert doc._root is not None


def test_extract_links_absolute():
    doc = HTMLDocument(SAMPLE_HTML, base_url="https://example.com")
    links = doc.extract_links(absolute=True)
    hrefs = [l["href"] for l in links]
    assert "https://example.com/about" in hrefs
    assert "https://example.com" in hrefs


def test_to_markdown():
    doc = HTMLDocument(SAMPLE_HTML)
    md = doc.to_markdown()
    assert "Hello World" in md
    assert "test page" in md
    assert "var x = 1" not in md  # script stripped


def test_semantic_tree():
    doc = HTMLDocument(SAMPLE_HTML)
    tree = doc.semantic_tree(max_depth=3)
    assert tree is not None
    assert "tag" in tree


def test_extract_text():
    doc = HTMLDocument(SAMPLE_HTML)
    text = doc.extract_text()
    assert "Hello World" in text or len(text) > 0
