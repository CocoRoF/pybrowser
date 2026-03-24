# pybrowser 컴포넌트별 구현 명세

> 문서 버전: 0.1.0
> 각 컴포넌트의 Python 클래스 설계, 인터페이스 명세, 의존 라이브러리, 구현 우선순위

---

## 컴포넌트 목록 및 우선순위

| 우선순위 | 컴포넌트 | 파일 | Lightpanda 대응 | 난이도 |
|---------|---------|------|----------------|-------|
| P0 (MVP 필수) | **Page** | `browser/page.py` | `Page.zig` (140KB) | ⭐⭐ |
| P0 (MVP 필수) | **Browser** | `browser/browser.py` | `App.zig` | ⭐⭐ |
| P0 (MVP 필수) | **HTMLDocument** | `parser/html.py` | `html5ever/` | ⭐ |
| P0 (MVP 필수) | **MCPServer** | `mcp/server.py` | `mcp/tools.zig` | ⭐⭐ |
| P1 (1주차) | **BrowserContext** | `browser/context.py` | `cdp/cdp.zig BrowserContext` | ⭐⭐ |
| P1 (1주차) | **LiteBrowser** | `browser/lite.py` | fetch mode | ⭐ |
| P1 (1주차) | **HTTPClient** | `network/client.py` | `network/Client.zig` | ⭐ |
| P2 (2주차) | **CDPServer** | `cdp/server.py` | `Server.zig` + `cdp/` | ⭐⭐⭐ |
| P2 (2주차) | **BrowserPool** | `browser/pool.py` | V8 Snapshot 시작 대체 | ⭐⭐⭐ |
| P3 (3주차) | **PageEventBus** | `browser/events.py` | `Notification.zig` | ⭐⭐ |

---

## 1. Browser (P0)

### 1.1 책임
- Playwright 브라우저 프로세스 생명주기 관리
- BrowserContext 생성 및 추적
- Lightpanda의 `App.zig` + `Session.zig` 역할

### 1.2 클래스 인터페이스

```python
# src/pybrowser/browser/browser.py

from __future__ import annotations
from contextlib import asynccontextmanager
from typing import AsyncIterator, Literal

BrowserType = Literal["chromium", "firefox", "webkit"]


class Browser:
    """
    헤드리스 브라우저 메인 클래스.

    Lightpanda: App.zig — 브라우저 프로세스 + Session 관리
    pybrowser:  Playwright AsyncBrowser 래퍼
    """

    # ── 생성자 ──────────────────────────────────────────────────────────
    def __init__(
        self,
        browser_type: BrowserType = "chromium",   # Lightpanda는 Chromium만
        headless: bool = True,
        slow_mo: float = 0,                        # 디버깅용 딜레이 (ms)
        args: list[str] | None = None,             # 브라우저 실행 인수
    ) -> None: ...

    # ── 컨텍스트 매니저 ─────────────────────────────────────────────────
    async def __aenter__(self) -> "Browser": ...
    async def __aexit__(self, *_) -> None: ...

    # ── 브라우저 제어 ────────────────────────────────────────────────────
    async def launch(self) -> None:
        """브라우저 프로세스 시작. __aenter__에서 자동 호출."""

    async def close(self) -> None:
        """모든 컨텍스트 종료 후 브라우저 프로세스 종료."""

    # ── 컨텍스트/페이지 생성 ─────────────────────────────────────────────
    async def new_context(
        self,
        viewport: dict | None = None,             # {"width": 1280, "height": 720}
        user_agent: str | None = None,
        extra_http_headers: dict[str, str] | None = None,
        ignore_https_errors: bool = False,
        locale: str | None = None,                # "ko-KR", "en-US"
        timezone_id: str | None = None,           # "Asia/Seoul"
        record_video_dir: str | None = None,      # 영상 녹화 (Lightpanda 없음)
    ) -> BrowserContext:
        """격리된 브라우저 컨텍스트 생성. Lightpanda는 1개만, pybrowser는 N개 가능."""

    async def new_page(
        self,
        url: str | None = None,
        wait_until: str = "domcontentloaded",
    ) -> Page:
        """편의 메서드: 컨텍스트 + 페이지를 한 번에 생성."""

    @asynccontextmanager
    async def page(self, url: str | None = None) -> AsyncIterator[Page]:
        """자동 정리 컨텍스트 매니저."""

    # ── 속성 ─────────────────────────────────────────────────────────────
    @property
    def version(self) -> str:
        """브라우저 버전 문자열. Lightpanda: Browser.getVersion CDP."""

    @property
    def contexts(self) -> list[BrowserContext]:
        """활성 컨텍스트 목록. Lightpanda는 단일 컨텍스트만."""
```

### 1.3 의존 라이브러리

| 라이브러리 | 역할 | 버전 |
|-----------|------|------|
| `playwright` | 브라우저 엔진 | `>=1.40.0` |

### 1.4 주요 구현 패턴

```python
# 패턴 1: 기본 사용
async with Browser() as b:
    page = await b.new_page("https://example.com")
    print(await page.to_markdown())

# 패턴 2: 멀티탭 (Lightpanda 불가, pybrowser 가능)
async with Browser() as b:
    ctx = await b.new_context()
    tab1 = await ctx.new_page()
    tab2 = await ctx.new_page()
    await asyncio.gather(
        tab1.goto("https://site-a.com"),
        tab2.goto("https://site-b.com"),
    )

# 패턴 3: 자동 정리
async with Browser() as b:
    async with b.page("https://example.com") as page:
        data = await page.semantic_tree()
    # page와 context가 자동으로 정리됨
```

