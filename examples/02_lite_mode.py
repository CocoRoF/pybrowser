"""
Example 2: Lightweight Mode (No JS, No Chromium)

Best for static pages (news, docs, blogs).
Performance similar to Lightpanda's fetch mode.
"""
import asyncio
from pybrowser import LiteBrowser


async def main():
    async with LiteBrowser() as browser:
        # Single page fetch
        page = await browser.fetch("https://en.wikipedia.org/wiki/Python_(programming_language)")

        print(f"Status: {page.status}")
        print(f"URL: {page.url}")

        # Extract text
        text = page.extract_text()
        print(f"\nText preview: {text[:300]}")

        # Convert to Markdown
        md = page.to_markdown()
        print(f"\nMarkdown preview: {md[:500]}")

        # Extract links
        links = page.extract_links()
        print(f"\nFound {len(links)} links")

        # Structured data (JSON-LD, OpenGraph)
        data = page.structured_data()
        print(f"\nStructured data keys: {list(data.keys())}")

        # Semantic tree
        tree = page.semantic_tree(max_depth=3)
        print(f"\nSemantic tree: {tree.get('tag')}")


async def batch_example():
    """Fetch multiple pages concurrently."""
    urls = [
        "https://httpbin.org/html",
        "https://example.com",
    ]
    async with LiteBrowser() as browser:
        pages = await browser.fetch_many(urls)
        for page in pages:
            print(f"{page.url}: {page.status}")


if __name__ == "__main__":
    asyncio.run(main())
