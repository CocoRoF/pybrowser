"""Entry point for running the MCP server directly: python -m pybrowser.mcp"""
from pybrowser.mcp.server import create_server

if __name__ == "__main__":
    mcp = create_server()
    mcp.run()