---

## 2. BrowserContext (P1)

### 2.1 책임
- 격리된 세션 (쿠키, localStorage, 인증 상태)
- 네트워크 라우트 규칙 관리
- 소속 Page 목록 추적
- Lightpanda의 `cdp.zig BrowserContext` 역할

### 2.2 클래스 인터페이스

```python
# src/pybrowser/browser/context.py

class BrowserContext:
    """
    격리된 브라우저 세션.

    Lightpanda BrowserContext와의 주요 차이:
      - Lightpanda: CDP 연결당 1개 (하드 제한)
      - pybrowser: 무제한 생성 가능
      - Lightpanda: node_registry, intercept_state 직접 관리
      - pybrowser: Playwright가 내부적으로 처리
    """

    # ── ID 시스템 ────────────────────────────────────────────────────────
    # Lightpanda: BrowserContextIdGen → "BID1", "BID2"
    id: str              # "BID1", "BID2", ...

    # ── 페이지 관리 ──────────────────────────────────────────────────────
    async def new_page(self) -> Page:
        """새 탭 생성."""

    async def close(self) -> None:
        """컨텍스트와 모든 탭 종료."""

    @property
    def pages(self) -> list[Page]:
        """활성 탭 목록."""

    # ── 쿠키 관리 ────────────────────────────────────────────────────────
    # Lightpanda: Storage 도메인 (getCookies, setCookie)
    async def cookies(self, urls: list[str] | None = None) -> list[dict]: ...
    async def add_cookies(self, cookies: list[dict]) -> None: ...
    async def clear_cookies(self) -> None: ...

    # ── 네트워크 인터셉트 ─────────────────────────────────────────────────
    # Lightpanda: InterceptState, Fetch 도메인
    async def route(
        self,
        pattern: str,              # "**/*.png", "**/api/**"
        handler: callable,         # route → route.abort() | route.continue_()
    ) -> None: ...

    async def unroute(self, pattern: str) -> None: ...

    # ── 헤더/에이전트 설정 ───────────────────────────────────────────────
    # Lightpanda: Emulation 도메인 (setExtraHTTPHeaders, setUserAgentOverride)
    async def set_extra_http_headers(self, headers: dict[str, str]) -> None: ...

    # ── 스토리지 ─────────────────────────────────────────────────────────
    async def storage_state(self, path: str | None = None) -> dict:
        """쿠키 + localStorage 상태 저장/로드. Playwright 전용."""
```

### 2.3 상태 저장/복원 패턴

```python
# 로그인 상태 저장 후 재사용 (Lightpanda에 없는 기능)
async with Browser() as b:
    ctx = await b.new_context()
    page = await ctx.new_page()

    # 로그인
    await page.goto("https://app.example.com/login")
    await page.fill("#email", "user@example.com")
    await page.fill("#password", "secret")
    await page.click("button[type=submit]")

    # 상태 저장
    state = await ctx.storage_state(path="auth_state.json")

# 이후 세션에서 재사용
async with Browser() as b:
    ctx = await b.new_context()
    page = await ctx.new_page()
    await page.goto("https://app.example.com/dashboard")
    # 이미 로그인된 상태!
```

---

## 3. Page (P0)

### 3.1 책임
- 단일 탭의 모든 인터랙션을 통합하는 핵심 API
- Lightpanda MCP 11개 도구의 Python 네이티브 버전
- 추가 14개 기능 (스크린샷, PDF, 멀티모달 등)
- Lightpanda의 `Page.zig` (140KB)에 대응

### 3.2 완전한 메서드 인터페이스

