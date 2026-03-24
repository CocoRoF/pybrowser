"""
Example 1: Basic Browser Usage

Lightpanda equivalent: pybrowser's Python API for common browser tasks.
"""
import asyncio
from pybrowser import Browser


async def main():
    async with Browser() as browser:
        page = await browser.new_page()

        # Navigate
        await page.goto("https://news.ycombinator.com")
        print(f"Title: {await page.title()}")
        print(f"URL: {page.url}")

        # Get Markdown (like Lightpanda's markdown tool)
        md = await page.to_markdown()
        print("\n--- Markdown (first 500 chars) ---")
        print(md[:500])

        # Get links (like Lightpanda's links tool)
        links = await page.links()
        print(f"\n--- Found {len(links)} links ---")
        for link in links[:5]:
            print(f"  {link.get('text', '')[:40]!r} → {link['href']}")

        # Get semantic tree (like Lightpanda's semantic_tree tool)
        tree = await page.semantic_tree(max_depth=3)
        print(f"\n--- Semantic tree root tag: {tree.get('tag')} ---")

        # Screenshot (NOT in Lightpanda!)
        await page.screenshot(path="hn_screenshot.png")
        print("\nScreenshot saved to hn_screenshot.png")


if __name__ == "__main__":
    asyncio.run(main())
