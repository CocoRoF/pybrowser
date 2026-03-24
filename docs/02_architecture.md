# pybrowser 아키텍처 설계

> 문서 버전: 0.1.0
> Lightpanda(Zig) 아키텍처를 Python asyncio 기반으로 재해석한 설계

---

## 1. 설계 철학

### 1.1 Lightpanda와의 핵심 차이

Lightpanda는 **브라우저 엔진 자체를 직접 구현**했다. Zig로 HTML 파서, DOM, JS 엔진(V8), HTTP 클라이언트, CDP 서버를 모두 직접 작성했다.

pybrowser는 다른 전략을 취한다: **기존 성숙한 라이브러리를 조합하되, 그 위에 깔끔한 Python API와 AI agent 통합 레이어를 제공한다.**

```
Lightpanda 전략 (Bottom-up)       pybrowser 전략 (Top-down)
─────────────────────────         ──────────────────────────
Zig으로 브라우저 직접 구현          Python API + MCP 서버 (신규)
HTML 파서 (html5ever FFI)   →     Playwright (기존 라이브러리 활용)
DOM (Slab 할당자)                  lxml/html5lib (기존)
V8 바인딩                          httpx (기존)
libcurl                           FastMCP (기존)
CDP WebSocket 서버
MCP 도구 11개
```

**결과**: pybrowser는 코드량 1/10로 더 많은 기능을 제공한다.

### 1.2 두 가지 동작 모드

```
┌─────────────────────────────────────────────────────────────┐
│                         pybrowser                           │
├──────────────────────────┬──────────────────────────────────┤
│   Lite Mode (경량 모드)   │      Full Mode (완전 모드)        │
│                          │                                  │
│  httpx + lxml/html5lib   │   Playwright (Chromium/FF/WK)   │
│                          │                                  │
│  ✅ JS 없는 정적 페이지   │  ✅ JS 렌더링 필수 페이지         │
│  ✅ 30-50MB RAM          │  ✅ 스크린샷 / PDF                │
│  ✅ 빠른 시작 (<1초)      │  ✅ 멀티탭 / 쿠키 관리            │
│  ✅ 대량 배치 처리        │  ✅ 네트워크 인터셉트              │
│  ❌ JS 실행 불가          │  ⚠️ 200-400MB RAM (Chromium)    │
└──────────────────────────┴──────────────────────────────────┘
         │                              │
         └──────────────┬───────────────┘
                        │
               FastMCP 서버 (공통)
               25+ AI Agent 도구
```

---

## 2. 전체 시스템 아키텍처

```
╔══════════════════════════════════════════════════════════════════════╗
║                        외부 인터페이스                                ║
╠══════════════╦═══════════════════╦══════════════════════════════════╣
║  Python API  ║   MCP 클라이언트   ║      CDP 클라이언트               ║
║  (직접 사용) ║ (Claude/GPT/Cursor)║  (Puppeteer/Playwright/chromedp) ║
╠══════════════╩═══════════════════╩══════════════════════════════════╣
║                                                                      ║
║  ┌─────────────────────────────────────────────────────────────┐    ║
║  │                    pybrowser 코어                            │    ║
║  │                                                             │    ║
║  │  ┌─────────────┐    ┌─────────────┐    ┌────────────────┐  │    ║
║  │  │  MCP Server  │    │  CDP Server  │    │  Python API    │  │    ║
║  │  │  (FastMCP)   │    │  (websockets)│    │  Browser/Page  │  │    ║
║  │  └──────┬───────┘    └──────┬───────┘    └───────┬────────┘  │    ║
║  │         │                   │                    │           │    ║
║  │         └───────────────────┴────────────────────┘           │    ║
║  │                             │                                │    ║
║  │                    ┌────────▼────────┐                       │    ║
║  │                    │  BrowserManager │                       │    ║
║  │                    │  (풀링/라우팅)   │                       │    ║
║  │                    └────────┬────────┘                       │    ║
║  │                             │                                │    ║
║  │          ┌──────────────────┴──────────────────┐            │    ║
║  │          │                                     │            │    ║
║  │  ┌───────▼────────┐                 ┌──────────▼──────────┐ │    ║
║  │  │   Full Mode    │                 │     Lite Mode       │ │    ║
║  │  │  (Playwright)  │                 │  (httpx + lxml)     │ │    ║
║  │  └───────┬────────┘                 └──────────┬──────────┘ │    ║
║  │          │                                     │            │    ║
║  │  ┌───────▼────────┐                 ┌──────────▼──────────┐ │    ║
║  │  │   Chromium     │                 │   Content Parser    │ │    ║
║  │  │   Firefox      │                 │   lxml / html5lib   │ │    ║
║  │  │   WebKit       │                 │   markdownify       │ │    ║
║  │  └────────────────┘                 │   trafilatura       │ │    ║
║  │                                     │   extruct           │ │    ║
║  │                                     └─────────────────────┘ │    ║
║  └─────────────────────────────────────────────────────────────┘    ║
╚══════════════════════════════════════════════════════════════════════╝
```