```python
# src/pybrowser/browser/page.py

class Page:
    """
    브라우저 탭 추상화. pybrowser의 핵심 API.

    Lightpanda Page.zig(140KB) 대응:
      - navigate()       → goto()
      - SemanticTree     → semantic_tree()
      - markdown.zig     → to_markdown()
      - actions.zig      → click(), fill(), scroll()
      - V8 evaluate      → evaluate()
      추가 (Lightpanda 없음):
      - screenshot()
      - pdf()
      - accessibility_tree()
    """

    # ── 속성 ─────────────────────────────────────────────────────────────
    url: str                   # 현재 페이지 URL (property)
    context: BrowserContext    # 소속 컨텍스트

    # ═══════════════════════════════════════════════════════════════════
    # 그룹 1: 네비게이션 (Lightpanda Page.navigate 대응)
    # ═══════════════════════════════════════════════════════════════════

    async def goto(
        self,
        url: str,
        wait_until: str = "domcontentloaded",
        # "commit" | "domcontentloaded" | "load" | "networkidle"
        timeout: float = 30_000,       # ms
        referer: str | None = None,
    ) -> dict:
        """네비게이션. 반환: {"url", "status", "ok"}"""

    async def back(self) -> None: ...
    async def forward(self) -> None: ...
    async def reload(self, wait_until: str = "domcontentloaded") -> None: ...

    # ═══════════════════════════════════════════════════════════════════
    # 그룹 2: 콘텐츠 추출 (Lightpanda MCP tools 대응)
    # ═══════════════════════════════════════════════════════════════════

    async def to_markdown(
        self,
        selector: str = "body",
        strip_tags: list[str] | None = None,  # 기본: ["script", "style"]
    ) -> str:
        """HTML → Markdown. Lightpanda: markdown tool."""

    async def semantic_tree(
        self,
        max_depth: int = 5,
        selector: str = "body",
        include_text: bool = True,
        max_text_length: int = 200,
        skip_invisible: bool = True,
    ) -> dict:
        """AI 소비용 DOM 트리. Lightpanda: semantic_tree tool."""

    async def links(
        self,
        include_text: bool = True,
        absolute: bool = True,
        filter_pattern: str | None = None,  # URL 필터 정규식
    ) -> list[dict]:
        """링크 추출. Lightpanda: links tool. 반환: [{"href", "text", "title"}]"""

    async def interactive_elements(
        self,
        visible_only: bool = True,
    ) -> list[dict]:
        """인터랙티브 요소. Lightpanda: interactiveElements tool."""

    async def structured_data(self) -> dict:
        """JSON-LD, OpenGraph 추출. Lightpanda: structuredData tool."""

    async def text_content(self, selector: str = "body") -> str:
        """순수 텍스트 추출 (태그 제거)."""

    async def inner_html(self, selector: str) -> str: ...
    async def content(self) -> str:
        """전체 HTML 반환."""

    async def title(self) -> str: ...

    # ═══════════════════════════════════════════════════════════════════
    # 그룹 3: 액션 (Lightpanda actions.zig 대응)
    # ═══════════════════════════════════════════════════════════════════

    async def click(
        self,
        selector: str,
        button: str = "left",          # "left" | "middle" | "right"
        click_count: int = 1,          # 2 = 더블클릭
        timeout: float = 5_000,
        force: bool = False,           # 가시성 체크 건너뜀
        position: dict | None = None,  # {"x": 10, "y": 10} 오프셋
    ) -> None:
        """Lightpanda: click tool."""

    async def fill(
        self,
        selector: str,
        value: str,
        timeout: float = 5_000,
        force: bool = False,
    ) -> None:
        """Lightpanda: fill tool."""

    async def type_text(
        self,
        selector: str,
        text: str,
        delay: float = 50,  # 타이핑 딜레이 (ms) — 실제 사람처럼
    ) -> None:
        """글자 하나씩 입력 (이벤트 트리거). fill()과 다름."""

    async def select(
        self,
        selector: str,
        value: str | list[str],
    ) -> list[str]:
        """<select> 드롭다운 선택."""

    async def check(self, selector: str) -> None:
        """체크박스/라디오 체크."""

    async def uncheck(self, selector: str) -> None:
        """체크박스 해제."""

    async def hover(self, selector: str) -> None: ...

    async def scroll(
        self,
        selector: str | None = None,
        delta_x: int = 0,
        delta_y: int = 500,
    ) -> None:
        """Lightpanda: scroll tool."""

    async def drag_drop(
        self,
        source: str,
        target: str,
    ) -> None:
        """드래그 앤 드롭. Lightpanda 없음."""

    async def upload_file(
        self,
        selector: str,
        files: str | list[str],
    ) -> None:
        """파일 업로드. Lightpanda 없음."""

    async def press_key(self, key: str) -> None:
        """'Enter', 'Tab', 'Escape', 'Control+a' 등."""

    # ═══════════════════════════════════════════════════════════════════
    # 그룹 4: 대기 (Lightpanda waitForSelector tool 대응)
    # ═══════════════════════════════════════════════════════════════════

    async def wait_for_selector(
        self,
        selector: str,
        state: str = "visible",  # "visible" | "hidden" | "attached" | "detached"
        timeout: float = 30_000,
    ) -> None:
        """Lightpanda: waitForSelector tool."""

    async def wait_for_load_state(
        self,
        state: str = "networkidle",
        timeout: float = 30_000,
    ) -> None: ...

    async def wait_for_url(
        self,
        url: str,              # glob 패턴 또는 정규식 가능
        wait_until: str = "load",
        timeout: float = 30_000,
    ) -> None: ...

    async def wait_for_function(
        self,
        expression: str,       # JS 조건식
        timeout: float = 30_000,
    ) -> None: ...

    # ═══════════════════════════════════════════════════════════════════
    # 그룹 5: JavaScript 실행 (Lightpanda evaluate tool, Runtime.evaluate 대응)
    # ═══════════════════════════════════════════════════════════════════

    async def evaluate(
        self,
        expression: str,
        arg: object = None,
    ) -> object:
        """JS 실행 후 결과 반환. Lightpanda: evaluate tool."""

    async def evaluate_handle(
        self,
        expression: str,
        arg: object = None,
    ) -> object:
        """JS 실행 후 JSHandle 반환 (복잡한 객체용)."""

    async def add_script_tag(
        self,
        url: str | None = None,
        content: str | None = None,
    ) -> None:
        """<script> 태그 동적 추가. Lightpanda 없음."""

    async def expose_function(
        self,
        name: str,
        callback: callable,
    ) -> None:
        """Python 함수를 JS에서 호출 가능하게. Lightpanda 없음."""

    # ═══════════════════════════════════════════════════════════════════
    # 그룹 6: 스크린샷 & PDF (Lightpanda 없음 — 주요 차별화 기능)
    # ═══════════════════════════════════════════════════════════════════

    async def screenshot(
        self,
        selector: str | None = None,
        full_page: bool = False,
        path: str | None = None,
        type: str = "png",              # "png" | "jpeg"
        quality: int | None = None,     # jpeg only, 0-100
        clip: dict | None = None,       # {"x", "y", "width", "height"}
        animations: str = "disabled",   # CSS 애니메이션 처리
    ) -> bytes:
        """스크린샷 PNG/JPEG 바이트. Lightpanda 없음."""

    async def pdf(
        self,
        path: str | None = None,
        format: str = "A4",
        print_background: bool = True,
        margin: dict | None = None,     # {"top", "bottom", "left", "right"}
        scale: float = 1.0,
    ) -> bytes:
        """PDF 바이트. Lightpanda 없음. Chromium만 지원."""

    # ═══════════════════════════════════════════════════════════════════
    # 그룹 7: 접근성 (Lightpanda Accessibility.getFullAXTree 대응)
    # ═══════════════════════════════════════════════════════════════════

    async def accessibility_tree(
        self,
        root_selector: str | None = None,
        interesting_only: bool = True,
    ) -> dict:
        """ARIA 접근성 트리. Lightpanda: Accessibility 도메인."""

    # ═══════════════════════════════════════════════════════════════════
    # 그룹 8: 네트워크 모니터링
    # ═══════════════════════════════════════════════════════════════════

    async def on_request(self, handler: callable) -> None:
        """요청 이벤트 구독. Lightpanda: http_request_start 이벤트."""

    async def on_response(self, handler: callable) -> None:
        """응답 이벤트 구독. Lightpanda: http_response_header_done 이벤트."""

    async def get_console_logs(self) -> list[dict]:
        """콘솔 로그 수집. Lightpanda 없음."""
```

