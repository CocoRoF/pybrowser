# 05. 개발 로드맵 및 MVP 계획

## 목차

1. [비전 및 목표](#1-비전-및-목표)
2. [개발 원칙](#2-개발-원칙)
3. [마일스톤 개요](#3-마일스톤-개요)
4. [Phase 0: 기반 (Week 1-2)](#4-phase-0-기반-week-1-2)
5. [Phase 1: MVP (Week 3-5)](#5-phase-1-mvp-week-3-5)
6. [Phase 2: 기능 완성 (Week 6-8)](#6-phase-2-기능-완성-week-6-8)
7. [Phase 3: 성능 및 안정화 (Week 9-12)](#7-phase-3-성능-및-안정화-week-9-12)
8. [Phase 4: 고급 기능 (Week 13-16)](#8-phase-4-고급-기능-week-13-16)
9. [릴리스 계획](#9-릴리스-계획)
10. [리스크 관리](#10-리스크-관리)
11. [성공 지표 (KPI)](#11-성공-지표-kpi)

---

## 1. 비전 및 목표

### 1.1 프로젝트 비전

> **"AI 에이전트를 위한 가장 강력하고 사용하기 쉬운 Python 브라우저 자동화 라이브러리"**

pybrowser는 Lightpanda의 설계 철학(AI 에이전트 최적화, MCP 네이티브 지원)을 계승하면서, Python 생태계의 강점(빠른 개발, 풍부한 라이브러리, 커뮤니티)을 활용한다.

### 1.2 핵심 목표

| 목표 | 지표 | 달성 시점 |
|------|-----|---------|
| Lightpanda 11개 도구 완전 구현 | 11/11 도구 통과 | Phase 1 |
| pybrowser 전용 도구 추가 | 25+개 도구 | Phase 2 |
| 성능: Full Mode 응답 < 3s | p95 latency | Phase 3 |
| 성능: Lite Mode 응답 < 500ms | p95 latency | Phase 1 |
| 문서 커버리지 100% | API 문서 | Phase 2 |
| 테스트 커버리지 > 80% | pytest-cov | Phase 3 |
| PyPI 공개 배포 | pip install pybrowser | Phase 2 |

---

## 2. 개발 원칙

### 2.1 Iterate Fast, Validate Early

1. 각 Phase는 독립적으로 동작하는 결과물을 생산한다
2. Phase 1 완료 시 Claude Desktop에서 실제 사용 가능
3. 사용자 피드백을 다음 Phase에 즉시 반영

### 2.2 Lightpanda Parity First

Lightpanda가 지원하는 11개 도구가 완전히 동작하기 전까지 새 기능을 추가하지 않는다.

### 2.3 Test-Driven Documentation

모든 도구는 다음 세 가지를 동시에 작성한다:
- 구현 코드
- 단위 테스트
- 사용 예시 (docstring)

---

## 3. 마일스톤 개요

```
Week  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16
      │  │  │  │  │  │  │  │  │  │  │  │  │  │  │  │
P0   [====]
P1         [=======]
P2                  [=======]
P3                           [=========]
P4                                        [=========]
      │  │  │  │  │  │  │  │  │  │  │  │  │  │  │  │
     Foundation  MVP  Feature  Stable   Advanced
```

| Phase | 기간 | 핵심 결과물 |
|-------|------|-----------|
| Phase 0: 기반 | Week 1-2 | 프로젝트 구조, CI, 핵심 추상화 |
| Phase 1: MVP | Week 3-5 | Lightpanda 11 도구 + MCP 서버 |
| Phase 2: 기능 완성 | Week 6-8 | 25+ 도구, Lite Mode, PyPI |
| Phase 3: 안정화 | Week 9-12 | 성능 최적화, 80%+ 테스트 커버리지 |
| Phase 4: 고급 기능 | Week 13-16 | BrowserPool, CDP 서버, 멀티탭 |

---

## 4. Phase 0: 기반 (Week 1-2)

### 목표
- 프로젝트 골격 완성
- CI/CD 파이프라인 구축
- 핵심 추상화 레이어 정의

### Week 1 태스크

#### Day 1-2: 프로젝트 초기화
```bash
# 프로젝트 구조 생성
pybrowser/
├── src/pybrowser/
│   ├── __init__.py          # 공개 API
│   ├── browser/
│   │   ├── __init__.py
│   │   ├── manager.py       # BrowserManager
│   │   └── page.py          # Page (Playwright wrapper)
│   ├── lite/
│   │   ├── __init__.py
│   │   └── browser.py       # LiteBrowser (httpx + lxml)
│   ├── mcp/
│   │   ├── __init__.py
│   │   ├── server.py        # FastMCP 서버
│   │   └── errors.py        # 에러 계층
│   ├── parser/
│   │   ├── __init__.py
│   │   └── html.py          # HTMLDocument
│   └── cli.py               # CLI 진입점
├── tests/
├── docs/
├── examples/
├── pyproject.toml
└── README.md
```

#### Day 3-4: 의존성 및 CI
```yaml
# .github/workflows/ci.yml
name: CI
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: {python-version: "3.11"}
      - run: pip install -e ".[dev]"
      - run: playwright install chromium
      - run: pytest tests/unit/ -v
      - run: pytest tests/integration/ -v --tb=short
        continue-on-error: true
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: pip install ruff mypy
      - run: ruff check src/
      - run: mypy src/ --ignore-missing-imports
```

#### Day 5: 핵심 추상화 정의

```python
# src/pybrowser/__init__.py — 공개 API 확정

from pybrowser.browser.manager import BrowserManager
from pybrowser.lite.browser import LiteBrowser

# 최상위 편의 함수
async def open(url: str, **kwargs) -> "Page":
    """단일 페이지를 열고 반환."""
    ...

__all__ = ["BrowserManager", "LiteBrowser", "open"]
__version__ = "0.1.0"
```

### Week 2 태스크

#### Day 6-8: BrowserManager + Page 골격

```python
# src/pybrowser/browser/manager.py

class BrowserManager:
    """
    브라우저 라이프사이클 관리.
    async context manager로 사용.
    """
    def __init__(
        self,
        browser_type: str = "chromium",
        headless: bool = True,
        **launch_kwargs,
    ): ...

    async def __aenter__(self) -> "BrowserManager": ...
    async def __aexit__(self, *args) -> None: ...
    async def new_page(self) -> "Page": ...
    async def new_context(self, **kwargs) -> "BrowserContext": ...
```

#### Day 9-10: HTMLDocument (Lite Mode 파서)

```python
# src/pybrowser/parser/html.py

class HTMLDocument:
    """
    lxml 기반 HTML 파서.
    JS 없이 정적 페이지 분석에 사용.
    """
    def __init__(self, html: str, base_url: str = ""): ...
    def to_markdown(self) -> str: ...         # markdownify
    def extract_text(self) -> str: ...        # trafilatura
    def extract_links(self) -> list[dict]: ...
    def structured_data(self) -> dict: ...    # extruct
    def semantic_tree(self, max_depth=5) -> dict: ...
```

### Phase 0 완료 기준

- [ ] `pip install -e .` 성공
- [ ] `pybrowser --version` 동작
- [ ] CI green (lint + unit tests)
- [ ] `BrowserManager` async context manager 동작
- [ ] `HTMLDocument.to_markdown()` 동작

---

## 5. Phase 1: MVP (Week 3-5)

### 목표
Lightpanda의 11개 MCP 도구와 동등한 기능을 Python으로 완성.
Claude Desktop에서 실제 사용 가능한 상태.

### Week 3: 탐색 + 콘텐츠 도구

#### 구현 목표 (11개 중 9개)

```python
# 탐색 (4개)
goto(url, wait_until, timeout)
back(timeout)
forward(timeout)
reload(wait_until, timeout)

# 콘텐츠 (5개)
markdown(selector, include_images, max_length)
links(selector, include_text, absolute_urls)
semantic_tree(max_depth, selector, semantic_only)
structured_data()
get_page_info()
```

#### 테스트 기준
```python
# tests/unit/test_navigation.py
async def test_goto_returns_correct_url(): ...
async def test_goto_timeout_raises_error(): ...
async def test_back_forward_history(): ...

# tests/unit/test_content.py
async def test_markdown_converts_h1(): ...
async def test_links_extracts_all_hrefs(): ...
async def test_semantic_tree_depth_limit(): ...
async def test_structured_data_json_ld(): ...
```

### Week 4: 상호작용 도구 + MCP 서버

#### 구현 목표 (나머지 2개 + MCP)

```python
# 상호작용 (2개 — Lightpanda 완성)
click(selector, button, force, timeout)
fill(selector, value, clear_first, timeout)
evaluate(expression, arg)

# MCP 서버
create_server(name, browser_type, headless)
# → FastMCP with startup/shutdown + all 11 tools
```

#### Claude Desktop 연동 테스트

```json
// ~/Library/Application Support/Claude/claude_desktop_config.json
{
  "mcpServers": {
    "pybrowser": {
      "command": "python",
      "args": ["/path/to/pybrowser/examples/03_mcp_server.py"],
      "env": {"PYBROWSER_HEADLESS": "true"}
    }
  }
}
```

**수동 검증 시나리오**:
1. `goto https://news.ycombinator.com` → 상태 200, title 확인
2. `markdown` → Markdown 텍스트 반환
3. `links` → 30+ 링크 반환
4. `semantic_tree` → 계층 구조 반환
5. `click #hnname` → 네비게이션 성공
6. `evaluate document.title` → 문자열 반환

### Week 5: Lite Mode + 통합 테스트

#### LiteBrowser 완성

```python
# src/pybrowser/lite/browser.py

class LiteBrowser:
    """JS 없는 경량 브라우저 (httpx + lxml)."""

    async def fetch(
        self,
        url: str,
        headers: dict | None = None,
        timeout: float = 30.0,
    ) -> LitePage: ...

    async def fetch_many(
        self,
        urls: list[str],
        concurrency: int = 10,
    ) -> list[LitePage]: ...


class LitePage:
    url: str
    status: int
    html: str

    def extract_text(self) -> str: ...
    def to_markdown(self) -> str: ...
    def extract_links(self) -> list[dict]: ...
    def structured_data(self) -> dict: ...
    def semantic_tree(self, max_depth: int = 5) -> dict: ...
```

#### 통합 테스트

```python
# tests/integration/test_mcp_tools.py

@pytest.mark.integration
class TestLightpandaParity:
    """Lightpanda의 11개 도구가 모두 동작함을 검증."""

    async def test_goto(self): ...
    async def test_back(self): ...
    async def test_forward(self): ...
    async def test_reload(self): ...
    async def test_markdown(self): ...
    async def test_links(self): ...
    async def test_semantic_tree(self): ...
    async def test_structured_data(self): ...
    async def test_click(self): ...
    async def test_fill(self): ...
    async def test_evaluate(self): ...
```

### Phase 1 완료 기준

- [ ] Lightpanda 11/11 도구 구현 완료
- [ ] `pybrowser mcp` CLI 명령 동작
- [ ] Claude Desktop에서 모든 기본 도구 사용 가능
- [ ] LiteBrowser.fetch() + LitePage 완성
- [ ] 통합 테스트 11/11 통과

---

## 6. Phase 2: 기능 완성 (Week 6-8)

### 목표
pybrowser 전용 14개 도구 추가, PyPI 배포 준비.

### Week 6: 미디어 및 접근성 도구

```python
# P1 추가 도구 (6개)
screenshot(selector, full_page, format, quality, path)
pdf(path, format, print_background, landscape)
accessibility_tree(root_selector, interesting_only)
interactive_elements(include_hidden)
wait_for_selector(selector, state, timeout)
hover(selector, timeout)
```

#### screenshot 최우선 구현

스크린샷은 Claude Vision 모델과 결합 시 강력한 시각적 디버깅을 가능하게 한다:

```python
# 예시: AI 에이전트 시각적 검증 흐름
async def visual_qa_flow(page):
    await goto("https://example.com")
    ss = await screenshot(full_page=False)
    # Claude: "스크린샷을 보고 로그인 폼이 있는지 확인해줘"
    # → data:image/png;base64,... 반환
```

### Week 7: 키보드 + 스토리지 도구

```python
# P1 추가 도구 (4개)
press_key(key, selector)
select_option(selector, value, label, index)
scroll(selector, delta_x, delta_y)

# P2 도구 (3개)
cookies_get(urls)
cookies_set(cookies)
storage_get(storage_type, key)
```

### Week 8: PyPI 배포 + 문서화

#### 패키지 배포

```bash
# pyproject.toml 최종 검토
# version = "0.1.0"

# 빌드 및 업로드
python -m build
twine check dist/*
twine upload dist/*

# TestPyPI 먼저 검증
twine upload --repository testpypi dist/*
pip install -i https://test.pypi.org/simple/ pybrowser
```

#### 문서 배포 (MkDocs)

```yaml
# mkdocs.yml
site_name: pybrowser
theme:
  name: material
  features:
    - content.code.copy
    - navigation.tabs
nav:
  - Home: index.md
  - Quick Start: quickstart.md
  - API Reference:
    - Browser: api/browser.md
    - Page: api/page.md
    - LiteBrowser: api/lite.md
    - MCP Server: api/mcp.md
  - Guides:
    - AI Agent Integration: guides/ai_agents.md
    - Claude Desktop Setup: guides/claude_desktop.md
    - Performance Tuning: guides/performance.md
```

### Phase 2 완료 기준

- [ ] 25+ 도구 전체 구현
- [ ] `pip install pybrowser` 동작 (PyPI)
- [ ] `pip install pybrowser[lite]` 동작
- [ ] MkDocs 사이트 배포
- [ ] README 예시 코드 모두 동작
- [ ] 전체 도구 단위 테스트 작성

---

## 7. Phase 3: 성능 및 안정화 (Week 9-12)

### 목표
프로덕션 수준의 안정성과 성능 달성.

### Week 9-10: 성능 최적화

#### BrowserPool 구현

```python
# src/pybrowser/browser/pool.py

class BrowserPool:
    """
    Playwright 브라우저 인스턴스 풀.
    Lightpanda V8 스냅샷의 Python 등가물.

    Chromium 시작 비용 (1-3s) → 풀 사용 시 ~200ms
    """

    def __init__(
        self,
        browser_type: str = "chromium",
        min_pages: int = 2,
        max_pages: int = 10,
        recycle_after: int = 50,  # 요청 수
    ): ...

    async def warm_up(self) -> None:
        """서버 시작 시 min_pages개 페이지를 미리 생성."""
        ...

    async def acquire(self) -> AsyncContextManager["Page"]:
        """풀에서 페이지를 빌려 사용."""
        ...

    async def stats(self) -> dict:
        """풀 상태: {total, idle, busy, recycled}"""
        ...
```

#### 벤치마크 목표

| 지표 | Phase 1 | Phase 3 목표 |
|------|---------|------------|
| Full Mode 첫 요청 | ~3s | ~3s (변화없음) |
| Full Mode 이후 요청 (풀) | ~2s | **< 500ms** |
| Lite Mode | ~800ms | **< 200ms** |
| 동시 요청 처리 | 1개 | **10개** |
| 메모리 (10페이지 풀) | ~2GB | **< 1.5GB** |

### Week 11: 테스트 커버리지 80% 달성

```bash
# 커버리지 측정
pytest --cov=pybrowser --cov-report=html --cov-report=term

# 목표
# src/pybrowser/browser/    90%
# src/pybrowser/lite/       85%
# src/pybrowser/mcp/        80%
# src/pybrowser/parser/     85%
```

#### 추가 테스트 케이스

```python
# 에러 처리 테스트
async def test_goto_network_error(): ...
async def test_click_element_not_found(): ...
async def test_screenshot_invalid_selector(): ...

# 경계 조건 테스트
async def test_semantic_tree_empty_page(): ...
async def test_markdown_very_large_page(): ...
async def test_concurrent_page_requests(): ...

# 브라우저 호환성 테스트
@pytest.mark.parametrize("browser", ["chromium", "firefox", "webkit"])
async def test_all_browsers(browser): ...
```

### Week 12: 안정성 강화

#### 재시도 + 서킷 브레이커

```python
# src/pybrowser/browser/resilience.py

from tenacity import retry, stop_after_attempt, wait_exponential

class ResilientPage:
    """자동 재시도가 내장된 Page 래퍼."""

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=0.5, max=5),
        reraise=True,
    )
    async def goto(self, url: str, **kwargs): ...
```

#### 메모리 누수 방지

```python
# 페이지 사용 후 반드시 정리
async with browser.new_page() as page:
    await page.goto(url)
    result = await page.to_markdown()
# 여기서 page 자동 close()

# Pool 사용 시
async with pool.acquire() as page:
    # 사용
    pass
# 자동 반환 및 cleanup
```

### Phase 3 완료 기준

- [ ] BrowserPool 구현 및 벤치마크 통과
- [ ] pytest 커버리지 80%+
- [ ] 메모리 누수 없음 (10분 연속 실행)
- [ ] 에러 메시지 사용자 친화적으로 개선
- [ ] `pybrowser benchmark` CLI 명령 동작

---

## 8. Phase 4: 고급 기능 (Week 13-16)

### 목표
CDP 서버, 네트워크 인터셉트, 엔터프라이즈 기능.

### Week 13-14: CDP 서버

Puppeteer, Playwright (다른 언어), chromedp와의 호환성.

```python
# src/pybrowser/cdp/server.py

class CDPServer:
    """
    Chrome DevTools Protocol WebSocket 서버.
    포트 9222에서 ws://localhost:9222로 제공.
    Puppeteer 연결: puppeteer.connect({browserURL: 'http://localhost:9222'})
    """

    async def start(self, host: str = "localhost", port: int = 9222) -> None: ...
    async def stop(self) -> None: ...

    async def _handle_client(self, websocket, path): ...
    async def _dispatch(self, message: dict, session_id: str, page) -> dict: ...
```

**지원 CDP 도메인** (Phase 4):
- `Page.*` (navigate, screenshot, PDF, captureSnapshot)
- `Runtime.*` (evaluate, callFunctionOn, getProperties)
- `Network.*` (enable, getResponseBody, setRequestInterception)
- `DOM.*` (getDocument, querySelector, getOuterHTML)
- `Input.*` (dispatchMouseEvent, dispatchKeyEvent)
- `Target.*` (getTargets, createTarget)

### Week 15: 네트워크 인터셉트

```python
# src/pybrowser/mcp/server.py 추가

@mcp.tool()
async def network_intercept(
    url_pattern: str,
    action: str = "block",    # block | mock | log
    mock_body: str | None = None,
    mock_status: int = 200,
) -> dict:
    """
    Intercept network requests matching a URL pattern.

    Use cases:
    - Block ads/trackers: url_pattern="*ads*", action="block"
    - Mock API: url_pattern="*/api/user", action="mock", mock_body='{"id":1}'
    - Log traffic: url_pattern="*", action="log"
    """
    page = _get_page(state)

    async def handle_route(route):
        if action == "block":
            await route.abort()
        elif action == "mock":
            await route.fulfill(status=mock_status, body=mock_body)
        else:  # log
            state.setdefault("network_log", []).append({
                "url": route.request.url,
                "method": route.request.method,
            })
            await route.continue_()

    await page.route(url_pattern, handle_route)
    return {"success": True, "pattern": url_pattern, "action": action}
```

### Week 16: 엔터프라이즈 기능

#### 브라우저 상태 저장/복원

```python
@mcp.tool()
async def save_state(path: str) -> dict:
    """
    Save browser state (cookies, localStorage, sessionStorage).
    Use for authentication persistence between sessions.
    """
    page = _get_page(state)
    context = page.context

    browser_state = {
        "cookies": await context.cookies(),
        "origins": await context.storage_state(),
    }

    import json
    with open(path, "w") as f:
        json.dump(browser_state, f, indent=2)

    return {"path": path, "cookies": len(browser_state["cookies"])}


@mcp.tool()
async def load_state(path: str) -> dict:
    """Restore previously saved browser state."""
    ...
```

#### 멀티-인스턴스 서버 (HTTP API)

```python
# pybrowser serve --port 8080 --workers 4

# HTTP API
# POST /api/goto    → {url} → {url, title, status}
# POST /api/markdown → {} → {markdown}
# GET  /api/health  → {status: "ok", workers: 4}
```

### Phase 4 완료 기준

- [ ] CDP 서버 동작 (Puppeteer 연결 성공)
- [ ] `network_intercept` 도구 동작
- [ ] `save_state` / `load_state` 도구 동작
- [ ] HTTP API 서버 동작
- [ ] 문서 전체 검토 및 갱신

---

## 9. 릴리스 계획

### 버전 관리 (SemVer)

```
v0.1.0 — Phase 1 완료: Lightpanda 11 도구
v0.2.0 — Phase 2 완료: 25+ 도구, PyPI 배포
v0.3.0 — Phase 3 완료: 성능 최적화, 80% 테스트
v0.4.0 — Phase 4 완료: CDP, 네트워크 인터셉트
v1.0.0 — 안정화: API 고정, 프로덕션 지원
```

### 릴리스 체크리스트

```markdown
## v0.1.0 릴리스 체크리스트

- [ ] CHANGELOG.md 작성
- [ ] pyproject.toml version 갱신
- [ ] git tag v0.1.0
- [ ] GitHub Release 생성
- [ ] PyPI 업로드 (TestPyPI → PyPI)
- [ ] README badges 갱신
- [ ] Twitter/LinkedIn 공지
```

---

## 10. 리스크 관리

### 고위험 리스크

| ID | 리스크 | 확률 | 영향 | 완화 전략 |
|----|--------|------|------|----------|
| R1 | Playwright API 변경 | 낮음 | 높음 | 버전 고정 (`playwright==1.49.*`) |
| R2 | FastMCP API 변경 | 중간 | 높음 | 버전 고정, adapter 레이어 |
| R3 | Chromium 메모리 초과 | 중간 | 중간 | BrowserPool + recycle_after |
| R4 | JS-heavy 사이트 타임아웃 | 높음 | 낮음 | `wait_until="domcontentloaded"` 기본값 |

### 기술적 부채 관리

```python
# 기술 부채로 남기는 항목 (의도적 결정)
# 1. ZigToCurlAllocator 통합 메모리: Python GC로 대체 (기능 동일)
# 2. V8 스냅샷 (<100ms 시작): BrowserPool으로 보완 (~200ms)
# 3. 단일 스레드 모델: asyncio로 대체 (concurrent.futures 대신)
# 4. Zig unsafe 포인터 최적화: 불필요 (Python 성능 목표가 다름)
```

---

## 11. 성공 지표 (KPI)

### 기능 KPI

| 지표 | Phase 1 | Phase 2 | Phase 3 |
|------|---------|---------|---------|
| Lightpanda 동등 도구 수 | 11/11 | 11/11 | 11/11 |
| 전체 도구 수 | 11 | 25+ | 25+ |
| 테스트 커버리지 | 30% | 60% | 80%+ |
| 문서 커버리지 | 50% | 100% | 100% |

### 성능 KPI

| 지표 | 측정 방법 | Phase 1 | Phase 3 |
|------|---------|---------|---------|
| goto 응답 시간 | p95, 100회 실행 | < 5s | < 3s |
| markdown 응답 시간 | p95, 100회 실행 | < 2s | < 1s |
| Lite Mode 응답 | p95, 100회 실행 | < 1s | < 200ms |
| 동시 처리 | vegeta load test | 1 RPS | 10 RPS |
| 메모리 (기본) | heapy 측정 | < 500MB | < 300MB |

### 커뮤니티 KPI

| 지표 | 3개월 | 6개월 |
|------|-------|-------|
| GitHub Stars | 100+ | 500+ |
| PyPI 다운로드/월 | 500+ | 5,000+ |
| GitHub Issues 해결률 | 70%+ | 85%+ |
| Discord 멤버 | 50+ | 200+ |