---

## 3. 레이어별 아키텍처

### 3.1 레이어 구조 (Lightpanda 5계층 대응)

```
Lightpanda (Zig)              pybrowser (Python)
══════════════════            ═════════════════════════════════
src/mcp/           →          src/pybrowser/mcp/
  tools.zig                     server.py  (FastMCP, 25+ 도구)
  SemanticTree.zig              [Page.semantic_tree()로 위임]
  markdown.zig                  [markdownify 라이브러리]

src/cdp/           →          src/pybrowser/cdp/
  cdp.zig                       server.py  (asyncio WebSocket)
  domains/*.zig                 [Playwright CDP 세션으로 위임]
  Notification.zig              [asyncio Event로 대체]
  Node.zig                      [Playwright가 nodeId 관리]

src/browser/       →          src/pybrowser/browser/
  Page.zig (140KB)              page.py    (25개 메서드)
  App.zig                       browser.py (Browser 클래스)
  Session.zig                   context.py (BrowserContext)
                                lite.py    (LiteBrowser)

src/network/       →          src/pybrowser/network/
  Client.zig                    client.py  (httpx AsyncClient)
  EventLoop                     [asyncio 이벤트 루프]

src/html5ever/     →          src/pybrowser/parser/
  (Rust FFI)                    html.py    (lxml + html5lib)
```

### 3.2 의존성 방향 (단방향 흐름 보장)

```
           외부 인터페이스 (MCP / CDP / Python API)
                          │
                    ┌─────▼──────┐
                    │ mcp/server │  ← 최상위: 도구 정의만
                    └─────┬──────┘
                          │
                    ┌─────▼──────┐
                    │  browser/  │  ← Page, Browser, Context
                    │   page.py  │
                    └──┬─────┬───┘
                       │     │
              ┌────────▼┐  ┌─▼───────────┐
              │ network/ │  │   parser/   │
              │ client.py│  │   html.py   │
              └──────────┘  └─────────────┘
                       │
              ┌────────▼──────────┐
              │  외부 라이브러리   │
              │  Playwright        │
              │  httpx / lxml      │
              │  FastMCP           │
              └───────────────────┘
```

**규칙**: 상위 레이어만 하위 레이어를 참조. 역방향 의존성 없음.

---

## 4. asyncio 이벤트 루프 설계

### 4.1 Lightpanda의 단일 스레드 poll() vs pybrowser의 asyncio

Lightpanda:
```
단일 스레드 → posix.poll() → 모든 I/O 비동기 처리
  ├── HTTP 응답 대기 (curl_multi + poll)
  ├── CDP WebSocket 메시지 수신 (poll)
  └── JS 실행 완료 대기 (V8 내부)
```