### 3.3 구현 우선순위

```
Phase 1 (MVP — 즉시 구현):
  goto, back, forward, reload
  to_markdown, links, semantic_tree, interactive_elements
  click, fill, scroll, wait_for_selector
  evaluate, title, content, url

Phase 2 (1주차):
  structured_data, text_content
  type_text, select, check, hover
  wait_for_load_state, wait_for_url, wait_for_function
  screenshot, accessibility_tree

Phase 3 (2주차):
  pdf, drag_drop, upload_file, expose_function
  add_script_tag, on_request, on_response, get_console_logs
```

---

## 4. HTMLDocument (P0)

### 4.1 책임
- 정적 HTML 파싱 및 DOM 탐색 (Lite Mode 전용)
- Lightpanda의 `html5ever/` (Rust FFI 레이어) 역할
- 콘텐츠 추출: Markdown, 텍스트, 링크, 구조화 데이터

### 4.2 클래스 인터페이스

```python
# src/pybrowser/parser/html.py

class HTMLDocument:
    """
    정적 HTML 파서 및 콘텐츠 추출기.

    Lightpanda html5ever 대응:
      html5ever (Rust) → lxml (C/libxml2) + html5lib (fallback)

    파싱 전략:
      1. lxml.html.fromstring() — 빠름, 현실 HTML에 관대
      2. html5lib 빌드 — 느림, HTML5 spec 100% 준수
    """

    # ── 생성자 ──────────────────────────────────────────────────────────
    def __init__(
        self,
        html: str,
        base_url: str = "",
        parser: str = "auto",   # "auto" | "lxml" | "html5lib"
    ) -> None: ...

    # ── 파싱 ─────────────────────────────────────────────────────────────
    @classmethod
    def from_url(cls, url: str, html: str) -> "HTMLDocument":
        """URL과 함께 파싱 (상대 링크 절대화에 사용)."""

    @classmethod
    def from_bytes(cls, content: bytes, encoding: str = "utf-8") -> "HTMLDocument":
        """바이트 → 자동 인코딩 감지."""

    # ── 콘텐츠 추출 ──────────────────────────────────────────────────────
    def to_markdown(
        self,
        heading_style: str = "ATX",       # "ATX" (#) | "UNDERLINED" (===)
        strip_tags: list[str] | None = None,
    ) -> str:
        """HTML → Markdown. markdownify 사용."""

    def extract_text(
        self,
        main_content_only: bool = True,  # True면 trafilatura로 본문만
    ) -> str:
        """텍스트 추출."""

    def extract_links(
        self,
        absolute: bool = True,
        include_text: bool = True,
        filter_fn: callable | None = None,
    ) -> list[dict]:
        """링크 추출. [{"href", "text", "title"}]"""

    def structured_data(self) -> dict:
        """JSON-LD, OpenGraph, microdata. extruct 사용."""

    def semantic_tree(
        self,
        max_depth: int = 5,
        skip_tags: set[str] | None = None,
    ) -> dict:
        """AI용 프루닝된 DOM 트리."""

    # ── DOM 탐색 ─────────────────────────────────────────────────────────
    def query_selector(self, css: str) -> list:
        """CSS 선택자로 lxml 요소 목록 반환."""

    def query_selector_one(self, css: str) -> object | None:
        """첫 번째 매칭 요소 반환."""

    def get_attribute(self, css: str, attr: str) -> str | None:
        """첫 번째 매칭 요소의 속성값 반환."""

    def xpath(self, expression: str) -> list:
        """XPath 쿼리. lxml 직접 접근."""

    # ── 메타데이터 ───────────────────────────────────────────────────────
    @property
    def title(self) -> str | None: ...

    @property
    def meta_description(self) -> str | None: ...

    @property
    def canonical_url(self) -> str | None: ...

    @property
    def lang(self) -> str | None: ...
```

