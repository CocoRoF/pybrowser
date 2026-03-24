"""
CLI entry point: pybrowser

Usage:
    pybrowser serve [--port 9222] [--browser chromium]
    pybrowser mcp
    pybrowser fetch <url>
    pybrowser screenshot <url> [--output out.png]
"""
from __future__ import annotations

import argparse
import asyncio
import sys


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="pybrowser",
        description="Python headless browser with MCP server",
    )
    subparsers = parser.add_subparsers(dest="command")

    # serve — CDP server
    serve_cmd = subparsers.add_parser("serve", help="Start CDP WebSocket server")
    serve_cmd.add_argument("--host", default="localhost")
    serve_cmd.add_argument("--port", type=int, default=9222)
    serve_cmd.add_argument("--browser", default="chromium",
                           choices=["chromium", "firefox", "webkit"])
    serve_cmd.add_argument("--no-headless", action="store_true")

    # mcp — MCP server
    mcp_cmd = subparsers.add_parser("mcp", help="Start MCP server")
    mcp_cmd.add_argument("--browser", default="chromium")
    mcp_cmd.add_argument("--no-headless", action="store_true")

    # fetch — one-shot fetch
    fetch_cmd = subparsers.add_parser("fetch", help="Fetch a URL and print Markdown")
    fetch_cmd.add_argument("url")
    fetch_cmd.add_argument("--lite", action="store_true", help="Use lightweight mode (no JS)")

    # screenshot
    shot_cmd = subparsers.add_parser("screenshot", help="Capture screenshot")
    shot_cmd.add_argument("url")
    shot_cmd.add_argument("--output", "-o", default="screenshot.png")
    shot_cmd.add_argument("--full-page", action="store_true")

    args = parser.parse_args()

    if args.command == "serve":
        asyncio.run(_serve(args))
    elif args.command == "mcp":
        _run_mcp(args)
    elif args.command == "fetch":
        asyncio.run(_fetch(args))
    elif args.command == "screenshot":
        asyncio.run(_screenshot(args))
    else:
        parser.print_help()
        sys.exit(1)


async def _serve(args) -> None:
    from pybrowser.browser.browser import Browser
    from pybrowser.cdp.server import CDPServer

    browser = Browser(browser_type=args.browser, headless=not args.no_headless)
    await browser.launch()
    server = CDPServer(browser)
    print(f"CDP server: ws://{args.host}:{args.port}/")
    await server.start(host=args.host, port=args.port)


def _run_mcp(args) -> None:
    from pybrowser.mcp.server import create_server
    mcp = create_server(
        browser_type=args.browser,
        headless=not args.no_headless,
    )
    mcp.run()


async def _fetch(args) -> None:
    if args.lite:
        from pybrowser.browser.lite import LiteBrowser
        async with LiteBrowser() as browser:
            page = await browser.fetch(args.url)
            print(page.to_markdown())
    else:
        from pybrowser.browser.browser import Browser
        async with Browser() as browser:
            page = await browser.new_page(url=args.url)
            print(await page.to_markdown())


async def _screenshot(args) -> None:
    from pybrowser.browser.browser import Browser
    async with Browser() as browser:
        page = await browser.new_page(url=args.url)
        await page.screenshot(full_page=args.full_page, path=args.output)
        print(f"Saved: {args.output}")


if __name__ == "__main__":
    main()