pybrowser:
```
asyncio 이벤트 루프 → 동일한 단일 스레드 비동기 패턴
  ├── HTTP 응답 대기 (httpx / Playwright 내부)
  ├── CDP WebSocket 메시지 수신 (websockets)
  └── Playwright 명령 완료 대기 (Playwright 내부)
```

### 4.2 핵심 asyncio 패턴

```python
# pybrowser의 핵심 asyncio 패턴
import asyncio

class Browser:
    async def __aenter__(self):
        # 브라우저 프로세스 시작 (1회)
        self._pw = await async_playwright().start()
        self._browser = await self._pw.chromium.launch(headless=True)
        return self

    async def new_page(self) -> Page:
        # 새 탭 생성 (빠름: 프로세스 재사용)
        pw_page = await self._browser.new_page()
        return Page(pw_page)


# MCP 서버 + 브라우저 동시 실행 패턴
async def main():
    async with Browser() as browser:
        # MCP 서버와 브라우저가 동일 이벤트 루프에서 공존
        mcp_task = asyncio.create_task(mcp_server.run_async())
        cdp_task = asyncio.create_task(cdp_server.start())
        await asyncio.gather(mcp_task, cdp_task)
```

### 4.3 이벤트 흐름 — Lightpanda Notification 패턴 → asyncio

Lightpanda `Notification.zig`:
```zig
// 연결당 독립 Notification 인스턴스
// DoublyLinkedList 기반 observer
notification.dispatch(.page_navigated, page);
```

pybrowser asyncio 등가물:
```python
# asyncio.Event 또는 callback 기반 observer
class PageEventBus:
    """
    Lightpanda의 Notification.zig를 Python asyncio로 구현.
    연결당 독립 인스턴스 → 이벤트 누출 방지.
    """
    def __init__(self):
        self._listeners: dict[str, list[callable]] = {}

    def on(self, event: str, callback: callable) -> None:
        self._listeners.setdefault(event, []).append(callback)

    async def emit(self, event: str, data=None) -> None:
        for cb in self._listeners.get(event, []):
            if asyncio.iscoroutinefunction(cb):
                await cb(data)
            else:
                cb(data)

# 사용 예시:
bus = PageEventBus()
bus.on("page_navigated", lambda url: print(f"Navigated to {url}"))
bus.on("http_request_start", lambda req: print(f"Fetching {req.url}"))
```

### 4.4 브라우저 풀링 — Chromium 시작 비용 분산

```python
# Lightpanda는 <100ms 시작 (V8 스냅샷 임베딩)
# pybrowser는 Chromium 시작 1-3초 → 풀링으로 완화

import asyncio
from contextlib import asynccontextmanager

class BrowserPool:
    """
    Chromium 인스턴스 풀.
    최초 N개 시작 후 재사용 → 요청당 오버헤드 없음.

    Lightpanda의 Snapshot.zig(<100ms 시작)에 대응하는 전략.
    """

    def __init__(self, browser: Browser, size: int = 3):
        self._browser = browser
        self._pool: asyncio.Queue = asyncio.Queue(maxsize=size)
        self._size = size

    async def warm_up(self) -> None:
        """서버 시작 시 풀 워밍업."""
        pages = await asyncio.gather(*[
            self._browser.new_page() for _ in range(self._size)
        ])
        for page in pages:
            await self._pool.put(page)

    @asynccontextmanager
    async def acquire(self):
        page = await self._pool.get()
        try:
            yield page
        finally:
            # 페이지 초기화 후 풀에 반환
            await page.goto("about:blank")
            await self._pool.put(page)

# 성능 예시:
# 풀 없이: 요청 1 = 2.5초, 요청 2 = 2.5초, 요청 3 = 2.5초
# 풀 사용: 워밍업 3초, 요청 1 = 0.3초, 요청 2 = 0.3초, 요청 3 = 0.3초
```

---

## 5. Playwright 연동 아키텍처

### 5.1 Playwright 내부 구조 이해