### 4.3 의존 라이브러리

| 라이브러리 | 역할 | 필수/선택 |
|-----------|------|---------|
| `lxml` | 고속 파싱, DOM, CSS 선택자 | 필수 |
| `cssselect` | lxml CSS 선택자 지원 | 필수 |
| `html5lib` | HTML5 spec 파싱 (fallback) | 권장 |
| `markdownify` | HTML → Markdown | 필수 |
| `trafilatura` | 본문 추출 | 권장 |
| `extruct` | 구조화 데이터 추출 | 권장 |

### 4.4 파싱 성능 비교

```python
# 벤치마크 결과 (Wikipedia 메인 페이지, ~200KB HTML)
# lxml:     ~5ms  — 프로덕션 권장
# html5lib: ~80ms — 정확도 우선시할 때
# html.parser: ~40ms — 표준 라이브러리 (cssselect 없음)
```

---

## 5. LiteBrowser (P1)

### 5.1 책임
- JS 없는 경량 브라우저 (Chromium 불필요)
- httpx로 HTTP 요청, HTMLDocument로 파싱
- Lightpanda의 `fetch` 실행 모드에 가장 근접

### 5.2 클래스 인터페이스

```python
# src/pybrowser/browser/lite.py

class LitePage:
    """LiteBrowser.fetch() 결과. 정적 HTML만 지원."""

    url: str
    status: int
    html: str
    headers: dict[str, str]

    # HTMLDocument 메서드 위임
    def to_markdown(self) -> str: ...
    def extract_text(self) -> str: ...
    def extract_links(self, absolute: bool = True) -> list[dict]: ...
    def structured_data(self) -> dict: ...
    def semantic_tree(self, max_depth: int = 5) -> dict: ...
    def query_selector(self, css: str) -> list: ...


class LiteBrowser:
    """
    경량 HTTP 브라우저. Chromium 불필요.

    Lightpanda fetch 모드 대응:
      - Lightpanda: curl_multi + html5ever + DOM (Zig)
      - pybrowser:  httpx + lxml/html5lib + HTMLDocument (Python)

    메모리: ~30-50MB (Lightpanda ~24MB, Playwright ~200MB)
    속도:   ~1-3s/page (Lightpanda ~2.3s, Playwright ~5-10s)
    """

    def __init__(
        self,
        timeout: float = 30.0,
        headers: dict[str, str] | None = None,
        follow_redirects: bool = True,
        max_redirects: int = 10,
        proxy: str | None = None,
        verify_ssl: bool = True,
        respect_robots_txt: bool = False,  # Lightpanda에도 있음
    ) -> None: ...

    async def __aenter__(self) -> "LiteBrowser": ...
    async def __aexit__(self, *_) -> None: ...

    async def fetch(self, url: str) -> LitePage:
        """단일 URL 가져오기."""

    async def fetch_many(
        self,
        urls: list[str],
        max_concurrent: int = 10,
    ) -> list[LitePage | Exception]:
        """여러 URL 병렬 가져오기."""

    async def fetch_with_stream(
        self,
        url: str,
    ) -> tuple[dict, AsyncIterator[bytes]]:
        """스트리밍 응답. Lightpanda의 스트리밍 파서와 대응."""
```

---

## 6. HTTPClient (P1)

### 6.1 책임
- 비동기 HTTP/1.1 + HTTP/2 클라이언트
- 연결 풀링, 타임아웃, 리다이렉트 처리
- Lightpanda의 `network/Client.zig` (libcurl 래퍼) 역할

### 6.2 클래스 인터페이스

```python
# src/pybrowser/network/client.py

class HTTPClient:
    """
    비동기 HTTP 클라이언트.

    Lightpanda network/Client.zig 대응:
      - libcurl (ZigToCurlAllocator) → httpx.AsyncClient
      - curl_multi 비동기 → asyncio 이벤트 루프
      - poll() 기반 → httpx 내부 asyncio transport
    """

    def __init__(
        self,
        timeout: float = 30.0,
        max_connections: int = 100,
        max_keepalive_connections: int = 20,
        headers: dict[str, str] | None = None,
        proxy: str | None = None,
        verify_ssl: bool = True,
        http2: bool = True,
    ) -> None: ...

    async def get(
        self,
        url: str,
        params: dict | None = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response: ...

    async def post(
        self,
        url: str,
        data: dict | None = None,
        json: dict | None = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response: ...

    async def stream_get(
        self,
        url: str,
        chunk_size: int = 8192,
    ) -> AsyncIterator[bytes]:
        """스트리밍 응답. Lightpanda html5ever 스트리밍과 대응."""

    async def fetch_many(
        self,
        urls: list[str],
        max_concurrent: int = 10,
    ) -> list[httpx.Response | Exception]:
        """병렬 요청. Lightpanda curl_multi와 대응."""
```

