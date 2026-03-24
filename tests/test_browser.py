"""Integration tests for full Browser (Playwright-based)."""
import pytest

# These tests require: playwright install chromium
pytest.importorskip("playwright")


@pytest.mark.asyncio
async def test_browser_goto():
    from pybrowser import Browser
    async with Browser() as browser:
        page = await browser.new_page()
        result = await page.goto("about:blank")
        assert result["url"] == "about:blank"


@pytest.mark.asyncio
async def test_page_evaluate():
    from pybrowser import Browser
    async with Browser() as browser:
        page = await browser.new_page()
        await page.goto("about:blank")
        result = await page.evaluate("1 + 2")
        assert result == 3


@pytest.mark.asyncio
async def test_page_title():
    from pybrowser import Browser
    async with Browser() as browser:
        async with browser.page("about:blank") as page:
            title = await page.title()
            assert isinstance(title, str)


@pytest.mark.asyncio
async def test_screenshot_returns_bytes():
    from pybrowser import Browser
    async with Browser() as browser:
        page = await browser.new_page()
        await page.goto("about:blank")
        img = await page.screenshot()
        assert isinstance(img, bytes)
        assert img[:4] == b'\x89PNG'  # PNG magic bytes


@pytest.mark.asyncio
async def test_multi_tab():
    """pybrowser supports multiple tabs; Lightpanda does not."""
    from pybrowser import Browser
    async with Browser() as browser:
        ctx = await browser.new_context()
        page1 = await ctx.new_page()
        page2 = await ctx.new_page()
        await page1.goto("about:blank")
        await page2.goto("about:blank")
        assert len(ctx.pages) == 2
        await ctx.close()