```
Playwright-Python (클라이언트)
        │ WebSocket JSON-RPC
        ▼
Playwright Server (Node.js 내장)
        │ CDP (Chrome DevTools Protocol)
        ▼
Chromium / Firefox / WebKit (실제 브라우저)
```

pybrowser는 Playwright-Python을 통해 Chromium에 접근한다.
`page.evaluate()`는 Playwright → Playwright Server → CDP → Chromium으로 전달된다.

### 5.2 CDP 직접 접근 (고급)

```python
# Playwright를 통해 CDP 메시지를 직접 전송 가능
# Lightpanda의 CDP 도메인 구현과 동등한 기능

from playwright.async_api import async_playwright

async def cdp_direct_access():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()

        # CDP 세션 직접 생성
        cdp = await page.context.new_cdp_session(page)

        # Network 도메인 활성화 (Lightpanda의 Network.enable)
        await cdp.send("Network.enable")

        # 이벤트 구독 (Lightpanda의 Notification.register)
        cdp.on("Network.responseReceived", lambda event: (
            print(f"Response: {event['response']['url']}")
        ))

        # 페이지 이동
        await page.goto("https://example.com")

        # DOM 정보 조회 (Lightpanda의 DOM.getDocument)
        doc = await cdp.send("DOM.getDocument")
        print(f"Root nodeId: {doc['root']['nodeId']}")
```

### 5.3 pybrowser CDP 서버 — Puppeteer 직접 연결

```
Puppeteer (외부)          pybrowser CDPServer         Playwright
──────────────            ──────────────────          ──────────
                  WebSocket
TCP connect ──────────────►  asyncio handler
GET /json/version ────────►  {"webSocketDebuggerUrl": "ws://..."}
                  ◄──────────
WebSocket upgrade ────────►  websockets.serve()
Target.setAutoAttach ─────►  dispatch() ──────────────► page = browser.new_page()
Page.navigate ────────────►  handle_page() ────────────► page.goto(url)
                  ◄──────────────────────────────────── {"url": ..., "status": 200}
Runtime.evaluate ─────────►  handle_runtime() ─────────► page.evaluate(expr)
                  ◄──────────────────────────────────── {"result": ...}
Page.captureScreenshot ───►  handle_page() ─────────────► page.screenshot()
                  ◄──────────────────────────────────── {"data": "base64..."}
```

