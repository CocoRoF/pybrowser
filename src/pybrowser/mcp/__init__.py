"""
mcp/ — MCP server with 25+ browser automation tools.

Lightpanda equivalent: src/mcp/ (tools.zig 34KB)

Lightpanda's 11 tools:
  goto, markdown, links, evaluate, semantic_tree,
  interactiveElements, structuredData, click, fill, scroll, waitForSelector

pybrowser adds 14 more:
  screenshot, pdf, new_tab, close_tab, cookies, set_cookie,
  network_intercept, accessibility_tree, highlight,
  select, hover, drag_drop, upload_file, get_console_logs

Implementation: FastMCP (Pythonic MCP server framework)
"""
from pybrowser.mcp.server import create_server

__all__ = ["create_server"]