---

## 7. MCPServer (P0)

### 7.1 책임
- FastMCP 기반 MCP 서버 (Claude Desktop / Cursor 등과 연동)
- 25+개 도구를 Page 메서드에 위임
- Lightpanda의 `mcp/tools.zig` (34KB) Python 버전

### 7.2 서버 팩토리 인터페이스

```python
# src/pybrowser/mcp/server.py

def create_server(
    name: str = "pybrowser",
    browser_type: str = "chromium",
    headless: bool = True,
    pool_size: int = 1,         # 브라우저 풀 크기 (0 = 풀링 없음)
    lite_mode: bool = False,    # True면 LiteBrowser 사용 (JS 없음)
) -> FastMCP:
    """
    MCP 서버 인스턴스 생성.

    반환된 FastMCP는 mcp.run()으로 실행:
      - 기본: stdio (Claude Desktop)
      - SSE: mcp.run(transport="sse")
    """
```

### 7.3 도구 목록 전체 명세

```python
# 도구 선언 패턴 — 각 도구는 Page 메서드에 1:1 위임

# ── 네비게이션 ──────────────────────────────────────────────────────
@mcp.tool()
async def goto(
    url: str,
    wait_until: str = "domcontentloaded",  # commit|domcontentloaded|load|networkidle
    timeout: float = 30000,
) -> dict: ...
# 반환: {"url": str, "status": int, "ok": bool}

@mcp.tool()
async def back() -> dict: ...
# 반환: {"url": str}

@mcp.tool()
async def forward() -> dict: ...

@mcp.tool()
async def reload(wait_until: str = "domcontentloaded") -> dict: ...

# ── 콘텐츠 ─────────────────────────────────────────────────────────
@mcp.tool()
async def markdown(selector: str = "body") -> str: ...
# Lightpanda: markdown tool

@mcp.tool()
async def links(include_text: bool = True) -> list[dict]: ...
# Lightpanda: links tool

@mcp.tool()
async def semantic_tree(
    max_depth: int = 5,
    selector: str = "body",
) -> dict: ...
# Lightpanda: semantic_tree tool

@mcp.tool()
async def interactive_elements(visible_only: bool = True) -> list[dict]: ...
# Lightpanda: interactiveElements tool

@mcp.tool()
async def structured_data() -> dict: ...
# Lightpanda: structuredData tool

@mcp.tool()
async def get_page_info() -> dict: ...
# 반환: {"url": str, "title": str}

# ── 액션 ────────────────────────────────────────────────────────────
@mcp.tool()
async def click(selector: str, timeout: float = 5000) -> dict: ...
# Lightpanda: click tool

@mcp.tool()
async def fill(selector: str, value: str, timeout: float = 5000) -> dict: ...
# Lightpanda: fill tool

@mcp.tool()
async def select_option(selector: str, value: str) -> dict: ...

@mcp.tool()
async def scroll(
    selector: str | None = None,
    delta_x: int = 0,
    delta_y: int = 500,
) -> dict: ...
# Lightpanda: scroll tool

@mcp.tool()
async def hover(selector: str) -> dict: ...

@mcp.tool()
async def press_key(key: str) -> dict: ...
# 예: "Enter", "Tab", "Control+a"

@mcp.tool()
async def drag_drop(source: str, target: str) -> dict: ...
# Lightpanda 없음

@mcp.tool()
async def upload_file(selector: str, file_path: str) -> dict: ...
# Lightpanda 없음

# ── 대기 ────────────────────────────────────────────────────────────
@mcp.tool()
async def wait_for_selector(
    selector: str,
    state: str = "visible",
    timeout: float = 30000,
) -> dict: ...
# Lightpanda: waitForSelector tool

@mcp.tool()
async def wait_for_load(state: str = "networkidle") -> dict: ...

# ── JavaScript ───────────────────────────────────────────────────────
@mcp.tool()
async def evaluate(expression: str) -> object: ...
# Lightpanda: evaluate tool

# ── 스크린샷 & PDF (Lightpanda 없음) ─────────────────────────────────
@mcp.tool()
async def screenshot(
    selector: str | None = None,
    full_page: bool = False,
    encoding: str = "base64",
) -> str: ...
# 반환: base64 인코딩된 PNG

@mcp.tool()
async def pdf(
    format: str = "A4",
    print_background: bool = True,
) -> str: ...
# 반환: base64 인코딩된 PDF

# ── 접근성 ──────────────────────────────────────────────────────────
@mcp.tool()
async def accessibility_tree() -> dict: ...
# Lightpanda: Accessibility.getFullAXTree

# ── 쿠키/세션 (Lightpanda 없음) ──────────────────────────────────────
@mcp.tool()
async def get_cookies() -> list[dict]: ...

@mcp.tool()
async def set_cookie(
    name: str,
    value: str,
    domain: str | None = None,
    path: str = "/",
) -> dict: ...

@mcp.tool()
async def clear_cookies() -> dict: ...
```

### 7.4 의존 라이브러리

| 라이브러리 | 역할 | 버전 |
|-----------|------|------|
| `fastmcp` | MCP 서버 프레임워크 | `>=2.0.0` |
| `pybrowser.browser` | Page 메서드 위임 | 내부 |

---