**Lightpanda 대비 차이점**:
- Lightpanda: 17개 CDP 도메인 직접 구현 (cdp/domains/*.zig)
- pybrowser: 기본 CDP 메시지 → Playwright 위임, 고급 기능은 Playwright CDP 세션 활용

---

## 6. MCP 서버 아키텍처

### 6.1 FastMCP 기반 서버 구조

```python
# Lightpanda: tools.zig 34KB, 11개 도구를 Zig으로 직접 구현
# pybrowser: FastMCP 데코레이터로 25+개 도구를 간결하게 선언

from fastmcp import FastMCP
from pybrowser import Browser

mcp = FastMCP("pybrowser")
browser = Browser()

@mcp.tool()
async def goto(url: str) -> dict:
    """Navigate to URL."""          # ← 함수 docstring이 MCP 도구 설명이 됨
    page = await get_page()
    return await page.goto(url)    # ← Page 레이어에 위임

# FastMCP가 자동 생성하는 것들:
# - JSON Schema (함수 시그니처로부터)
# - 입력 유효성 검사 (Pydantic)
# - 오류 처리 표준화
# - stdio / SSE 전송 프로토콜
```

### 6.2 MCP 도구 → Page 메서드 매핑

```
MCP 도구 (mcp/server.py)          Page 메서드 (browser/page.py)
──────────────────────            ──────────────────────────────
goto(url)              ──────────► page.goto(url)
back()                 ──────────► page.back()
forward()              ──────────► page.forward()
reload()               ──────────► page.reload()
markdown()             ──────────► page.to_markdown()
links()                ──────────► page.links()
semantic_tree()        ──────────► page.semantic_tree()
interactive_elements() ──────────► page.interactive_elements()
structured_data()      ──────────► page.structured_data()
click(selector)        ──────────► page.click(selector)
fill(selector, value)  ──────────► page.fill(selector, value)
scroll()               ──────────► page.scroll()
wait_for_selector()    ──────────► page.wait_for_selector()
evaluate(expr)         ──────────► page.evaluate(expr)
screenshot()           ──────────► page.screenshot()    [Lightpanda 없음]
pdf()                  ──────────► page.pdf()           [Lightpanda 없음]
accessibility_tree()   ──────────► page.accessibility_tree()
```

### 6.3 MCP 서버 전송 모드

```python
# 모드 1: stdio (Claude Desktop, Cursor)
mcp.run()  # 기본값: stdio

# 모드 2: SSE (Server-Sent Events, 웹 클라이언트)
mcp.run(transport="sse", host="0.0.0.0", port=8080)

# 모드 3: 직접 임베딩 (다른 서버에 통합)
from fastmcp import FastMCP
mcp = create_server()
# FastAPI, Flask 등에 마운트 가능
```

---

## 7. DOM 추상화 레이어

### 7.1 Lightpanda DOM vs pybrowser DOM

```
Lightpanda DOM (커스텀 구현)      pybrowser DOM (Playwright 위임)
══════════════════════════        ══════════════════════════════════

Node.zig                          playwright.async_api.ElementHandle
  ├── nodeId: u32                   ├── (내부적으로 nodeId 관리)
  ├── tag: []const u8               ├── .evaluate() → tag
  ├── attrs: HashMap                └── .get_attribute()
  └── children: ArrayList

Registry.register(node) → u32    (Playwright 자동 관리)
Registry.getById(id) → *Node     page.query_selector(selector)
Registry.reset()                  page.reload() → 자동 초기화

SlabAllocator.reset() → O(1)     Python GC → 자동 해제
29 Lazy LookupTables              [불필요: Playwright 내장]
```

### 7.2 두 레벨의 DOM 접근

```python
# 레벨 1: Playwright ElementHandle (Full Mode)
# 실제 브라우저 DOM에 직접 접근
element = await page._pw.query_selector("button.submit")
text = await element.text_content()
await element.click()
box = await element.bounding_box()  # 좌표 정보 (렌더링 필요)

# 레벨 2: lxml DOM (Lite Mode)
# 정적 HTML에서 CSS 선택자 기반 접근
from lxml import html as lxml_html
tree = lxml_html.fromstring(html_string)
elements = tree.cssselect("button.submit")
text = elements[0].text_content()
# 클릭 불가 (정적 파서)

# 레벨 3: 시맨틱 추상화 (공통)
# AI가 소비하기 좋은 형태로 변환
semantic = await page.semantic_tree(max_depth=4)
# → {"tag": "div", "attrs": {"class": "content"}, "children": [...]}
```

### 7.3 CSS 선택자 처리

```
Lightpanda: dom.zig querySelectorAll → 커스텀 CSS 파서
pybrowser:
  Full Mode  → Playwright locators  (실제 브라우저 CSS 엔진)
  Lite Mode  → lxml cssselect       (cssselect 라이브러리)

지원 수준:
  Playwright: CSS4 완전 지원 + :visible, :has-text() 등 확장
  lxml:       CSS3 지원 (cssselect 라이브러리)
  Lightpanda: CSS3 지원 (커스텀 구현, 일부 미구현)
```

---

## 8. 네트워크 레이어 아키텍처

### 8.1 Full Mode — Playwright 네트워크

```
pybrowser Page.goto(url)
       │
       ▼
Playwright page.goto(url)
       │
       ▼
Playwright 내부 네트워크 스택
  ├── DNS 조회
  ├── TCP 연결
  ├── TLS 핸드셰이크
  ├── HTTP/2 또는 HTTP/1.1 요청
  └── 응답 수신 + 이벤트 발생
         │
         ├── "request" 이벤트 → MCP Network.requestWillBeSent
         ├── "response" 이벤트 → MCP Network.responseReceived
         └── "requestfinished" 이벤트 → MCP Network.loadingFinished
```

### 8.2 Lite Mode — httpx 네트워크

```
LiteBrowser.fetch(url)
       │
       ▼
httpx.AsyncClient.get(url)
       │
       ├── HTTP/2 지원 (h2 라이브러리)
       ├── 연결 풀링 (자동)
       ├── 자동 리다이렉트 (follow_redirects=True)
       └── 응답 수신
              │
              ▼
        LitePage(html=response.text)
              │
              ▼
        HTMLDocument (lxml 파싱)
```

### 8.3 네트워크 인터셉트 — Lightpanda Fetch 도메인 대응

```python
# Lightpanda: Fetch 도메인 intercept_state, InterceptState.pendingTransfers
# pybrowser: Playwright route() API

async def setup_interception(page: Page):
    """
    요청 인터셉트 설정.
    Lightpanda의 Fetch.enable + http_request_intercept 이벤트에 대응.
    """
    # 이미지 차단 (Lightpanda에 없는 기능)
    await page._pw.context.route(
        "**/*.{png,jpg,jpeg,gif,webp,svg}",
        lambda route: route.abort()
    )

    # API 응답 모킹
    await page._pw.context.route(
        "**/api/data",
        lambda route: route.fulfill(
            status=200,
            body='{"mocked": true}'
        )
    )

    # 요청 로깅 (Lightpanda의 http_request_start 이벤트)
    page._pw.on("request", lambda req: print(f"→ {req.url}"))
    page._pw.on("response", lambda res: print(f"← {res.status} {res.url}"))
