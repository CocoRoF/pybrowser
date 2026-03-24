# 04. MCP 도구 명세 (MCP Tools Specification)

## 목차

1. [개요](#1-개요)
2. [Lightpanda MCP 도구 비교](#2-lightpanda-mcp-도구-비교)
3. [FastMCP 구현 패턴](#3-fastmcp-구현-패턴)
4. [핵심 탐색 도구 (P0)](#4-핵심-탐색-도구-p0)
5. [콘텐츠 추출 도구 (P0)](#5-콘텐츠-추출-도구-p0)
6. [상호작용 도구 (P1)](#6-상호작용-도구-p1)
7. [고급 도구 (P1/P2)](#7-고급-도구-p1p2)
8. [pybrowser 전용 도구 (P1)](#8-pybrowser-전용-도구-p1)
9. [에러 처리 패턴](#9-에러-처리-패턴)
10. [입출력 JSON 스키마 레퍼런스](#10-입출력-json-스키마-레퍼런스)
11. [도구 테스트 가이드](#11-도구-테스트-가이드)

---

## 1. 개요

pybrowser의 MCP(Model Context Protocol) 서버는 AI 에이전트(Claude, GPT-4, Cursor 등)가 브라우저를 제어할 수 있도록 표준화된 도구 집합을 제공한다.

### 1.1 Lightpanda 대비 확장 현황

| 항목 | Lightpanda | pybrowser |
|------|-----------|-----------|
| 도구 수 | 11개 | **25개+** |
| 스크린샷 | ❌ | ✅ |
| PDF 내보내기 | ❌ | ✅ |
| 쿠키/스토리지 관리 | ❌ | ✅ |
| 네트워크 인터셉트 | ❌ | ✅ |
| JS 평가 | ✅ | ✅ |
| 접근성 트리 | ❌ | ✅ |
| 멀티탭 | ❌ | ✅ |
| 폼 자동화 | 부분 | ✅ 완전 지원 |

### 1.2 MCP 서버 시작 방법

```python
# 방법 1: Python API
from pybrowser.mcp.server import create_server

mcp = create_server(
    name="pybrowser",
    browser_type="chromium",   # chromium / firefox / webkit
    headless=True,
    max_pages=5,               # 동시 페이지 수
    timeout=30_000,            # 기본 타임아웃 (ms)
)
mcp.run()  # stdio 모드 (기본)

# 방법 2: CLI
# pybrowser mcp
# pybrowser mcp --browser firefox --no-headless

# 방법 3: Claude Desktop 설정
# ~/Library/Application Support/Claude/claude_desktop_config.json
# {
#   "mcpServers": {
#     "pybrowser": {
#       "command": "python",
#       "args": ["/path/to/pybrowser/examples/03_mcp_server.py"]
#     }
#   }
# }
```

---

## 2. Lightpanda MCP 도구 비교

Lightpanda의 11개 MCP 도구와 pybrowser 구현 간의 완전한 매핑.

| Lightpanda 도구 | pybrowser 도구 | 동작 차이 |
|----------------|---------------|----------|
| `goto` | `goto` | 동일. pybrowser는 `wait_until` 옵션 추가 |
| `back` | `back` | 동일 |
| `forward` | `forward` | 동일 |
| `reload` | `reload` | 동일 |
| `markdown` | `markdown` | 동일. pybrowser는 GFM 형식 완전 지원 |
| `links` | `links` | 동일. pybrowser는 `include_text` 옵션 추가 |
| `semantic_tree` | `semantic_tree` | 동일. pybrowser는 `max_depth` 옵션 추가 |
| `structured_data` | `structured_data` | 동일. pybrowser는 OpenGraph, JSON-LD 모두 지원 |
| `click` | `click` | 동일. pybrowser는 `force` 옵션 추가 |
| `fill` | `fill` | 동일. pybrowser는 `clear_first` 옵션 추가 |
| `evaluate` | `evaluate` | 동일. pybrowser는 `arg` 전달 지원 |
| *(없음)* | `screenshot` | pybrowser 전용 ✨ |
| *(없음)* | `pdf` | pybrowser 전용 ✨ |
| *(없음)* | `accessibility_tree` | pybrowser 전용 ✨ |
| *(없음)* | `get_page_info` | pybrowser 전용 ✨ |
| *(없음)* | `cookies_get` | pybrowser 전용 ✨ |
| *(없음)* | `cookies_set` | pybrowser 전용 ✨ |
| *(없음)* | `storage_get` | pybrowser 전용 ✨ |
| *(없음)* | `network_intercept` | pybrowser 전용 ✨ |
| *(없음)* | `wait_for_selector` | pybrowser 전용 ✨ |
| *(없음)* | `hover` | pybrowser 전용 ✨ |
| *(없음)* | `press_key` | pybrowser 전용 ✨ |
| *(없음)* | `select_option` | pybrowser 전용 ✨ |
| *(없음)* | `scroll` | pybrowser 전용 ✨ |
| *(없음)* | `new_tab` | pybrowser 전용 ✨ |
| *(없음)* | `switch_tab` | pybrowser 전용 ✨ |

---

## 3. FastMCP 구현 패턴

### 3.1 서버 초기화 및 상태 관리

```python
# src/pybrowser/mcp/server.py

from fastmcp import FastMCP
from playwright.async_api import async_playwright, Browser, Page
import asyncio
from typing import Any
import base64

def create_server(
    name: str = "pybrowser",
    browser_type: str = "chromium",
    headless: bool = True,
    max_pages: int = 5,
    timeout: int = 30_000,
) -> FastMCP:
    """Create and configure the MCP server."""

    mcp = FastMCP(name)

    # 서버 전역 상태
    state: dict[str, Any] = {
        "playwright": None,
        "browser": None,
        "page": None,      # 활성 페이지
        "pages": {},       # 탭 ID → Page 매핑
        "tab_counter": 0,
        "browser_type": browser_type,
        "headless": headless,
        "timeout": timeout,
    }

    # ──────────────────────────────────────────
    # 라이프사이클: startup / shutdown
    # ──────────────────────────────────────────

    @mcp.startup()
    async def startup():
        pw = await async_playwright().start()
        state["playwright"] = pw
        launcher = getattr(pw, browser_type)
        state["browser"] = await launcher.launch(headless=headless)
        # 첫 번째 탭 생성
        page = await state["browser"].new_page()
        tab_id = _new_tab_id(state)
        state["pages"][tab_id] = page
        state["page"] = page
        state["active_tab"] = tab_id

    @mcp.shutdown()
    async def shutdown():
        if state["browser"]:
            await state["browser"].close()
        if state["playwright"]:
            await state["playwright"].stop()

    # 도구 등록 (아래 섹션 참조)
    _register_navigation_tools(mcp, state)
    _register_content_tools(mcp, state)
    _register_interaction_tools(mcp, state)
    _register_advanced_tools(mcp, state)
    _register_tab_tools(mcp, state)

    return mcp


def _new_tab_id(state: dict) -> str:
    state["tab_counter"] += 1
    return f"tab_{state['tab_counter']}"


def _get_page(state: dict) -> Page:
    """활성 페이지 반환. 없으면 RuntimeError."""
    page = state.get("page")
    if page is None:
        raise RuntimeError("No active page. Call goto first.")
    return page
```

### 3.2 도구 등록 데코레이터 패턴

```python
def _register_navigation_tools(mcp: FastMCP, state: dict) -> None:

    @mcp.tool()
    async def goto(
        url: str,
        wait_until: str = "domcontentloaded",  # load | networkidle | commit
        timeout: int | None = None,
    ) -> dict:
        """
        Navigate to a URL and return page metadata.

        Args:
            url: The URL to navigate to (must include scheme: https://)
            wait_until: When to consider navigation succeeded
            timeout: Navigation timeout in milliseconds (default: server default)

        Returns:
            {url, title, status, content_type, load_time_ms}
        """
        page = _get_page(state)
        t = timeout or state["timeout"]

        import time
        start = time.monotonic()
        response = await page.goto(url, wait_until=wait_until, timeout=t)
        elapsed = int((time.monotonic() - start) * 1000)

        return {
            "url": page.url,
            "title": await page.title(),
            "status": response.status if response else None,
            "content_type": (
                response.headers.get("content-type", "") if response else ""
            ),
            "load_time_ms": elapsed,
        }
```

---

## 4. 핵심 탐색 도구 (P0)

### 4.1 `goto` — 페이지 이동

**Lightpanda 동등**: ✅ `goto`

```python
@mcp.tool()
async def goto(
    url: str,
    wait_until: str = "domcontentloaded",
    timeout: int | None = None,
) -> dict:
    """Navigate to a URL."""
```

**입력 스키마**:
```json
{
  "type": "object",
  "required": ["url"],
  "properties": {
    "url": {
      "type": "string",
      "description": "Full URL including scheme (https://example.com)",
      "format": "uri"
    },
    "wait_until": {
      "type": "string",
      "enum": ["commit", "domcontentloaded", "load", "networkidle"],
      "default": "domcontentloaded",
      "description": "When to consider navigation complete"
    },
    "timeout": {
      "type": "integer",
      "minimum": 0,
      "maximum": 300000,
      "description": "Timeout in milliseconds"
    }
  }
}
```

**출력 스키마**:
```json
{
  "type": "object",
  "properties": {
    "url": {"type": "string", "description": "Final URL (after redirects)"},
    "title": {"type": "string", "description": "Page title"},
    "status": {"type": "integer", "description": "HTTP status code"},
    "content_type": {"type": "string"},
    "load_time_ms": {"type": "integer", "description": "Navigation time in ms"}
  }
}
```

**구현**:
```python
import time

@mcp.tool()
async def goto(url: str, wait_until: str = "domcontentloaded", timeout: int | None = None) -> dict:
    page = _get_page(state)
    t = timeout or state["timeout"]
    start = time.monotonic()
    try:
        response = await page.goto(url, wait_until=wait_until, timeout=t)
    except Exception as e:
        raise _browser_error("Navigation failed", e, url=url)
    elapsed = int((time.monotonic() - start) * 1000)
    return {
        "url": page.url,
        "title": await page.title(),
        "status": response.status if response else None,
        "content_type": response.headers.get("content-type", "") if response else "",
        "load_time_ms": elapsed,
    }
```

---

### 4.2 `back` — 뒤로 가기

**Lightpanda 동등**: ✅ `back`

```python
@mcp.tool()
async def back(timeout: int | None = None) -> dict:
    """
    Navigate back in browser history.

    Returns:
        {url, title, success}
    """
    page = _get_page(state)
    t = timeout or state["timeout"]
    response = await page.go_back(wait_until="domcontentloaded", timeout=t)
    return {
        "url": page.url,
        "title": await page.title(),
        "success": response is not None,
    }
```

**입력**: `{ timeout?: integer }` | **출력**: `{ url, title, success }`

---

### 4.3 `forward` — 앞으로 가기

**Lightpanda 동등**: ✅ `forward`

```python
@mcp.tool()
async def forward(timeout: int | None = None) -> dict:
    """Navigate forward in browser history."""
    page = _get_page(state)
    t = timeout or state["timeout"]
    response = await page.go_forward(wait_until="domcontentloaded", timeout=t)
    return {
        "url": page.url,
        "title": await page.title(),
        "success": response is not None,
    }
```

---

### 4.4 `reload` — 페이지 새로고침

**Lightpanda 동등**: ✅ `reload`

```python
@mcp.tool()
async def reload(
    wait_until: str = "domcontentloaded",
    timeout: int | None = None,
) -> dict:
    """Reload the current page."""
    page = _get_page(state)
    t = timeout or state["timeout"]
    response = await page.reload(wait_until=wait_until, timeout=t)
    return {
        "url": page.url,
        "title": await page.title(),
        "status": response.status if response else None,
    }
```

---

## 5. 콘텐츠 추출 도구 (P0)

### 5.1 `markdown` — 페이지를 Markdown으로 변환

**Lightpanda 동등**: ✅ `markdown`

```python
@mcp.tool()
async def markdown(
    selector: str = "body",
    include_images: bool = False,
    max_length: int | None = None,
) -> dict:
    """
    Convert current page (or a section) to clean Markdown.

    Args:
        selector: CSS selector for the section to convert (default: body)
        include_images: Whether to include image alt text / links
        max_length: Truncate output to this many characters

    Returns:
        {markdown, char_count, truncated}
    """
    page = _get_page(state)

    # Playwright로 HTML 추출
    html = await page.inner_html(selector)

    # markdownify로 변환
    from markdownify import markdownify
    md = markdownify(
        html,
        heading_style="ATX",
        strip=[] if include_images else ["img"],
        newline_style="backslash",
    )

    # 정리: 과도한 빈줄 제거
    import re
    md = re.sub(r'\n{3,}', '\n\n', md).strip()

    truncated = False
    if max_length and len(md) > max_length:
        md = md[:max_length]
        truncated = True

    return {
        "markdown": md,
        "char_count": len(md),
        "truncated": truncated,
    }
```

**입력 스키마**:
```json
{
  "properties": {
    "selector": {"type": "string", "default": "body"},
    "include_images": {"type": "boolean", "default": false},
    "max_length": {"type": "integer", "minimum": 100}
  }
}
```

**출력 스키마**:
```json
{
  "properties": {
    "markdown": {"type": "string"},
    "char_count": {"type": "integer"},
    "truncated": {"type": "boolean"}
  }
}
```

---

### 5.2 `links` — 링크 목록 추출

**Lightpanda 동등**: ✅ `links`

```python
@mcp.tool()
async def links(
    selector: str = "body",
    include_text: bool = True,
    absolute_urls: bool = True,
    exclude_fragments: bool = True,
) -> dict:
    """
    Extract all links from the page.

    Returns:
        {links: [{href, text, title, rel}], count}
    """
    page = _get_page(state)
    base_url = page.url

    raw_links = await page.evaluate("""
        (opts) => {
            const anchors = document.querySelectorAll(opts.selector + ' a[href]');
            return Array.from(anchors).map(a => ({
                href: a.href,        // 브라우저가 절대 URL로 변환
                text: a.textContent.trim(),
                title: a.title || null,
                rel: a.rel || null,
            }));
        }
    """, {"selector": selector})

    # 필터링
    result = []
    seen = set()
    for link in raw_links:
        href = link["href"]
        if exclude_fragments and href.startswith("#"):
            continue
        if href in seen:
            continue
        seen.add(href)

        entry = {"href": href}
        if include_text:
            entry["text"] = link["text"]
        if link.get("title"):
            entry["title"] = link["title"]
        if link.get("rel"):
            entry["rel"] = link["rel"]
        result.append(entry)

    return {"links": result, "count": len(result)}
```

**출력 예시**:
```json
{
  "links": [
    {
      "href": "https://example.com/about",
      "text": "About Us",
      "title": null,
      "rel": null
    }
  ],
  "count": 42
}
```

---

### 5.3 `semantic_tree` — 시맨틱 트리 추출

**Lightpanda 동등**: ✅ `semantic_tree`

시맨틱 트리는 AI 에이전트가 페이지의 구조적 의미를 이해하기 위한 핵심 도구다.

```python
@mcp.tool()
async def semantic_tree(
    max_depth: int = 5,
    selector: str = "body",
    include_text: bool = True,
    include_attrs: bool = False,
    semantic_only: bool = True,
) -> dict:
    """
    Extract a hierarchical semantic tree of the page structure.

    Args:
        max_depth: Maximum depth of the tree (default: 5)
        selector: Root CSS selector (default: body)
        include_text: Include text content in nodes
        include_attrs: Include HTML attributes
        semantic_only: Only include semantic HTML elements (article, nav, main, etc.)

    Returns:
        Nested tree structure representing semantic document hierarchy
    """
    page = _get_page(state)

    SEMANTIC_TAGS = {
        "article", "aside", "details", "figcaption", "figure",
        "footer", "header", "main", "mark", "nav", "section",
        "summary", "time", "h1", "h2", "h3", "h4", "h5", "h6",
        "p", "ul", "ol", "li", "table", "thead", "tbody", "tr",
        "th", "td", "form", "input", "button", "select", "textarea",
        "a", "img", "video", "audio", "canvas", "dialog",
    }

    tree = await page.evaluate("""
        ([selector, maxDepth, includeText, includeAttrs, semanticTags]) => {
            const SEMANTIC = new Set(semanticTags);

            function buildTree(el, depth) {
                if (depth > maxDepth) return null;
                if (el.nodeType === Node.TEXT_NODE) return null;
                if (el.nodeType !== Node.ELEMENT_NODE) return null;

                const tag = el.tagName.toLowerCase();
                if (SEMANTIC && !SEMANTIC.has(tag)) {
                    // 하위 계속 탐색 (wrapper div 등 무시)
                    const children = Array.from(el.children)
                        .map(c => buildTree(c, depth))
                        .filter(Boolean);
                    return children.length === 1 ? children[0] :
                           children.length > 1 ? {tag: 'div', children} : null;
                }

                const node = {tag};

                if (includeAttrs) {
                    const attrs = {};
                    for (const attr of el.attributes) {
                        attrs[attr.name] = attr.value;
                    }
                    if (Object.keys(attrs).length) node.attrs = attrs;
                }

                if (includeText && el.children.length === 0) {
                    const text = el.textContent.trim();
                    if (text) node.text = text.slice(0, 200);
                }

                const children = Array.from(el.children)
                    .map(c => buildTree(c, depth + 1))
                    .filter(Boolean);
                if (children.length) node.children = children;

                return node;
            }

            const root = document.querySelector(selector);
            return root ? buildTree(root, 0) : null;
        }
    """, [selector, max_depth, include_text, include_attrs,
          list(SEMANTIC_TAGS) if semantic_only else []])

    return {
        "tree": tree,
        "selector": selector,
        "max_depth": max_depth,
    }
```

**출력 예시**:
```json
{
  "tree": {
    "tag": "main",
    "children": [
      {
        "tag": "article",
        "children": [
          {"tag": "h1", "text": "Getting Started with pybrowser"},
          {"tag": "p", "text": "pybrowser is a Python library..."},
          {
            "tag": "section",
            "children": [
              {"tag": "h2", "text": "Installation"},
              {"tag": "p", "text": "pip install pybrowser"}
            ]
          }
        ]
      },
      {
        "tag": "nav",
        "children": [
          {"tag": "a", "text": "Home", "attrs": {"href": "/"}},
          {"tag": "a", "text": "Docs", "attrs": {"href": "/docs"}}
        ]
      }
    ]
  },
  "selector": "body",
  "max_depth": 5
}
```

---

### 5.4 `structured_data` — 구조화 데이터 추출

**Lightpanda 동등**: ✅ `structured_data`

```python
@mcp.tool()
async def structured_data() -> dict:
    """
    Extract structured metadata from the page.

    Extracts:
    - JSON-LD (Schema.org)
    - OpenGraph (og:title, og:description, og:image, ...)
    - Twitter Card metadata
    - Meta tags (description, keywords, author)

    Returns:
        {json_ld, opengraph, twitter, meta}
    """
    page = _get_page(state)

    data = await page.evaluate("""
        () => {
            // JSON-LD
            const jsonLd = Array.from(
                document.querySelectorAll('script[type="application/ld+json"]')
            ).map(el => {
                try { return JSON.parse(el.textContent); }
                catch { return null; }
            }).filter(Boolean);

            // OpenGraph
            const og = {};
            document.querySelectorAll('meta[property^="og:"]').forEach(el => {
                og[el.getAttribute('property')] = el.getAttribute('content');
            });

            // Twitter Card
            const twitter = {};
            document.querySelectorAll('meta[name^="twitter:"]').forEach(el => {
                twitter[el.getAttribute('name')] = el.getAttribute('content');
            });

            // Standard meta
            const meta = {};
            ['description', 'keywords', 'author', 'robots', 'canonical'].forEach(name => {
                const el = document.querySelector(`meta[name="${name}"]`);
                if (el) meta[name] = el.getAttribute('content');
            });

            return {json_ld: jsonLd, opengraph: og, twitter, meta};
        }
    """)

    return data
```

---

### 5.5 `get_page_info` — 현재 페이지 정보

**Lightpanda 동등**: pybrowser 전용 ✨

```python
@mcp.tool()
async def get_page_info() -> dict:
    """
    Get current page metadata and state.

    Returns:
        {url, title, status, viewport, scroll, is_loaded}
    """
    page = _get_page(state)

    info = await page.evaluate("""
        () => ({
            url: location.href,
            title: document.title,
            readyState: document.readyState,
            viewport: {
                width: window.innerWidth,
                height: window.innerHeight,
                devicePixelRatio: window.devicePixelRatio,
            },
            scroll: {
                x: window.scrollX,
                y: window.scrollY,
                maxX: document.body.scrollWidth - window.innerWidth,
                maxY: document.body.scrollHeight - window.innerHeight,
            },
            docHeight: document.body.scrollHeight,
        })
    """)

    return info
```

---

## 6. 상호작용 도구 (P1)

### 6.1 `click` — 요소 클릭

**Lightpanda 동등**: ✅ `click`

```python
@mcp.tool()
async def click(
    selector: str,
    button: str = "left",
    click_count: int = 1,
    force: bool = False,
    timeout: int | None = None,
) -> dict:
    """
    Click an element on the page.

    Args:
        selector: CSS selector or XPath (prefix with `xpath=`)
        button: Mouse button (left | right | middle)
        click_count: Number of clicks (2 for double-click)
        force: Bypass actionability checks (scroll into view, etc.)
        timeout: Timeout in milliseconds

    Returns:
        {success, url_after, title_after}

    Raises:
        MCPError: If selector not found or element not clickable
    """
    page = _get_page(state)
    t = timeout or state["timeout"]

    url_before = page.url

    try:
        await page.click(
            selector,
            button=button,
            click_count=click_count,
            force=force,
            timeout=t,
        )
    except Exception as e:
        raise _browser_error("Click failed", e, selector=selector)

    # 클릭 후 내비게이션이 발생할 수 있음
    await page.wait_for_load_state("domcontentloaded", timeout=5_000)

    return {
        "success": True,
        "url_after": page.url,
        "navigation_occurred": page.url != url_before,
        "title_after": await page.title(),
    }
```

**입력 스키마**:
```json
{
  "required": ["selector"],
  "properties": {
    "selector": {
      "type": "string",
      "description": "CSS selector (e.g., '#submit-btn') or XPath (e.g., 'xpath=//button[@type=\"submit\"]')"
    },
    "button": {"type": "string", "enum": ["left", "right", "middle"], "default": "left"},
    "click_count": {"type": "integer", "minimum": 1, "maximum": 3, "default": 1},
    "force": {"type": "boolean", "default": false},
    "timeout": {"type": "integer"}
  }
}
```

---

### 6.2 `fill` — 폼 입력

**Lightpanda 동등**: ✅ `fill`

```python
@mcp.tool()
async def fill(
    selector: str,
    value: str,
    clear_first: bool = True,
    timeout: int | None = None,
) -> dict:
    """
    Fill a form field with text.

    Args:
        selector: CSS selector for the input element
        value: Text to enter
        clear_first: Clear existing content before typing
        timeout: Timeout in milliseconds

    Returns:
        {success, current_value}
    """
    page = _get_page(state)
    t = timeout or state["timeout"]

    try:
        if clear_first:
            await page.fill(selector, value, timeout=t)
        else:
            await page.type(selector, value, timeout=t)
    except Exception as e:
        raise _browser_error("Fill failed", e, selector=selector)

    # 실제 입력된 값 확인
    current_value = await page.input_value(selector)

    return {"success": True, "current_value": current_value}
```

---

### 6.3 `select_option` — 드롭다운 선택

**Lightpanda 동등**: pybrowser 전용 ✨

```python
@mcp.tool()
async def select_option(
    selector: str,
    value: str | None = None,
    label: str | None = None,
    index: int | None = None,
    timeout: int | None = None,
) -> dict:
    """
    Select an option in a <select> element.

    Provide one of: value, label, or index.

    Returns:
        {success, selected_values, selected_labels}
    """
    page = _get_page(state)
    t = timeout or state["timeout"]

    options = {}
    if value is not None:
        options["value"] = value
    elif label is not None:
        options["label"] = label
    elif index is not None:
        options["index"] = index
    else:
        raise ValueError("Provide one of: value, label, index")

    selected = await page.select_option(selector, timeout=t, **options)

    return {
        "success": True,
        "selected_values": selected,
    }
```

---

### 6.4 `scroll` — 스크롤

**Lightpanda 동등**: pybrowser 전용 ✨

```python
@mcp.tool()
async def scroll(
    selector: str | None = None,
    delta_x: int = 0,
    delta_y: int = 500,
) -> dict:
    """
    Scroll the page or a specific element.

    Args:
        selector: Element to scroll (None = scroll window)
        delta_x: Horizontal scroll amount in pixels
        delta_y: Vertical scroll amount in pixels (positive = down)

    Returns:
        {scroll_x, scroll_y, at_bottom}
    """
    page = _get_page(state)

    if selector:
        await page.evaluate("""
            ([sel, dx, dy]) => {
                const el = document.querySelector(sel);
                if (el) el.scrollBy(dx, dy);
            }
        """, [selector, delta_x, delta_y])
    else:
        await page.evaluate(
            "([dx, dy]) => window.scrollBy(dx, dy)",
            [delta_x, delta_y],
        )

    scroll_state = await page.evaluate("""
        () => ({
            scroll_x: window.scrollX,
            scroll_y: window.scrollY,
            at_bottom: (window.scrollY + window.innerHeight) >= document.body.scrollHeight - 10,
            at_top: window.scrollY === 0,
        })
    """)

    return scroll_state
```

---

### 6.5 `hover` — 마우스 호버

**Lightpanda 동등**: pybrowser 전용 ✨

```python
@mcp.tool()
async def hover(selector: str, timeout: int | None = None) -> dict:
    """
    Hover over an element to trigger hover states/tooltips.

    Returns:
        {success, selector}
    """
    page = _get_page(state)
    t = timeout or state["timeout"]

    try:
        await page.hover(selector, timeout=t)
    except Exception as e:
        raise _browser_error("Hover failed", e, selector=selector)

    return {"success": True, "selector": selector}
```

---

### 6.6 `press_key` — 키보드 입력

**Lightpanda 동등**: pybrowser 전용 ✨

```python
@mcp.tool()
async def press_key(
    key: str,
    selector: str | None = None,
    timeout: int | None = None,
) -> dict:
    """
    Press a keyboard key (optionally focused on an element).

    Key examples: "Enter", "Tab", "Escape", "ArrowDown", "Control+a", "Shift+Tab"

    Args:
        key: Key name or combination (Playwright key format)
        selector: Focus this element before pressing (optional)
        timeout: Timeout in milliseconds

    Returns:
        {success, key}
    """
    page = _get_page(state)
    t = timeout or state["timeout"]

    if selector:
        await page.focus(selector, timeout=t)

    await page.keyboard.press(key)

    return {"success": True, "key": key}
```

---

### 6.7 `wait_for_selector` — 선택자 대기

**Lightpanda 동등**: pybrowser 전용 ✨

```python
@mcp.tool()
async def wait_for_selector(
    selector: str,
    state: str = "visible",
    timeout: int | None = None,
) -> dict:
    """
    Wait until an element matches the expected state.

    Args:
        selector: CSS selector to wait for
        state: Expected state (attached | detached | visible | hidden)
        timeout: Max wait time in milliseconds

    Returns:
        {found, selector, state, elapsed_ms}
    """
    page = _get_page(state_dict)  # 로컬 변수명 충돌 방지
    t = timeout or state_dict["timeout"]

    import time
    start = time.monotonic()

    try:
        await page.wait_for_selector(selector, state=state, timeout=t)
        elapsed = int((time.monotonic() - start) * 1000)
        return {"found": True, "selector": selector, "state": state, "elapsed_ms": elapsed}
    except Exception:
        return {"found": False, "selector": selector, "state": state, "elapsed_ms": t}
```

---

## 7. 고급 도구 (P1/P2)

### 7.1 `evaluate` — JavaScript 실행

**Lightpanda 동등**: ✅ `evaluate`

```python
@mcp.tool()
async def evaluate(
    expression: str,
    arg: Any = None,
) -> dict:
    """
    Execute JavaScript in the page context.

    Args:
        expression: JavaScript expression or function body
                    Use arrow function for complex logic:
                    "(x) => x * 2"
        arg: Argument passed to the function (JSON-serializable)

    Returns:
        {result, type}

    Security Note:
        Only runs in the page's sandbox. Cannot access the server.
    """
    page = _get_page(state)

    try:
        if arg is not None:
            result = await page.evaluate(expression, arg)
        else:
            result = await page.evaluate(expression)
    except Exception as e:
        raise _browser_error("JavaScript evaluation failed", e, expression=expression[:100])

    return {
        "result": result,
        "type": type(result).__name__,
    }
```

**사용 예시**:
```json
// 입력
{
  "expression": "() => document.querySelectorAll('a').length"
}

// 출력
{
  "result": 42,
  "type": "int"
}

// 인수 전달
{
  "expression": "([selector, attr]) => document.querySelector(selector)?.getAttribute(attr)",
  "arg": ["#logo", "src"]
}
```

---

### 7.2 `interactive_elements` — 상호작용 요소 목록

**Lightpanda 동등**: pybrowser 전용 ✨

```python
@mcp.tool()
async def interactive_elements(
    include_hidden: bool = False,
) -> dict:
    """
    List all interactive elements on the page (buttons, inputs, links, selects).

    Useful for AI agents to understand what actions are available.

    Returns:
        {elements: [{tag, type, selector, text, placeholder, value, disabled}], count}
    """
    page = _get_page(state)

    elements = await page.evaluate("""
        (includeHidden) => {
            const selectors = [
                'a[href]', 'button', 'input', 'select', 'textarea',
                '[role="button"]', '[role="link"]', '[tabindex]',
                '[onclick]',
            ];

            const seen = new WeakSet();
            const result = [];

            for (const sel of selectors) {
                for (const el of document.querySelectorAll(sel)) {
                    if (seen.has(el)) continue;
                    seen.add(el);

                    const rect = el.getBoundingClientRect();
                    const isVisible = rect.width > 0 && rect.height > 0;
                    if (!includeHidden && !isVisible) continue;

                    const tag = el.tagName.toLowerCase();
                    result.push({
                        tag,
                        type: el.type || null,
                        id: el.id || null,
                        name: el.name || null,
                        text: el.textContent?.trim().slice(0, 100) || null,
                        placeholder: el.placeholder || null,
                        value: tag === 'input' ? el.value : null,
                        href: tag === 'a' ? el.href : null,
                        disabled: el.disabled || false,
                        aria_label: el.getAttribute('aria-label'),
                        role: el.getAttribute('role'),
                    });
                }
            }

            return result;
        }
    """, include_hidden)

    return {"elements": elements, "count": len(elements)}
```

---

### 7.3 `accessibility_tree` — 접근성 트리

**Lightpanda 동등**: pybrowser 전용 ✨

```python
@mcp.tool()
async def accessibility_tree(
    root_selector: str | None = None,
    interesting_only: bool = True,
) -> dict:
    """
    Get the Accessibility Tree of the page.

    The accessibility tree represents what screen readers and AI agents see —
    a simplified, semantic view of interactive and textual content.

    Args:
        root_selector: Limit tree to this element (default: full page)
        interesting_only: Filter out hidden/decorative elements

    Returns:
        {tree: {...}, role_counts}
    """
    page = _get_page(state)

    kwargs = {"interesting_only": interesting_only}
    if root_selector:
        root = await page.query_selector(root_selector)
        if root:
            kwargs["root"] = root

    snapshot = await page.accessibility.snapshot(**kwargs)

    # 역할별 통계
    role_counts: dict[str, int] = {}
    def count_roles(node):
        if not node:
            return
        role = node.get("role", "unknown")
        role_counts[role] = role_counts.get(role, 0) + 1
        for child in node.get("children", []):
            count_roles(child)

    count_roles(snapshot)

    return {"tree": snapshot, "role_counts": role_counts}
```

---

## 8. pybrowser 전용 도구 (P1)

### 8.1 `screenshot` — 스크린샷 캡처

**Lightpanda 동등**: ❌ (pybrowser 핵심 차별화 기능)

```python
@mcp.tool()
async def screenshot(
    selector: str | None = None,
    full_page: bool = False,
    format: str = "png",
    quality: int | None = None,
    path: str | None = None,
) -> dict:
    """
    Capture a screenshot of the page or a specific element.

    Args:
        selector: Capture only this element (default: viewport)
        full_page: Capture full scrollable page (ignores selector)
        format: Image format (png | jpeg | webp)
        quality: JPEG/WebP quality 0-100 (PNG ignores this)
        path: Save to file (returns base64 if None)

    Returns:
        {data_url, format, size_bytes, width, height}
        or {path, format, size_bytes} if path is provided
    """
    page = _get_page(state)

    kwargs = {"type": format, "full_page": full_page}
    if quality and format in ("jpeg", "webp"):
        kwargs["quality"] = quality

    if selector and not full_page:
        element = await page.query_selector(selector)
        if not element:
            raise _browser_error("Element not found", ValueError(selector), selector=selector)
        data = await element.screenshot(**{k: v for k, v in kwargs.items() if k != "full_page"})
    else:
        if path:
            kwargs["path"] = path
        data = await page.screenshot(**kwargs)

    if path:
        import os
        return {"path": path, "format": format, "size_bytes": os.path.getsize(path)}

    # base64 인코딩
    b64 = base64.b64encode(data).decode()
    data_url = f"data:image/{format};base64,{b64}"

    # 이미지 크기 확인
    from io import BytesIO
    try:
        from PIL import Image
        img = Image.open(BytesIO(data))
        width, height = img.size
    except ImportError:
        width, height = None, None

    return {
        "data_url": data_url,
        "format": format,
        "size_bytes": len(data),
        "width": width,
        "height": height,
    }
```

---

### 8.2 `pdf` — PDF 내보내기

**Lightpanda 동등**: ❌ (pybrowser 전용)

```python
@mcp.tool()
async def pdf(
    path: str | None = None,
    format: str = "A4",
    print_background: bool = True,
    landscape: bool = False,
    margin: dict | None = None,
) -> dict:
    """
    Export the current page as a PDF.

    Note: Only works with Chromium browser.

    Args:
        path: Save to file (returns base64 if None)
        format: Paper format (A4 | Letter | Legal | Tabloid | A3 | A5)
        print_background: Include CSS backgrounds
        landscape: Landscape orientation
        margin: Page margins {"top": "1cm", "right": "1cm", "bottom": "1cm", "left": "1cm"}

    Returns:
        {data_url, size_bytes} or {path, size_bytes}
    """
    page = _get_page(state)

    kwargs = {
        "format": format,
        "print_background": print_background,
        "landscape": landscape,
    }
    if margin:
        kwargs["margin"] = margin
    if path:
        kwargs["path"] = path

    try:
        data = await page.pdf(**kwargs)
    except Exception as e:
        if "chromium" not in str(e).lower():
            raise _browser_error("PDF export failed", e)
        raise _browser_error(
            "PDF export requires Chromium browser",
            e,
            hint="Restart server with browser_type='chromium'",
        )

    if path:
        import os
        return {"path": path, "size_bytes": os.path.getsize(path)}

    b64 = base64.b64encode(data).decode()
    return {
        "data_url": f"data:application/pdf;base64,{b64}",
        "size_bytes": len(data),
    }
```

---

### 8.3 `cookies_get` / `cookies_set` — 쿠키 관리

**Lightpanda 동등**: ❌ (pybrowser 전용)

```python
@mcp.tool()
async def cookies_get(urls: list[str] | None = None) -> dict:
    """
    Get cookies for the current context.

    Args:
        urls: Filter cookies by URL (default: all cookies)

    Returns:
        {cookies: [{name, value, domain, path, expires, httpOnly, secure, sameSite}]}
    """
    page = _get_page(state)
    context = page.context

    kwargs = {}
    if urls:
        kwargs["urls"] = urls

    cookies = await context.cookies(**kwargs)
    return {"cookies": cookies, "count": len(cookies)}


@mcp.tool()
async def cookies_set(cookies: list[dict]) -> dict:
    """
    Set cookies in the current context.

    Cookie object format:
        {name, value, url?, domain?, path?, expires?, httpOnly?, secure?, sameSite?}

    Returns:
        {success, count}
    """
    page = _get_page(state)
    context = page.context
    await context.add_cookies(cookies)
    return {"success": True, "count": len(cookies)}
```

---

### 8.4 `storage_get` — 로컬/세션 스토리지

**Lightpanda 동등**: ❌ (pybrowser 전용)

```python
@mcp.tool()
async def storage_get(
    storage_type: str = "local",
    key: str | None = None,
) -> dict:
    """
    Read localStorage or sessionStorage.

    Args:
        storage_type: "local" or "session"
        key: Specific key to get (default: all keys)

    Returns:
        {storage: {key: value, ...}} or {value: "..."}
    """
    page = _get_page(state)

    if storage_type not in ("local", "session"):
        raise ValueError("storage_type must be 'local' or 'session'")

    storage_obj = f"{storage_type}Storage"

    if key:
        value = await page.evaluate(f"(k) => {storage_obj}.getItem(k)", key)
        return {"value": value, "key": key}

    all_data = await page.evaluate(f"""
        () => {{
            const result = {{}};
            for (let i = 0; i < {storage_obj}.length; i++) {{
                const k = {storage_obj}.key(i);
                result[k] = {storage_obj}.getItem(k);
            }}
            return result;
        }}
    """)

    return {"storage": all_data, "count": len(all_data)}
```

---

### 8.5 `new_tab` / `switch_tab` — 멀티탭

**Lightpanda 동등**: ❌ (pybrowser 전용 — Lightpanda는 단일 탭만 지원)

```python
@mcp.tool()
async def new_tab(url: str | None = None) -> dict:
    """
    Open a new browser tab.

    Args:
        url: Navigate to this URL after opening (optional)

    Returns:
        {tab_id, url, title}
    """
    browser: Browser = state["browser"]

    # 기존 컨텍스트에서 새 페이지
    context = state["page"].context
    new_page = await context.new_page()

    tab_id = _new_tab_id(state)
    state["pages"][tab_id] = new_page
    state["page"] = new_page
    state["active_tab"] = tab_id

    if url:
        await new_page.goto(url, wait_until="domcontentloaded")

    return {
        "tab_id": tab_id,
        "url": new_page.url,
        "title": await new_page.title(),
        "total_tabs": len(state["pages"]),
    }


@mcp.tool()
async def switch_tab(tab_id: str) -> dict:
    """
    Switch to a different tab.

    Args:
        tab_id: Tab ID returned by new_tab

    Returns:
        {tab_id, url, title}
    """
    if tab_id not in state["pages"]:
        available = list(state["pages"].keys())
        raise ValueError(f"Tab '{tab_id}' not found. Available: {available}")

    page = state["pages"][tab_id]
    state["page"] = page
    state["active_tab"] = tab_id

    return {
        "tab_id": tab_id,
        "url": page.url,
        "title": await page.title(),
    }
```

---

## 9. 에러 처리 패턴

### 9.1 에러 타입 계층

```python
# src/pybrowser/mcp/errors.py

from fastmcp.exceptions import MCPError


class BrowserError(MCPError):
    """Base class for browser-related errors."""
    pass


class NavigationError(BrowserError):
    """Navigation failed (timeout, DNS error, etc.)."""
    pass


class SelectorError(BrowserError):
    """CSS selector not found or element not interactable."""
    pass


class JavaScriptError(BrowserError):
    """JavaScript execution failed in page context."""
    pass


class BrowserNotReadyError(BrowserError):
    """Browser or page not initialized."""
    pass
```

### 9.2 공통 에러 변환 함수

```python
# src/pybrowser/mcp/errors.py (continued)

from playwright.async_api import TimeoutError as PlaywrightTimeoutError
from playwright.async_api import Error as PlaywrightError


def _browser_error(message: str, cause: Exception, **context) -> MCPError:
    """
    Convert Playwright exceptions to MCP-friendly errors.

    Args:
        message: Human-readable error description
        cause: Original exception
        **context: Additional context (selector, url, etc.)

    Returns:
        MCPError with structured detail
    """
    detail = {"message": message, "cause": str(cause)}
    detail.update(context)

    cause_str = str(cause).lower()

    if isinstance(cause, PlaywrightTimeoutError):
        detail["hint"] = "Try increasing the timeout parameter"
        return NavigationError(
            f"Timeout: {message}. Waited {context.get('timeout', '?')}ms",
            data=detail,
        )

    if "selector" in cause_str or "not found" in cause_str:
        detail["hint"] = "Check the selector using browser DevTools"
        return SelectorError(
            f"Element not found: {context.get('selector', '?')}",
            data=detail,
        )

    if "net::" in cause_str or "dns" in cause_str:
        detail["hint"] = "Check network connectivity and URL"
        return NavigationError(
            f"Network error: {message}",
            data=detail,
        )

    return BrowserError(message, data=detail)
```

### 9.3 에러 응답 예시

```json
// 타임아웃 에러
{
  "error": {
    "code": -32603,
    "message": "Timeout: Navigation failed. Waited 30000ms",
    "data": {
      "message": "Navigation failed",
      "cause": "Timeout 30000ms exceeded.",
      "url": "https://slow-site.example.com",
      "hint": "Try increasing the timeout parameter"
    }
  }
}

// 선택자 에러
{
  "error": {
    "code": -32603,
    "message": "Element not found: #submit-button",
    "data": {
      "message": "Click failed",
      "selector": "#submit-button",
      "hint": "Check the selector using browser DevTools"
    }
  }
}

// JavaScript 실행 에러
{
  "error": {
    "code": -32603,
    "message": "JavaScript evaluation failed",
    "data": {
      "expression": "() => unknownFn()",
      "cause": "ReferenceError: unknownFn is not defined"
    }
  }
}
```

### 9.4 재시도 패턴

```python
# AI 에이전트가 활용할 수 있는 재시도 흐름

# 1. 선택자 실패 → interactive_elements로 대안 탐색
try:
    await click({"selector": "#submit"})
except SelectorError:
    elements = await interactive_elements({})
    # 에이전트가 버튼 목록에서 제출 버튼 식별

# 2. 타임아웃 → wait_for_selector 후 재시도
try:
    await goto({"url": "https://example.com", "wait_until": "networkidle"})
except NavigationError:
    await goto({"url": "https://example.com", "wait_until": "domcontentloaded"})
    await wait_for_selector({"selector": "main", "timeout": 10000})

# 3. 페이지 로딩 대기 패턴
result = await goto({"url": url})
if result["status"] != 200:
    # 에이전트가 상태 코드에 따라 처리
    pass
```

---

## 10. 입출력 JSON 스키마 레퍼런스

### 10.1 전체 도구 목록

| 도구 | 카테고리 | Lightpanda | 우선순위 |
|------|---------|-----------|---------|
| `goto` | 탐색 | ✅ | P0 |
| `back` | 탐색 | ✅ | P0 |
| `forward` | 탐색 | ✅ | P0 |
| `reload` | 탐색 | ✅ | P0 |
| `markdown` | 콘텐츠 | ✅ | P0 |
| `links` | 콘텐츠 | ✅ | P0 |
| `semantic_tree` | 콘텐츠 | ✅ | P0 |
| `structured_data` | 콘텐츠 | ✅ | P0 |
| `get_page_info` | 콘텐츠 | ✨ | P0 |
| `click` | 상호작용 | ✅ | P1 |
| `fill` | 상호작용 | ✅ | P1 |
| `evaluate` | 스크립트 | ✅ | P1 |
| `interactive_elements` | 콘텐츠 | ✨ | P1 |
| `select_option` | 상호작용 | ✨ | P1 |
| `scroll` | 상호작용 | ✨ | P1 |
| `hover` | 상호작용 | ✨ | P1 |
| `press_key` | 상호작용 | ✨ | P1 |
| `wait_for_selector` | 대기 | ✨ | P1 |
| `accessibility_tree` | 접근성 | ✨ | P1 |
| `screenshot` | 캡처 | ✨ | P1 |
| `pdf` | 내보내기 | ✨ | P1 |
| `cookies_get` | 스토리지 | ✨ | P2 |
| `cookies_set` | 스토리지 | ✨ | P2 |
| `storage_get` | 스토리지 | ✨ | P2 |
| `new_tab` | 탭 관리 | ✨ | P2 |
| `switch_tab` | 탭 관리 | ✨ | P2 |

### 10.2 공통 응답 필드

모든 도구의 에러 응답은 MCP JSON-RPC 2.0 규격을 따른다:

```typescript
// 성공 응답
interface SuccessResponse<T> {
  result: T;
}

// 에러 응답
interface ErrorResponse {
  error: {
    code: number;     // -32603 = Internal Error
    message: string;  // 인간 친화적 메시지
    data?: {          // 추가 컨텍스트
      cause?: string;
      selector?: string;
      url?: string;
      hint?: string;
    };
  };
}
```

### 10.3 타입 매핑 (Python → JSON Schema)

| Python 타입 | JSON Schema |
|------------|-------------|
| `str` | `{"type": "string"}` |
| `int` | `{"type": "integer"}` |
| `float` | `{"type": "number"}` |
| `bool` | `{"type": "boolean"}` |
| `list[str]` | `{"type": "array", "items": {"type": "string"}}` |
| `dict` | `{"type": "object"}` |
| `str \| None` | `{"type": "string", "nullable": true}` |
| `Any` | `{}` |

FastMCP는 Python 타입 힌트에서 JSON Schema를 자동 생성한다:

```python
@mcp.tool()
async def my_tool(
    url: str,                    # required string
    timeout: int | None = None,  # optional integer
    options: dict = {},          # optional object
) -> dict:
    ...
# FastMCP가 위 시그니처로 JSON Schema를 자동 생성
```

---

## 11. 도구 테스트 가이드

### 11.1 단위 테스트 구조

```python
# tests/mcp/test_tools.py

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from pybrowser.mcp.server import create_server


@pytest.fixture
async def mcp_client():
    """Create a test MCP client with a mock page."""
    mcp = create_server(headless=True)

    # Mock the state with a fake page
    mock_page = AsyncMock()
    mock_page.url = "https://example.com"
    mock_page.title = AsyncMock(return_value="Example Domain")
    mock_page.goto = AsyncMock(return_value=MagicMock(status=200, headers={}))
    mock_page.inner_html = AsyncMock(return_value="<h1>Hello</h1>")
    mock_page.evaluate = AsyncMock(return_value=[])

    # Inject mock state
    async with mcp.test_client() as client:
        client._state["page"] = mock_page
        yield client, mock_page


@pytest.mark.asyncio
async def test_goto(mcp_client):
    client, mock_page = mcp_client
    result = await client.call_tool("goto", {"url": "https://example.com"})

    assert result["url"] == "https://example.com"
    assert result["title"] == "Example Domain"
    assert result["status"] == 200
    mock_page.goto.assert_called_once()


@pytest.mark.asyncio
async def test_goto_timeout():
    """Test that timeout errors are properly converted."""
    from playwright.async_api import TimeoutError as PlaywrightTimeout

    client, mock_page = mcp_client
    mock_page.goto.side_effect = PlaywrightTimeout("Timeout exceeded")

    with pytest.raises(NavigationError) as exc_info:
        await client.call_tool("goto", {"url": "https://slow.example.com", "timeout": 1000})

    assert "Timeout" in str(exc_info.value)
    assert "hint" in exc_info.value.data
```

### 11.2 통합 테스트 (실제 브라우저)

```python
# tests/mcp/test_integration.py

import pytest
from pybrowser.mcp.server import create_server


@pytest.fixture(scope="session")
async def live_mcp():
    """실제 Chromium으로 통합 테스트."""
    mcp = create_server(browser_type="chromium", headless=True)
    await mcp._startup()
    yield mcp
    await mcp._shutdown()


@pytest.mark.integration
@pytest.mark.asyncio
async def test_full_flow(live_mcp):
    """Wikipedia 페이지에서 전체 도구 흐름 테스트."""
    client = live_mcp.test_client()

    # 1. 탐색
    result = await client.call_tool("goto", {
        "url": "https://en.wikipedia.org/wiki/Python_(programming_language)"
    })
    assert result["status"] == 200
    assert "Python" in result["title"]

    # 2. Markdown 변환
    md = await client.call_tool("markdown", {"max_length": 1000})
    assert "# Python" in md["markdown"]
    assert md["truncated"] == True

    # 3. 링크 추출
    links = await client.call_tool("links", {})
    assert links["count"] > 50

    # 4. 시맨틱 트리
    tree = await client.call_tool("semantic_tree", {"max_depth": 3})
    assert tree["tree"]["tag"] in ("main", "body", "div")

    # 5. 스크린샷
    ss = await client.call_tool("screenshot", {"format": "png"})
    assert ss["data_url"].startswith("data:image/png;base64,")
    assert ss["size_bytes"] > 1000
```

### 11.3 Claude Desktop 수동 테스트 스크립트

```python
# tests/mcp/manual_test.py
"""
Claude Desktop에서 아래 프롬프트로 테스트:

1. "pybrowser를 사용해서 https://news.ycombinator.com 페이지를 열고 상위 5개 링크를 알려줘"
2. "현재 페이지를 스크린샷 찍어줘"
3. "페이지를 Markdown으로 변환해줘"
4. "structured_data를 추출해줘"
5. "새 탭에서 https://example.com을 열어줘"
"""
```

---

## 부록: Lightpanda MCP 프로토콜 상세

Lightpanda의 MCP 구현(Zig)과 pybrowser(Python/FastMCP)의 프로토콜 레벨 동작은 동일하다:

```
┌─────────────────────────────────────────────────┐
│              MCP JSON-RPC 2.0 over stdio          │
├─────────────────────────────────────────────────┤
│  초기화:                                          │
│  Client → {"method": "initialize", ...}           │
│  Server → {"result": {"capabilities": {...}}}     │
│                                                   │
│  도구 호출:                                       │
│  Client → {"method": "tools/call",                │
│             "params": {"name": "goto",            │
│                        "arguments": {"url": ...}}}│
│  Server → {"result": {"content": [{"type": "text" │
│                                    "text": "..."}]}}│
│                                                   │
│  도구 목록:                                       │
│  Client → {"method": "tools/list"}                │
│  Server → {"result": {"tools": [...]}}            │
└─────────────────────────────────────────────────┘
```

FastMCP가 이 프로토콜을 완전 자동으로 처리하므로 pybrowser 구현자는 비즈니스 로직에만 집중하면 된다.
