# 06. 기술 스택 및 의존성

## 목차

1. [기술 스택 개요](#1-기술-스택-개요)
2. [핵심 의존성](#2-핵심-의존성)
3. [선택 이유 및 대안 비교](#3-선택-이유-및-대안-비교)
4. [설치 가이드](#4-설치-가이드)
5. [의존성 버전 정책](#5-의존성-버전-정책)
6. [빌드 및 배포](#6-빌드-및-배포)
7. [개발 환경 설정](#7-개발-환경-설정)
8. [Lightpanda 기술 스택 비교](#8-lightpanda-기술-스택-비교)

---

## 1. 기술 스택 개요

```
┌──────────────────────────────────────────────────────┐
│                     pybrowser                         │
├────────────────────────┬─────────────────────────────┤
│    Full Mode           │    Lite Mode                 │
├────────────────────────┼─────────────────────────────┤
│ Playwright 1.49+       │ httpx 0.28+                  │
│ Chromium / Firefox /   │ lxml 5.3+                    │
│ WebKit                 │ html5lib 1.1+ (fallback)     │
├────────────────────────┴─────────────────────────────┤
│                   공통 레이어                          │
├──────────────────────────────────────────────────────┤
│ FastMCP 2.0+    — MCP 서버 프레임워크                  │
│ markdownify 0.14+ — HTML → Markdown                  │
│ trafilatura 2.0+  — 텍스트 추출                       │
│ extruct 0.16+     — 구조화 데이터 (JSON-LD, OpenGraph) │
│ websockets 13+    — CDP WebSocket 서버                │
├──────────────────────────────────────────────────────┤
│                   Python 런타임                        │
│         Python 3.11+ / asyncio / typing               │
└──────────────────────────────────────────────────────┘
```

---

## 2. 핵심 의존성

### 2.1 필수 의존성 (Full Mode)

| 패키지 | 버전 | 용도 | Lightpanda 동등 |
|--------|------|------|----------------|
| `playwright` | `>=1.49,<2.0` | 브라우저 제어 (Chromium/Firefox/WebKit) | Zig + CDP 클라이언트 |
| `fastmcp` | `>=2.0,<3.0` | MCP 서버 프레임워크 | Zig MCP 내장 구현 |
| `markdownify` | `>=0.14,<1.0` | HTML → Markdown 변환 | 자체 구현 |
| `trafilatura` | `>=2.0,<3.0` | 본문 텍스트 추출 | 자체 구현 |
| `extruct` | `>=0.16,<1.0` | JSON-LD, OpenGraph, Microdata 추출 | 자체 구현 |
| `websockets` | `>=13.0,<14.0` | CDP WebSocket 서버 | libwebsockets (C) |

### 2.2 선택 의존성 (Lite Mode)

```toml
# pyproject.toml
[project.optional-dependencies]
lite = [
    "httpx[http2]>=0.28,<1.0",
    "lxml>=5.3,<7.0",
    "html5lib>=1.1,<2.0",
    "cssselect>=1.2,<2.0",
]
```

| 패키지 | 버전 | 용도 |
|--------|------|------|
| `httpx[http2]` | `>=0.28,<1.0` | 비동기 HTTP 클라이언트 (HTTP/2 지원) |
| `lxml` | `>=5.3,<7.0` | 고성능 XML/HTML 파서 (C 기반) |
| `html5lib` | `>=1.1,<2.0` | 브라우저 표준 HTML5 파서 (fallback) |
| `cssselect` | `>=1.2,<2.0` | CSS 선택자 → XPath 변환 (lxml 연동) |

### 2.3 개발 의존성

```toml
[project.optional-dependencies]
dev = [
    # 테스트
    "pytest>=8.0",
    "pytest-asyncio>=0.24",
    "pytest-cov>=6.0",
    "pytest-mock>=3.14",

    # 정적 분석
    "ruff>=0.8",
    "mypy>=1.13",
    "pyright>=1.1",

    # 문서
    "mkdocs>=1.6",
    "mkdocs-material>=9.5",
    "mkdocstrings[python]>=0.27",

    # 빌드
    "hatchling>=1.26",
    "build>=1.2",
    "twine>=6.0",

    # 선택
    "Pillow>=11.0",          # 스크린샷 크기 측정
    "tenacity>=9.0",         # 재시도 로직
]
```

---

## 3. 선택 이유 및 대안 비교

### 3.1 브라우저 자동화 레이어: Playwright vs 대안

| 항목 | **Playwright** ✅ | Selenium 4 | Pyppeteer | Splash |
|------|-----------------|-----------|----------|--------|
| 브라우저 지원 | Chromium, Firefox, WebKit | Chrome, Firefox, Edge | Chrome only | Chromium only |
| 비동기 API | ✅ 네이티브 asyncio | ❌ 별도 라이브러리 필요 | ✅ asyncio | ❌ Twisted |
| 자동 대기 | ✅ 자동 (actionability) | ❌ 수동 `time.sleep` | ⚠️ 수동 | ❌ 수동 |
| CDP 접근 | ✅ `page.cdp_session` | ❌ 불편 | ✅ 직접 | ❌ |
| 스크린샷 | ✅ 요소/전체/뷰포트 | ⚠️ 뷰포트만 | ✅ | ✅ |
| PDF 내보내기 | ✅ | ❌ | ✅ | ❌ |
| 네트워크 인터셉트 | ✅ `page.route()` | ❌ | ⚠️ 복잡 | ✅ |
| 커뮤니티/유지보수 | ✅ Microsoft 지원 | ✅ 성숙 | ❌ 비활성 | ❌ 비활성 |
| 설치 크기 | ~2GB (브라우저 포함) | ~200MB | ~1GB | ~500MB |

**결론**: Playwright는 asyncio 네이티브, 3개 브라우저 지원, 자동 대기, Microsoft의 활발한 유지보수로 명확한 최선택이다.

---

### 3.2 MCP 서버 프레임워크: FastMCP vs 대안

| 항목 | **FastMCP** ✅ | mcp (공식 SDK) | 자체 구현 |
|------|--------------|--------------|---------|
| 도구 등록 | ✅ 데코레이터 | ✅ 데코레이터 | 수동 |
| JSON Schema 자동 생성 | ✅ 타입 힌트에서 | ✅ | 수동 |
| 스트리밍 지원 | ✅ | ✅ | 수동 |
| 테스트 유틸리티 | ✅ `test_client()` | ⚠️ 부족 | 수동 |
| HTTP 서버 모드 | ✅ | ⚠️ 실험적 | 수동 |
| 문서화 | ✅ 좋음 | ⚠️ 기본 | N/A |
| Anthropic 공식 | ❌ | ✅ | N/A |

**결론**: FastMCP가 DX(개발자 경험)가 월등히 좋다. 공식 SDK보다 빠르게 도구를 작성할 수 있다.

---

### 3.3 HTML → Markdown: markdownify vs 대안

| 항목 | **markdownify** ✅ | html2text | readability-lxml | turndown (JS) |
|------|------------------|----------|----------------|--------------|
| GFM 지원 | ✅ | ⚠️ 부분 | ❌ | ✅ |
| 표(table) 변환 | ✅ | ❌ | ❌ | ✅ |
| 선택적 태그 제거 | ✅ `strip=["img"]` | ⚠️ | N/A | ✅ |
| 커스터마이징 | ✅ 서브클래스 | ⚠️ | N/A | ✅ |
| Python 네이티브 | ✅ | ✅ | ✅ | ❌ (Node.js) |
| 유지보수 | ✅ 활성 | ⚠️ 느림 | ✅ | N/A |

---

### 3.4 본문 추출: trafilatura vs 대안

| 항목 | **trafilatura** ✅ | newspaper3k | boilerpy3 | readability |
|------|------------------|------------|----------|------------|
| 정확도 (벤치마크) | **98.6%** | 91.2% | 85.3% | 87.4% |
| 메타데이터 추출 | ✅ | ✅ | ❌ | ❌ |
| 다국어 지원 | ✅ | ⚠️ | ❌ | ❌ |
| Markdown 출력 | ✅ | ❌ | ❌ | ❌ |
| 속도 | ✅ 빠름 | ⚠️ 느림 (NLP) | ✅ | ✅ |
| 의존성 | 가벼움 | 무거움 (NLTK 등) | 가벼움 | 가벼움 |

---

### 3.5 구조화 데이터: extruct vs 대안

| 항목 | **extruct** ✅ | schema-reader | mf2py |
|------|--------------|--------------|------|
| JSON-LD | ✅ | ✅ | ❌ |
| OpenGraph | ✅ | ✅ | ❌ |
| Microdata | ✅ | ⚠️ | ❌ |
| Microformat2 | ✅ | ❌ | ✅ |
| RDFa | ✅ | ❌ | ❌ |
| 유지보수 | ✅ 활성 | ❌ 비활성 | ⚠️ |

---

### 3.6 HTTP 클라이언트 (Lite Mode): httpx vs 대안

| 항목 | **httpx** ✅ | aiohttp | requests | urllib3 |
|------|------------|---------|---------|---------|
| 비동기 API | ✅ asyncio 네이티브 | ✅ | ❌ | ❌ |
| HTTP/2 | ✅ (옵션) | ❌ | ❌ | ❌ |
| requests 호환 API | ✅ | ❌ | N/A | N/A |
| 연결 풀링 | ✅ | ✅ | ✅ | ✅ |
| 타임아웃 세밀 제어 | ✅ connect/read/write | ⚠️ | ✅ | ✅ |
| 테스트 클라이언트 | ✅ `httpx.AsyncClient` | ⚠️ | ✅ | N/A |

---

### 3.7 HTML 파서 (Lite Mode): lxml vs html5lib

| 항목 | **lxml** (기본) | **html5lib** (fallback) |
|------|---------------|------------------------|
| 파싱 속도 | **~5ms** (C 기반) | ~80ms (순수 Python) |
| 표준 준수 | ⚠️ 80% (잘못된 HTML에 취약) | ✅ 99%+ (브라우저와 동일) |
| 메모리 | ✅ 낮음 | ⚠️ 높음 |
| CSS 선택자 | ✅ (cssselect 필요) | ✅ (내장) |
| 사용 전략 | 정상 HTML, 속도 중시 | 깨진 HTML, 정확성 중시 |

**전략**: `parser="auto"` → lxml 먼저 시도, 파싱 실패 시 html5lib 자동 fallback.

```python
class HTMLDocument:
    def __init__(self, html: str, parser: str = "auto"):
        if parser == "auto":
            try:
                self._tree = lxml.html.fromstring(html)
                self._backend = "lxml"
            except Exception:
                self._tree = html5lib.parse(html, treebuilder="lxml")
                self._backend = "html5lib"
```

---

## 4. 설치 가이드

### 4.1 기본 설치

```bash
# 최소 설치 (Full Mode only)
pip install pybrowser

# Playwright 브라우저 바이너리 설치 (최초 1회)
playwright install chromium          # ~130MB
playwright install chromium firefox  # Firefox 추가
playwright install                   # 모든 브라우저

# Lite Mode 포함
pip install "pybrowser[lite]"

# 개발 환경
pip install "pybrowser[dev]"
```

### 4.2 uv (권장)

```bash
# uv는 pip보다 10-100x 빠름
uv pip install pybrowser
uv pip install "pybrowser[lite]"

# 가상환경 포함
uv venv && source .venv/bin/activate
uv pip install "pybrowser[dev]"
```

### 4.3 conda

```bash
conda create -n pybrowser python=3.11
conda activate pybrowser
pip install "pybrowser[lite]"        # pip 사용 (conda-forge 미등록)
playwright install chromium
```

### 4.4 Docker

```dockerfile
# Dockerfile
FROM python:3.11-slim

# Playwright 시스템 의존성
RUN apt-get update && apt-get install -y \
    libnss3 libnspr4 libdbus-1-3 libatk1.0-0 \
    libatk-bridge2.0-0 libcups2 libxkbcommon0 \
    libxcomposite1 libxdamage1 libxfixes3 libxrandr2 \
    libgbm1 libasound2 && \
    rm -rf /var/lib/apt/lists/*

RUN pip install pybrowser
RUN playwright install --with-deps chromium

CMD ["pybrowser", "mcp"]
```

```bash
# 빌드 및 실행
docker build -t pybrowser .
docker run -it pybrowser

# Claude Desktop에서 Docker MCP 연결
# {
#   "mcpServers": {
#     "pybrowser": {
#       "command": "docker",
#       "args": ["run", "-i", "--rm", "pybrowser"]
#     }
#   }
# }
```

### 4.5 시스템 요구사항

| 항목 | 최소 | 권장 |
|------|------|------|
| Python | 3.11 | 3.12+ |
| RAM | 512MB (Lite) / 2GB (Full) | 4GB+ (Full) |
| 저장공간 | 200MB (Lite) / 2.5GB (Full) | 5GB+ |
| OS | Linux x64, macOS x64/ARM, Windows x64 | Linux (서버 배포) |
| CPU | 1 core | 4+ cores (동시 요청) |

---

## 5. 의존성 버전 정책

### 5.1 버전 고정 전략

```toml
# pyproject.toml — 런타임 의존성: 느슨한 하한 고정
[project]
dependencies = [
    "playwright>=1.49,<2.0",    # major 변경 방지
    "fastmcp>=2.0,<3.0",        # major 변경 방지
    "markdownify>=0.14,<1.0",
    "trafilatura>=2.0,<3.0",
    "extruct>=0.16,<1.0",
    "websockets>=13.0,<14.0",
]

# uv.lock / requirements.txt — 개발환경: 완전 고정
# playwright==1.49.0
# fastmcp==2.1.0
# ...
```

### 5.2 업그레이드 정책

```bash
# 월 1회 의존성 검토
pip list --outdated
pip-audit  # 보안 취약점 스캔

# 자동 업데이트 (Dependabot)
# .github/dependabot.yml
version: 2
updates:
  - package-ecosystem: pip
    directory: /
    schedule:
      interval: weekly
    open-pull-requests-limit: 5
```

### 5.3 보안 스캔

```bash
# 개발 의존성
pip install pip-audit safety

# 실행
pip-audit                    # CVE 스캔
safety check                 # Safety DB 스캔

# CI에서 자동 실행
# .github/workflows/security.yml
```

---

## 6. 빌드 및 배포

### 6.1 pyproject.toml 전체 구조

```toml
[build-system]
requires = ["hatchling>=1.26"]
build-backend = "hatchling.build"

[project]
name = "pybrowser"
version = "0.1.0"
description = "Python headless browser library for AI agents"
readme = "README.md"
license = {text = "MIT"}
requires-python = ">=3.11"
authors = [{name = "pybrowser contributors"}]
keywords = ["browser", "playwright", "mcp", "ai-agent", "automation", "headless"]
classifiers = [
    "Development Status :: 3 - Alpha",
    "Intended Audience :: Developers",
    "License :: OSI Approved :: MIT License",
    "Programming Language :: Python :: 3",
    "Programming Language :: Python :: 3.11",
    "Programming Language :: Python :: 3.12",
    "Programming Language :: Python :: 3.13",
    "Topic :: Internet :: WWW/HTTP :: Browsers",
    "Topic :: Software Development :: Libraries :: Python Modules",
    "Framework :: AsyncIO",
]

dependencies = [
    "playwright>=1.49,<2.0",
    "fastmcp>=2.0,<3.0",
    "markdownify>=0.14,<1.0",
    "trafilatura>=2.0,<3.0",
    "extruct>=0.16,<1.0",
    "websockets>=13.0,<14.0",
]

[project.optional-dependencies]
lite = [
    "httpx[http2]>=0.28,<1.0",
    "lxml>=5.3,<7.0",
    "html5lib>=1.1,<2.0",
    "cssselect>=1.2,<2.0",
]
dev = [
    "pytest>=8.0",
    "pytest-asyncio>=0.24",
    "pytest-cov>=6.0",
    "pytest-mock>=3.14",
    "ruff>=0.8",
    "mypy>=1.13",
    "mkdocs>=1.6",
    "mkdocs-material>=9.5",
    "mkdocstrings[python]>=0.27",
    "hatchling>=1.26",
    "build>=1.2",
    "twine>=6.0",
    "Pillow>=11.0",
    "tenacity>=9.0",
    "pybrowser[lite]",
]

[project.urls]
Homepage = "https://github.com/pybrowser/pybrowser"
Documentation = "https://pybrowser.readthedocs.io"
Repository = "https://github.com/pybrowser/pybrowser"
Issues = "https://github.com/pybrowser/pybrowser/issues"
Changelog = "https://github.com/pybrowser/pybrowser/blob/main/CHANGELOG.md"

[project.scripts]
pybrowser = "pybrowser.cli:main"

[tool.hatch.build.targets.wheel]
packages = ["src/pybrowser"]

[tool.hatch.build.targets.sdist]
include = [
    "src/",
    "tests/",
    "docs/",
    "README.md",
    "CHANGELOG.md",
    "LICENSE",
]
```

### 6.2 빌드 프로세스

```bash
# 1. 버전 갱신
# pyproject.toml: version = "0.1.0"

# 2. 빌드
python -m build
# dist/
#   pybrowser-0.1.0-py3-none-any.whl
#   pybrowser-0.1.0.tar.gz

# 3. 검증
twine check dist/*

# 4. TestPyPI 업로드
twine upload --repository testpypi dist/*
pip install -i https://test.pypi.org/simple/ pybrowser==0.1.0

# 5. PyPI 업로드
twine upload dist/*
pip install pybrowser
```

### 6.3 GitHub Actions 릴리스 자동화

```yaml
# .github/workflows/release.yml
name: Release

on:
  push:
    tags: ["v*"]

jobs:
  release:
    runs-on: ubuntu-latest
    permissions:
      id-token: write  # PyPI trusted publishing
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: {python-version: "3.11"}

      - name: Install build tools
        run: pip install build twine

      - name: Build
        run: python -m build

      - name: Publish to PyPI
        uses: pypa/gh-action-pypi-publish@release/v1
        # Trusted Publisher — API 토큰 불필요!

      - name: Create GitHub Release
        uses: softprops/action-gh-release@v2
        with:
          files: dist/*
          generate_release_notes: true
```

---

## 7. 개발 환경 설정

### 7.1 빠른 시작

```bash
# 1. 레포 클론
git clone https://github.com/pybrowser/pybrowser
cd pybrowser

# 2. 가상환경 생성 (uv 권장)
uv venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate   # Windows

# 3. 개발 모드 설치
uv pip install -e ".[dev]"

# 4. Playwright 브라우저 설치
playwright install chromium

# 5. 테스트 실행
pytest tests/unit/ -v

# 6. 통합 테스트 (실제 브라우저)
pytest tests/integration/ -v -m integration
```

### 7.2 도구 설정

```toml
# pyproject.toml

[tool.ruff]
line-length = 100
target-version = "py311"
select = ["E", "W", "F", "I", "B", "C4", "UP", "ANN"]
ignore = ["ANN101", "ANN102"]

[tool.ruff.per-file-ignores]
"tests/**" = ["ANN", "S101"]

[tool.mypy]
python_version = "3.11"
strict = true
ignore_missing_imports = true
exclude = ["tests/"]

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
markers = [
    "integration: marks tests requiring real browser (deselect with -m 'not integration')",
    "slow: marks slow tests (> 10s)",
]
addopts = "-v --tb=short"

[tool.coverage.run]
source = ["src/pybrowser"]
omit = ["tests/*", "examples/*"]

[tool.coverage.report]
exclude_lines = [
    "pragma: no cover",
    "def __repr__",
    "if TYPE_CHECKING:",
    "raise NotImplementedError",
]
```

### 7.3 pre-commit 훅

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.8.0
    hooks:
      - id: ruff
        args: [--fix]
      - id: ruff-format

  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.13.0
    hooks:
      - id: mypy
        additional_dependencies:
          - playwright-stubs
          - types-lxml

  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.6.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-toml
```

```bash
# pre-commit 설치
pip install pre-commit
pre-commit install

# 수동 실행
pre-commit run --all-files
```

### 7.4 VSCode 설정

```json
// .vscode/settings.json
{
    "python.defaultInterpreterPath": "${workspaceFolder}/.venv/bin/python",
    "editor.formatOnSave": true,
    "[python]": {
        "editor.defaultFormatter": "charliermarsh.ruff",
        "editor.codeActionsOnSave": {
            "source.fixAll.ruff": "explicit",
            "source.organizeImports.ruff": "explicit"
        }
    },
    "python.testing.pytestEnabled": true,
    "python.testing.pytestArgs": ["tests"],
    "python.analysis.typeCheckingMode": "basic"
}
```

---

## 8. Lightpanda 기술 스택 비교

| 컴포넌트 | Lightpanda (Zig) | pybrowser (Python) | 성능 비율 |
|---------|-----------------|-------------------|---------|
| 언어 | Zig 0.15.2 | Python 3.11+ | Python 5-10x 느림 |
| HTTP 클라이언트 | libcurl (C) | httpx (Python+C) | ~2x 느림 |
| HTML 파서 | html5lib (Zig) | lxml (C 바인딩) | ~동등 |
| JS 엔진 | V8 (rusty_v8) | Chromium V8 (via Playwright) | ~동등 |
| DOM | Zig 네이티브 | Playwright DOM | ~동등 |
| MCP 서버 | Zig 내장 구현 | FastMCP (Python) | ~동등 (I/O bound) |
| CDP 서버 | Zig 내장 구현 | websockets (Python) | ~동등 (I/O bound) |
| 메모리 관리 | 수동 + GPA (24MB) | Python GC + Chromium (~200MB) | 8x 많음 |
| 빌드 시스템 | zig build | hatchling | N/A |
| 브라우저 시작 | < 100ms (V8 snapshot) | 1-3s (Chromium) | 10-30x 느림 |
| 브라우저 시작 (풀) | < 100ms | ~200ms (BrowserPool) | 2x 느림 |
| 실제 페이지 처리 | ~2.3s | ~3-5s | 1.5-2x 느림 |

### 8.1 성능 격차가 수용 가능한 이유

```
AI 에이전트 워크플로 시간 분배:
┌──────────────────────────────────────────────────────┐
│ 총 사이클: ~15-30초                                   │
├─────────────────────┬────────────────────────────────┤
│ LLM 추론           │ ██████████████████  10-20s (70%) │
│ 브라우저 (pybrowser)│ ████               3-5s   (25%) │
│ 브라우저 (Lightpanda)│ ██                2-3s   (15%) │
│ 기타 처리          │ █                  1-2s    (5%) │
└─────────────────────┴────────────────────────────────┘

결론: LLM 추론이 병목 → 브라우저 2x 속도 차이는 전체 사이클의 5-10%에 불과
```

### 8.2 pybrowser가 Lightpanda보다 우수한 항목

| 기능 | Lightpanda | pybrowser |
|------|-----------|----------|
| 스크린샷 | ❌ | ✅ (Playwright 네이티브) |
| PDF 내보내기 | ❌ | ✅ |
| 브라우저 선택 | 자체 엔진만 | Chromium/Firefox/WebKit |
| 멀티탭 | ❌ | ✅ |
| 쿠키/스토리지 | ❌ | ✅ |
| 네트워크 인터셉트 | ❌ | ✅ |
| MCP 도구 수 | 11개 | 25+개 |
| Python 생태계 연동 | ❌ | ✅ (모든 pip 패키지) |
| 설치 난이도 | 중간 (Zig 빌드) | **낮음** (pip install) |
| Windows 지원 | ⚠️ 실험적 | ✅ 공식 지원 |
