"""
Example 3: Running the MCP Server

This makes pybrowser available as a tool for Claude, GPT, Cursor, etc.

Configuration for Claude Desktop:
  ~/Library/Application Support/Claude/claude_desktop_config.json
  {
    "mcpServers": {
      "pybrowser": {
        "command": "python",
        "args": ["/path/to/examples/03_mcp_server.py"]
      }
    }
  }

Or simply: pybrowser mcp
"""
from pybrowser.mcp.server import create_server


def main():
    mcp = create_server(
        name="pybrowser",
        browser_type="chromium",
        headless=True,
    )
    # Runs on stdio (default for MCP)
    mcp.run()


if __name__ == "__main__":
    main()