```

---

## 9. 데이터 흐름 다이어그램

### 9.1 AI Agent 요청 처리 흐름

```
Claude/GPT (AI Agent)
        │  MCP 도구 호출: goto("https://example.com")
        ▼
FastMCP Server (mcp/server.py)
        │  await get_page().goto(url)
        ▼
Page (browser/page.py)
        │  await self._pw.goto(url, wait_until="domcontentloaded")
        ▼
Playwright-Python Client
        │  WebSocket JSON-RPC → Playwright Server (Node.js)
        ▼
Playwright Server
        │  CDP: Page.navigate
        ▼
Chromium
        │  DNS + TCP + TLS + HTTP/2
        ▼
웹 서버 (example.com)
        │  HTML + JS + CSS 응답
        ▼
Chromium (HTML 파싱 + JS 실행 + 렌더링)
        │  navigationComplete 이벤트
        ▼
Playwright Server → Playwright-Python → Page.goto() 완료
        │  {"url": "https://example.com", "status": 200}
        ▼
FastMCP → Claude/GPT에 결과 반환
```

### 9.2 semantic_tree 처리 흐름

```
Claude: "이 페이지의 시맨틱 트리를 보여줘"
        │  MCP 호출: semantic_tree(max_depth=4)
        ▼
mcp/server.py: semantic_tree()
        │  await page.semantic_tree(max_depth=4)
        ▼
browser/page.py: semantic_tree()
        │  await self._pw.evaluate(JS_TREE_BUILDER, {maxDepth: 4})
        ▼
Chromium: JavaScript 실행
        │  DOM 순회 → 불필요 노드 프루닝 → JSON 변환
        ▼
{
  "tag": "body",
  "children": [
    {"tag": "header", "attrs": {"class": "nav"}, "children": [...]},
    {"tag": "main", "children": [
      {"tag": "h1", "text": "Hello World"},
      {"tag": "p", "text": "This is a paragraph..."}
    ]}
  ]
}
        │
        ▼
Claude: 트리 분석 → 다음 액션 결정
```

### 9.3 Lite Mode 데이터 흐름

```
사용자: "뉴스 기사 내용 추출해줘"
        │
        ▼