## 8. CDPServer (P2)

### 8.1 책임
- WebSocket JSON-RPC 2.0 서버 (Puppeteer/chromedp 연결 지원)
- CDP 메시지 → Playwright 명령 변환
- Lightpanda의 `Server.zig` + `cdp/cdp.zig` 역할

### 8.2 클래스 인터페이스

```python
# src/pybrowser/cdp/server.py

class CDPServer:
    """
    CDP WebSocket 서버.

    Lightpanda Server.zig 대응:
      Thread-per-connection (Zig) → asyncio Task per connection (Python)

    Lightpanda cdp.zig 대응:
      CDPT 구조체 + BrowserContext → CDPSession 클래스

    지원 CDP 도메인:
      Page, Runtime, DOM, Network, Target, Browser (기본)
      나머지는 Playwright CDP 세션으로 위임
    """

    def __init__(self, browser: Browser) -> None: ...

    async def start(
        self,
        host: str = "localhost",
        port: int = 9222,
    ) -> None:
        """CDP 서버 시작. Lightpanda: serve 모드."""

    async def stop(self) -> None: ...

    # ── 내부 구조 ─────────────────────────────────────────────────────
    # Lightpanda: EventListeners(14개) → asyncio 이벤트
    # Lightpanda: STARTUP 세션 시뮬레이션
    # Lightpanda: O(1) 비트캐스트 라우팅 → dict 기반 라우팅
```

### 8.3 /json/version 엔드포인트

```python
# Lightpanda: handleJSONEndpoint() in Server.zig
# chromedp가 WebSocket URL을 얻기 위해 먼저 HTTP GET으로 이 엔드포인트 조회

async def handle_json_version(host: str, port: int) -> dict:
    return {
        "webSocketDebuggerUrl": f"ws://{host}:{port}/",
        "Browser": "pybrowser/0.1.0",
        "Protocol-Version": "1.3",
        "User-Agent": "pybrowser/0.1.0",
        "V8-Version": "via Playwright",
        "WebKit-Version": "N/A",
    }
```

### 8.4 메시지 디스패치 구조

```python
class CDPDispatcher:
    """
    CDP 메시지 라우터.

    Lightpanda: dispatchCommand() — 비트캐스트 O(1) 라우팅
    pybrowser:  dict 기반 라우팅 (성능 충분)
    """

    # 도메인 → 핸들러 매핑
    _handlers: dict[str, callable] = {
        "Page":    PageHandler,
        "Runtime": RuntimeHandler,
        "DOM":     DOMHandler,
        "Network": NetworkHandler,
        "Target":  TargetHandler,
        "Browser": BrowserHandler,
        # 미구현 도메인은 Playwright CDP 세션으로 통과
    }

    async def dispatch(
        self,
        message: dict,
        session: "CDPSession",
    ) -> dict:
        """메시지 파싱 → 핸들러 라우팅 → 응답 생성."""

        # Lightpanda의 STARTUP 세션 처리
        if message.get("sessionId") == "STARTUP":
            return {"id": message["id"], "result": {}}

        domain, action = message["method"].split(".", 1)
        handler_cls = self._handlers.get(domain)

        if handler_cls is None:
            # 미구현 도메인 → 빈 성공 반환 (Lightpanda 패턴)
            return {"id": message["id"], "result": {}}

        return await handler_cls(session).handle(action, message.get("params", {}))
```

---

## 9. BrowserPool (P2)

### 9.1 책임
- Chromium 시작 비용 분산 (Lightpanda의 V8 스냅샷 시작 대안)
- MCP 서버 고부하 환경에서 응답 지연 최소화

### 9.2 클래스 인터페이스

```python
# src/pybrowser/browser/pool.py

class BrowserPool:
    """
    브라우저 페이지 풀.

    목적:
      Lightpanda: V8 스냅샷 임베딩 → <100ms 시작
      pybrowser:  Chromium 시작 1-3초 → 풀링으로 ~200ms로 단축

    사용:
      서버 시작 시 N개 페이지를 미리 생성 (warm_up).
      요청 시 풀에서 빌려 쓰고 반납.
    """

    def __init__(
        self,
        browser: Browser,
        min_size: int = 2,      # 항상 유지할 최소 페이지 수
        max_size: int = 10,     # 최대 페이지 수
        recycle_after: int = 50,  # N회 사용 후 페이지 재생성 (메모리 누수 방지)
    ) -> None: ...

    async def warm_up(self) -> None:
        """서버 시작 시 min_size개 페이지 미리 생성."""

    @asynccontextmanager
    async def acquire(self) -> AsyncIterator[Page]:
        """페이지 빌리기 (자동 반납)."""

    async def close(self) -> None:
        """풀의 모든 페이지 닫기."""

    @property
    def stats(self) -> dict:
        """풀 상태: {"available", "in_use", "total"}"""

# 사용 예시:
async with Browser() as browser:
    pool = BrowserPool(browser, min_size=3, max_size=10)
    await pool.warm_up()

    async with pool.acquire() as page:
        await page.goto("https://example.com")
        result = await page.semantic_tree()
    # page는 자동으로 풀에 반납됨
```

---

## 10. PageEventBus (P3)

### 10.1 책임
- 브라우저 내부 이벤트 → Python 콜백 브리지
- Lightpanda의 `Notification.zig` 역할
- 연결당 독립 인스턴스 (이벤트 누출 방지)

### 10.2 클래스 인터페이스

```python
# src/pybrowser/browser/events.py

from enum import Enum

class PageEvent(Enum):
    """
    Lightpanda의 EventListeners 14개 이벤트 대응.

    Lightpanda:                    pybrowser:
    page_navigate             →   PAGE_NAVIGATE
    page_navigated            →   PAGE_NAVIGATED
    page_network_idle         →   PAGE_NETWORK_IDLE
    http_request_start        →   HTTP_REQUEST_START
    http_request_done         →   HTTP_REQUEST_DONE
    http_response_header_done →   HTTP_RESPONSE_RECEIVED
    http_request_intercept    →   HTTP_REQUEST_INTERCEPT
    """
    PAGE_NAVIGATE = "page_navigate"
    PAGE_NAVIGATED = "page_navigated"
    PAGE_NETWORK_IDLE = "page_network_idle"
    HTTP_REQUEST_START = "http_request_start"
    HTTP_REQUEST_DONE = "http_request_done"
    HTTP_RESPONSE_RECEIVED = "http_response_received"
    HTTP_REQUEST_INTERCEPT = "http_request_intercept"
    CONSOLE = "console"           # Python 추가
    DIALOG = "dialog"             # Python 추가


class PageEventBus:
    """
    페이지 이벤트 옵저버.

    Lightpanda Notification.zig 대응:
      DoublyLinkedList 기반 → Python list 기반
      컴파일타임 타입 안전 → 런타임 타입 검사
      연결당 독립 인스턴스 → 같은 패턴 유지

    사용:
      bus = PageEventBus(page)
      bus.on(PageEvent.HTTP_REQUEST_START, lambda req: log(req.url))
      bus.on(PageEvent.PAGE_NAVIGATED, on_nav)
    """

    def __init__(self, page: Page) -> None: ...

    def on(
        self,
        event: PageEvent,
        callback: callable,
    ) -> "PageEventBus":
        """이벤트 구독. 체이닝 가능."""

    def off(self, event: PageEvent, callback: callable) -> None:
        """이벤트 구독 해제."""

    async def emit(self, event: PageEvent, data: object = None) -> None:
        """이벤트 발생. 모든 구독자 콜백 호출."""

    async def once(self, event: PageEvent) -> object:
        """이벤트가 한 번 발생할 때까지 대기."""
```

---

## 11. 컴포넌트 인터랙션 다이어그램

### 11.1 MCP 도구 호출 흐름

```
Claude (AI)
    │ MCP 도구 호출: screenshot(selector=".hero")
    ▼
MCPServer.screenshot()           (mcp/server.py)
    │ await get_page()
    ▼
BrowserPool.acquire()            (browser/pool.py)  [P2 이후]
    │ → Page 인스턴스 반환
    ▼
Page.screenshot(selector)        (browser/page.py)
    │ await self._pw.locator(selector).screenshot()
    ▼
Playwright → Chromium → PNG bytes
    │ bytes 반환
    ▼
MCPServer: base64 인코딩 후 Claude에 반환
    │ "data:image/png;base64,..."
    ▼
Claude: 이미지 시각적 분석 (멀티모달)
```

### 11.2 Lite 모드 흐름

```
LiteBrowser.fetch("https://news.example.com")
    │ HTTPClient.get(url)
    ▼
httpx.AsyncClient → HTTP 응답 (HTML)
    │ response.text
    ▼
LitePage.__post_init__()
    │ HTMLDocument(html, base_url=url)
    ▼
HTMLDocument._parse(html)
    │ lxml.html.fromstring(html)  [빠름]
    │ or html5lib.parse(html)     [spec 준수, fallback]
    ▼
lxml DOM 트리 (in-memory)
    │
    ├── .to_markdown()      → markdownify(html)
    ├── .extract_text()     → trafilatura.extract(html)
    ├── .extract_links()    → cssselect("a[href]")
    └── .structured_data()  → extruct.extract(html)
```

---

## 12. 구현 체크리스트

### Phase 0 — MVP (지금 바로 실행 가능)
- [x] `browser/browser.py` — Browser 클래스 기본 구조
- [x] `browser/page.py` — Page 25개 메서드
- [x] `browser/context.py` — BrowserContext
- [x] `browser/lite.py` — LiteBrowser
- [x] `parser/html.py` — HTMLDocument
- [x] `mcp/server.py` — MCPServer (FastMCP 25+개 도구)
- [x] `network/client.py` — HTTPClient

### Phase 1 — 안정화
- [ ] `browser/pool.py` — BrowserPool (성능 최적화)
- [ ] `browser/events.py` — PageEventBus
- [ ] `cdp/server.py` — CDPServer 기본 (Puppeteer 연결)
- [ ] 에러 처리 통일 (커스텀 예외 클래스)
- [ ] 타입 힌트 완성 (`py.typed` 마커)

### Phase 2 — 프로덕션
- [ ] CDPServer 17개 도메인 완성
- [ ] BrowserPool 자동 재생성 (recycle_after)
- [ ] Prometheus 메트릭 노출
- [ ] Docker 이미지 (`pybrowser serve`)
- [ ] 전체 테스트 커버리지 ≥80%