LiteBrowser.fetch("https://news.example.com/article")
        │  httpx.AsyncClient.get(url)
        ▼
HTTP 응답 (HTML)
        │
        ▼
HTMLDocument.__init__(html, base_url)
        │  lxml.html.fromstring(html) → DOM 트리
        ▼
HTMLDocument.extract_text()
        │  trafilatura.extract(html) → 주요 본문
        ▼
"기사 본문 텍스트..."
        │
        ▼
사용자에게 반환 (Chromium 불필요!)
```

---

## 10. 확장성 설계

### 10.1 커스텀 MCP 도구 추가

```python
from pybrowser.mcp.server import create_server

mcp = create_server()

# 기존 25개 도구 위에 커스텀 도구 추가
@mcp.tool()
async def extract_prices(currency: str = "USD") -> list[dict]:
    """
    현재 페이지에서 가격 정보를 추출합니다.
    커스텀 비즈니스 로직 추가 예시.
    """
    page = await get_current_page()
    prices = await page.evaluate(f"""
        Array.from(document.querySelectorAll('[data-price]')).map(el => ({{
            name: el.dataset.name,
            price: parseFloat(el.dataset.price),
            currency: '{currency}'
        }}))
    """)
    return prices

mcp.run()
```

### 10.2 플러그인 아키텍처 (향후 계획)

```python
# Plugin 인터페이스 설계 (v0.2.0 예정)
from pybrowser.plugins import BrowserPlugin

class AdBlockPlugin(BrowserPlugin):
    """광고 차단 플러그인."""

    async def on_page_created(self, page: Page) -> None:
        await page._pw.context.route(
            "**/ads/**",
            lambda route: route.abort()
        )

    async def on_request(self, request) -> None:
        if "tracking" in request.url:
            await request.abort()


# 플러그인 등록
browser = Browser(plugins=[AdBlockPlugin()])
```

### 10.3 멀티 프로세스 스케일링

```python
# 고부하 환경: 멀티 프로세스로 GIL 우회
import multiprocessing
from pybrowser import Browser

async def worker(url_queue: multiprocessing.Queue, result_queue: multiprocessing.Queue):
    async with Browser() as browser:
        while True:
            url = url_queue.get()
            if url is None:
                break
            async with browser.page(url) as page:
                md = await page.to_markdown()
                result_queue.put({"url": url, "markdown": md})

# N개 프로세스 × M개 asyncio Task = N×M 병렬 처리
# GIL 영향 없이 CPU 코어 수만큼 확장 가능
```

---

## 11. Lightpanda vs pybrowser 아키텍처 비교 요약

| 항목 | Lightpanda | pybrowser |
|------|-----------|----------|
| 언어 | Zig 0.15.2 | Python 3.11+ |
| 브라우저 엔진 | 직접 구현 | Playwright 위임 |
| HTML 파서 | html5ever (Rust FFI) | lxml + html5lib |
| JS 엔진 | V8 (native) | V8 via Playwright |
| HTTP | libcurl (ZigToCurlAllocator) | httpx AsyncClient |
| 이벤트 루프 | posix.poll() 단일 스레드 | asyncio 코루틴 |
| 이벤트 시스템 | Notification.zig (14 이벤트) | asyncio Event / callback |
| CDP 서버 | Server.zig + 17개 도메인 | websockets + Playwright 위임 |
| MCP 서버 | tools.zig 11개 도구 | FastMCP 25+개 도구 |
| 메모리 관리 | Slab + ArenaPool (수동) | Python GC (자동) |
| 시작 시간 | <100ms (스냅샷 임베딩) | 1-3s (Chromium 시작, 풀링으로 완화) |
| 스크린샷 | ❌ 불가 | ✅ 기본 지원 |
| 멀티탭 | ❌ 1 컨텍스트 | ✅ N 컨텍스트 |
| 코드량 | ~50,000 LOC | ~2,000 LOC |
| 설치 | 바이너리 배포 | `pip install pybrowser` |
