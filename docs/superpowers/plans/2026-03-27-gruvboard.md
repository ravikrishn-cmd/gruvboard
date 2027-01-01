# GruvBoard Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a custom self-hosted homelab dashboard (GruvBoard) with real-time health monitoring, systemd integration via D-Bus, SSE streaming, and a plugin-based widget system — all styled in Gruvbox Dark.

**Architecture:** FastAPI async backend serves REST + SSE endpoints, queries systemd via D-Bus (`dbus-next`), collects metrics with `psutil`, stores history in SQLite. React 18 + TypeScript frontend with Vite, Tailwind (Gruvbox theme), shadcn/ui, Recharts. Backend serves built frontend via StaticFiles. Single systemd unit for deployment.

**Tech Stack:** Python 3.14 / FastAPI / uvicorn / dbus-next / psutil / httpx / aiosqlite / Pydantic v2 / uv | React 18 / TypeScript / Vite / Tailwind v3 / shadcn/ui / Recharts / lucide-react / pnpm

---

## File Map

### Backend (`backend/`)
| File | Responsibility |
|------|---------------|
| `pyproject.toml` | Python project config, dependencies (managed by uv) |
| `config.toml` | Declarative app/service definitions |
| `backend/__init__.py` | Package marker |
| `backend/main.py` | FastAPI app, lifespan, static mount, router includes |
| `backend/config.py` | TOML loader + Pydantic models for config validation |
| `backend/db.py` | aiosqlite connection, schema migrations, query helpers |
| `backend/routers/__init__.py` | Package marker |
| `backend/routers/apps.py` | `/api/apps` endpoints — app list, single app, history |
| `backend/routers/system.py` | `/api/system` endpoints — CPU, RAM, disk, network |
| `backend/routers/services.py` | `/api/services/{unit}/*` — start/stop/restart via D-Bus |
| `backend/routers/events.py` | `/api/events` — SSE stream endpoint |
| `backend/services/__init__.py` | Package marker |
| `backend/services/health_checker.py` | Async background loop: HTTP health checks per app |
| `backend/services/systemd_monitor.py` | D-Bus async interface to systemd1 Manager |
| `backend/services/metrics_collector.py` | psutil-based system metrics gathering loop |
| `backend/services/app_apis/__init__.py` | Package marker |
| `backend/services/app_apis/ollama.py` | Ollama API adapter (models, running inferences) |
| `backend/services/app_apis/caddy.py` | Caddy admin API adapter (routes, upstreams) |
| `backend/models/__init__.py` | Package marker |
| `backend/models/schemas.py` | Pydantic v2 response/request models for all endpoints |
| `tests/test_config.py` | Config loader tests |
| `tests/test_db.py` | Database tests |
| `tests/test_health_checker.py` | Health checker logic tests |
| `tests/test_metrics.py` | Metrics collector tests |
| `tests/test_routers.py` | API endpoint integration tests |
| `tests/conftest.py` | Shared fixtures |

### Frontend (`frontend/`)
| File | Responsibility |
|------|---------------|
| `frontend/index.html` | HTML entry with font links |
| `frontend/vite.config.ts` | Vite config with API proxy |
| `frontend/tailwind.config.ts` | Gruvbox Dark theme extension |
| `frontend/tsconfig.json` | TypeScript config |
| `frontend/postcss.config.js` | PostCSS with Tailwind |
| `frontend/components.json` | shadcn/ui config |
| `frontend/src/main.tsx` | React entry point |
| `frontend/src/App.tsx` | Top-level layout + SSE connection |
| `frontend/src/globals.css` | Gruvbox CSS vars, font imports, Tailwind layers |
| `frontend/src/lib/api.ts` | Typed fetch wrappers for all backend endpoints |
| `frontend/src/lib/sse.ts` | `useEventStream()` hook for SSE |
| `frontend/src/lib/utils.ts` | `cn()` helper and misc utilities |
| `frontend/src/hooks/useApps.ts` | Fetch + SSE-updated app list |
| `frontend/src/hooks/useSystemMetrics.ts` | Real-time system metrics from SSE |
| `frontend/src/hooks/useAppHistory.ts` | Fetch historical data for charts |
| `frontend/src/components/ui/*.tsx` | shadcn/ui primitives (installed via CLI) |
| `frontend/src/components/layout/Header.tsx` | Dashboard title, system uptime, clock |
| `frontend/src/components/layout/Sidebar.tsx` | Category nav, quick search filter |
| `frontend/src/components/layout/SystemBar.tsx` | Top bar: CPU %, RAM %, disk %, network |
| `frontend/src/components/dashboard/AppGrid.tsx` | Grid of app cards, filterable |
| `frontend/src/components/dashboard/AppCard.tsx` | Single app tile with status |
| `frontend/src/components/dashboard/CategorySection.tsx` | Grouped section with header |
| `frontend/src/components/drilldown/AppDrawer.tsx` | Slide-out panel for app details |
| `frontend/src/components/drilldown/HealthChart.tsx` | Recharts uptime/response time |
| `frontend/src/components/drilldown/ServiceControls.tsx` | Start/Stop/Restart with confirm |
| `frontend/src/components/common/StatusBadge.tsx` | Colored dot + label |
| `frontend/src/components/common/MetricGauge.tsx` | Mini gauge for CPU/RAM/disk |
| `frontend/src/components/common/SparkLine.tsx` | Tiny inline trend chart |
| `frontend/src/widgets/registry.ts` | Widget ID → component mapping |
| `frontend/src/widgets/types.ts` | WidgetProps interface |
| `frontend/src/widgets/GenericWidget.tsx` | Default widget: systemd + resources |
| `frontend/src/widgets/OllamaWidget.tsx` | Ollama: models, VRAM, inferences |
| `frontend/src/widgets/CaddyWidget.tsx` | Caddy: routes, upstreams, TLS |
| `frontend/src/types/app.ts` | AppConfig, AppStatus, HealthRecord |
| `frontend/src/types/system.ts` | SystemMetrics, DiskInfo, NetworkInfo |
| `frontend/src/types/events.ts` | SSE event payload types |

### Deploy
| File | Responsibility |
|------|---------------|
| `deploy/gruvboard.service` | systemd unit file |
| `justfile` | Dev/build/deploy commands |
| `.gitignore` | Ignore patterns |
| `README.md` | Setup instructions |

---

## Parallelization Map

```
Task 1 (Scaffold Backend) ──┬──> Task 3 (Config Loader) ──> Task 4 (Database) ──┬──> Task 5 (System Metrics)
                            │                                                     ├──> Task 6 (systemd D-Bus)
                            │                                                     └──> Task 7 (Health Checker)
                            │                                                              │
                            │    ┌─────────────────────────────────────────────────────────┘
                            │    v
                            │  Task 8 (SSE + Events Router) ──> Task 9 (REST API Assembly)
                            │
Task 2 (Scaffold Frontend) ─┴──> Task 10 (Theme + Layout) ──> Task 11 (Types + API Client)
                                       │
                                       v
                                 Task 12 (App Grid + Cards) ──> Task 13 (Drill-down Drawer)
                                                                       │
                                                                       v
                                                                 Task 14 (Widget System)
                                                                       │
                                                                       v
                                                                 Task 15 (Integration + Deploy)
```

Tasks that can run in parallel:
- Task 1 + Task 2 (backend scaffold + frontend scaffold)
- Task 5 + Task 6 + Task 7 (metrics + systemd + health checker, after DB is ready)
- Backend tasks and frontend tasks are largely independent until Task 15

---

## Task 1: Backend Project Scaffold

**Files:**
- Create: `pyproject.toml`
- Create: `backend/__init__.py`
- Create: `backend/models/__init__.py`
- Create: `backend/routers/__init__.py`
- Create: `backend/services/__init__.py`
- Create: `backend/services/app_apis/__init__.py`
- Create: `tests/__init__.py`
- Create: `tests/conftest.py`

- [ ] **Step 1: Initialize Python project with uv**

```bash
cd /home/ravikrishn/Projects/gruvboard
uv init --name gruvboard --python 3.14
```

- [ ] **Step 2: Add all backend dependencies**

```bash
cd /home/ravikrishn/Projects/gruvboard
uv add fastapi uvicorn[standard] sse-starlette psutil dbus-next httpx aiosqlite pydantic tomli
uv add --dev pytest pytest-asyncio httpx ruff
```

Note: `tomli` is only needed for Python < 3.11, but Python 3.14 has `tomllib` in stdlib. We'll use `tomllib` directly. Remove `tomli` after init:

```bash
uv remove tomli
```

- [ ] **Step 3: Create backend package structure**

Create `backend/__init__.py`:
```python
```

Create `backend/models/__init__.py`:
```python
```

Create `backend/routers/__init__.py`:
```python
```

Create `backend/services/__init__.py`:
```python
```

Create `backend/services/app_apis/__init__.py`:
```python
```

Create `tests/__init__.py`:
```python
```

- [ ] **Step 4: Create test conftest with shared fixtures**

Create `tests/conftest.py`:
```python
from pathlib import Path
import pytest

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def sample_config_path(tmp_path: Path) -> Path:
    config = tmp_path / "config.toml"
    config.write_text('''
[dashboard]
title = "TestBoard"
host = "127.0.0.1"
port = 9500
poll_interval_seconds = 30
metrics_history_days = 7

[[apps]]
id = "test-app"
name = "Test App"
icon = "box"
url = "http://localhost:8080"
health_endpoint = "/health"
health_method = "GET"
expected_status = 200
systemd_unit = "test-app.service"
widget = "generic"
tags = ["test"]
category = "Testing"

[[apps]]
id = "ollama"
name = "Ollama"
icon = "brain"
url = "http://localhost:11434"
health_endpoint = "/api/version"
health_method = "GET"
expected_status = 200
systemd_unit = "ollama.service"
widget = "ollama"
tags = ["ai", "llm"]
category = "AI & ML"
''')
    return config


@pytest.fixture
def sample_db_path(tmp_path: Path) -> Path:
    return tmp_path / "gruvboard.db"
```

- [ ] **Step 5: Create the actual config.toml**

Create `config.toml`:
```toml
[dashboard]
title = "GruvBoard"
host = "127.0.0.1"
port = 9500
poll_interval_seconds = 30
metrics_history_days = 30

[[apps]]
id = "ollama"
name = "Ollama"
icon = "brain"
url = "http://localhost:11434"
health_endpoint = "/api/version"
health_method = "GET"
expected_status = 200
systemd_unit = "ollama.service"
widget = "ollama"
tags = ["ai", "llm"]
category = "AI & ML"

[[apps]]
id = "open-webui"
name = "Open WebUI"
icon = "message-square"
url = "http://localhost:3000"
health_endpoint = "/"
health_method = "GET"
expected_status = 200
systemd_unit = "open-webui.service"
widget = "generic"
tags = ["ai", "chat"]
category = "AI & ML"

[[apps]]
id = "caddy"
name = "Caddy"
icon = "shield"
url = "http://localhost:2019"
health_endpoint = "/config/"
health_method = "GET"
expected_status = 200
systemd_unit = "caddy.service"
widget = "caddy"
tags = ["proxy", "web"]
category = "Infrastructure"

[[apps]]
id = "jellyfin"
name = "Jellyfin"
icon = "tv"
url = "http://localhost:8096"
health_endpoint = "/health"
health_method = "GET"
expected_status = 200
systemd_unit = "jellyfin.service"
widget = "generic"
tags = ["media"]
category = "Media"
```

- [ ] **Step 6: Configure pytest in pyproject.toml**

Add to `pyproject.toml`:
```toml
[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]

[tool.ruff]
target-version = "py314"
line-length = 100

[tool.ruff.lint]
select = ["E", "F", "I", "N", "W"]
```

- [ ] **Step 7: Verify setup**

```bash
cd /home/ravikrishn/Projects/gruvboard
uv run python -c "import fastapi; import psutil; import httpx; print('OK')"
```

Expected: `OK`

- [ ] **Step 8: Commit**

```bash
git add pyproject.toml uv.lock config.toml backend/ tests/
git commit -m "feat: scaffold backend project with uv and dependencies"
```

---

## Task 2: Frontend Project Scaffold

**Files:**
- Create: `frontend/` (entire Vite project)
- Create: `frontend/src/globals.css`
- Create: `frontend/tailwind.config.ts`

- [ ] **Step 1: Install pnpm**

```bash
npm install -g pnpm
```

- [ ] **Step 2: Create Vite React TypeScript project**

```bash
cd /home/ravikrishn/Projects/gruvboard
pnpm create vite frontend --template react-ts
cd frontend
pnpm install
```

- [ ] **Step 3: Install frontend dependencies**

```bash
cd /home/ravikrishn/Projects/gruvboard/frontend
pnpm add lucide-react recharts
pnpm add -D tailwindcss @tailwindcss/vite
```

- [ ] **Step 4: Initialize shadcn/ui**

```bash
cd /home/ravikrishn/Projects/gruvboard/frontend
pnpm dlx shadcn@latest init --defaults --force
```

If prompted, accept defaults. This creates `components.json` and `src/components/ui/` directory, and installs required packages (tailwind-merge, clsx, class-variance-authority).

- [ ] **Step 5: Install shadcn/ui components we need**

```bash
cd /home/ravikrishn/Projects/gruvboard/frontend
pnpm dlx shadcn@latest add card badge button dialog tabs tooltip scroll-area separator sheet input
```

- [ ] **Step 6: Create Gruvbox CSS variables**

Write `frontend/src/globals.css` (replace any existing content):
```css
@import "tailwindcss";
@import "tw-animate-css";

@custom-variant dark (&:is(.dark *));

@font-face {
  font-family: "Inter";
  src: url("https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap");
}

@font-face {
  font-family: "JetBrains Mono";
  src: url("https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600&display=swap");
}

:root {
  /* Gruvbox Dark Palette */
  --bg: #282828;
  --bg-hard: #1d2021;
  --bg1: #3c3836;
  --bg2: #504945;
  --bg3: #665c54;
  --bg4: #7c6f64;

  --fg: #ebdbb2;
  --fg1: #d5c4a1;
  --fg2: #bdae93;
  --fg3: #a89984;

  --red: #fb4934;
  --green: #b8bb26;
  --yellow: #fabd2f;
  --blue: #83a598;
  --aqua: #8ec07c;
  --orange: #fe8019;
  --purple: #d3869b;

  --red-dim: #cc241d;
  --green-dim: #98971a;
  --yellow-dim: #d79921;
  --blue-dim: #458588;
  --aqua-dim: #689d6a;
  --orange-dim: #d65d0e;
  --purple-dim: #b16286;

  /* shadcn/ui CSS variable mapping to Gruvbox */
  --radius: 0.5rem;
  --background: var(--bg);
  --foreground: var(--fg);
  --card: var(--bg1);
  --card-foreground: var(--fg);
  --popover: var(--bg1);
  --popover-foreground: var(--fg);
  --primary: var(--blue);
  --primary-foreground: var(--bg);
  --secondary: var(--bg2);
  --secondary-foreground: var(--fg);
  --muted: var(--bg2);
  --muted-foreground: var(--fg2);
  --accent: var(--bg2);
  --accent-foreground: var(--fg);
  --destructive: var(--red);
  --destructive-foreground: var(--bg);
  --border: var(--bg2);
  --input: var(--bg2);
  --ring: var(--blue);
  --chart-1: var(--blue);
  --chart-2: var(--aqua);
  --chart-3: var(--orange);
  --chart-4: var(--purple);
  --chart-5: var(--yellow);
}

@theme inline {
  --color-background: var(--bg);
  --color-foreground: var(--fg);
  --color-card: var(--bg1);
  --color-card-foreground: var(--fg);
  --color-popover: var(--bg1);
  --color-popover-foreground: var(--fg);
  --color-primary: var(--blue);
  --color-primary-foreground: var(--bg);
  --color-secondary: var(--bg2);
  --color-secondary-foreground: var(--fg);
  --color-muted: var(--bg2);
  --color-muted-foreground: var(--fg2);
  --color-accent: var(--bg2);
  --color-accent-foreground: var(--fg);
  --color-destructive: var(--red);
  --color-destructive-foreground: var(--bg);
  --color-border: var(--bg2);
  --color-input: var(--bg2);
  --color-ring: var(--blue);
  --color-chart-1: var(--blue);
  --color-chart-2: var(--aqua);
  --color-chart-3: var(--orange);
  --color-chart-4: var(--purple);
  --color-chart-5: var(--yellow);
  --radius: 0.5rem;

  /* Gruvbox semantic colors for direct use */
  --color-grv-bg: var(--bg);
  --color-grv-bg-hard: var(--bg-hard);
  --color-grv-bg1: var(--bg1);
  --color-grv-bg2: var(--bg2);
  --color-grv-bg3: var(--bg3);
  --color-grv-bg4: var(--bg4);
  --color-grv-fg: var(--fg);
  --color-grv-fg1: var(--fg1);
  --color-grv-fg2: var(--fg2);
  --color-grv-fg3: var(--fg3);
  --color-grv-red: var(--red);
  --color-grv-green: var(--green);
  --color-grv-yellow: var(--yellow);
  --color-grv-blue: var(--blue);
  --color-grv-aqua: var(--aqua);
  --color-grv-orange: var(--orange);
  --color-grv-purple: var(--purple);
  --color-grv-red-dim: var(--red-dim);
  --color-grv-green-dim: var(--green-dim);
  --color-grv-yellow-dim: var(--yellow-dim);
  --color-grv-blue-dim: var(--blue-dim);
  --color-grv-aqua-dim: var(--aqua-dim);
  --color-grv-orange-dim: var(--orange-dim);
  --color-grv-purple-dim: var(--purple-dim);

  --font-sans: "Inter", ui-sans-serif, system-ui, sans-serif;
  --font-mono: "JetBrains Mono", ui-monospace, monospace;
}

body {
  background-color: var(--bg);
  color: var(--fg);
  font-family: "Inter", system-ui, sans-serif;
}

code, pre, .font-mono {
  font-family: "JetBrains Mono", monospace;
}
```

- [ ] **Step 7: Configure Vite with API proxy and Tailwind**

Write `frontend/vite.config.ts`:
```typescript
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import path from "path";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://127.0.0.1:9500",
        changeOrigin: true,
      },
    },
  },
  build: {
    outDir: "dist",
  },
});
```

- [ ] **Step 8: Add Google Fonts to index.html**

Write `frontend/index.html`:
```html
<!doctype html>
<html lang="en" class="dark">
  <head>
    <meta charset="UTF-8" />
    <link rel="icon" type="image/svg+xml" href="/vite.svg" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <link rel="preconnect" href="https://fonts.googleapis.com" />
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet" />
    <title>GruvBoard</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>
```

- [ ] **Step 9: Verify frontend builds**

```bash
cd /home/ravikrishn/Projects/gruvboard/frontend
pnpm build
```

Expected: Build succeeds, outputs to `frontend/dist/`.

- [ ] **Step 10: Commit**

```bash
git add frontend/ .gitignore
git commit -m "feat: scaffold frontend with Vite, Tailwind, shadcn/ui, Gruvbox theme"
```

---

## Task 3: Config Loader with Pydantic

**Files:**
- Create: `backend/config.py`
- Create: `tests/test_config.py`

- [ ] **Step 1: Write failing tests for config loading**

Create `tests/test_config.py`:
```python
from pathlib import Path
import pytest
from backend.config import load_config, DashboardConfig, AppConfig, GruvBoardConfig


def test_load_config_returns_gruvboard_config(sample_config_path: Path):
    config = load_config(sample_config_path)
    assert isinstance(config, GruvBoardConfig)


def test_load_config_dashboard_fields(sample_config_path: Path):
    config = load_config(sample_config_path)
    assert config.dashboard.title == "TestBoard"
    assert config.dashboard.host == "127.0.0.1"
    assert config.dashboard.port == 9500
    assert config.dashboard.poll_interval_seconds == 30
    assert config.dashboard.metrics_history_days == 7


def test_load_config_apps_parsed(sample_config_path: Path):
    config = load_config(sample_config_path)
    assert len(config.apps) == 2
    assert config.apps[0].id == "test-app"
    assert config.apps[1].id == "ollama"


def test_load_config_app_fields(sample_config_path: Path):
    config = load_config(sample_config_path)
    app = config.apps[0]
    assert app.name == "Test App"
    assert app.icon == "box"
    assert app.url == "http://localhost:8080"
    assert app.health_endpoint == "/health"
    assert app.health_method == "GET"
    assert app.expected_status == 200
    assert app.systemd_unit == "test-app.service"
    assert app.widget == "generic"
    assert app.tags == ["test"]
    assert app.category == "Testing"


def test_load_config_invalid_path_raises():
    with pytest.raises(FileNotFoundError):
        load_config(Path("/nonexistent/config.toml"))


def test_load_config_missing_required_field(tmp_path: Path):
    config = tmp_path / "bad.toml"
    config.write_text("""
[dashboard]
title = "Test"
""")
    with pytest.raises(Exception):
        load_config(config)


def test_get_apps_by_category(sample_config_path: Path):
    config = load_config(sample_config_path)
    by_cat = config.apps_by_category()
    assert "Testing" in by_cat
    assert "AI & ML" in by_cat
    assert len(by_cat["Testing"]) == 1
    assert len(by_cat["AI & ML"]) == 1


def test_get_app_by_id(sample_config_path: Path):
    config = load_config(sample_config_path)
    app = config.get_app("test-app")
    assert app is not None
    assert app.name == "Test App"
    assert config.get_app("nonexistent") is None
```

- [ ] **Step 2: Run tests — verify they fail**

```bash
cd /home/ravikrishn/Projects/gruvboard
uv run pytest tests/test_config.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'backend.config'`

- [ ] **Step 3: Implement config loader**

Create `backend/config.py`:
```python
from __future__ import annotations

import tomllib
from pathlib import Path

from pydantic import BaseModel, Field


class DashboardConfig(BaseModel):
    title: str = "GruvBoard"
    host: str = "127.0.0.1"
    port: int = 9500
    poll_interval_seconds: int = 30
    metrics_history_days: int = 30


class AppConfig(BaseModel):
    id: str
    name: str
    icon: str = "box"
    url: str
    health_endpoint: str = "/"
    health_method: str = "GET"
    expected_status: int = 200
    systemd_unit: str
    widget: str = "generic"
    tags: list[str] = Field(default_factory=list)
    category: str = "Uncategorized"


class GruvBoardConfig(BaseModel):
    dashboard: DashboardConfig
    apps: list[AppConfig] = Field(default_factory=list)

    def apps_by_category(self) -> dict[str, list[AppConfig]]:
        result: dict[str, list[AppConfig]] = {}
        for app in self.apps:
            result.setdefault(app.category, []).append(app)
        return result

    def get_app(self, app_id: str) -> AppConfig | None:
        for app in self.apps:
            if app.id == app_id:
                return app
        return None


def load_config(path: Path) -> GruvBoardConfig:
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")
    with open(path, "rb") as f:
        raw = tomllib.load(f)
    return GruvBoardConfig.model_validate(raw)
```

- [ ] **Step 4: Run tests — verify they pass**

```bash
cd /home/ravikrishn/Projects/gruvboard
uv run pytest tests/test_config.py -v
```

Expected: All 8 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/config.py tests/test_config.py
git commit -m "feat: config loader with Pydantic validation and TOML parsing"
```

---

## Task 4: SQLite Database Layer

**Files:**
- Create: `backend/db.py`
- Create: `tests/test_db.py`

- [ ] **Step 1: Write failing tests for database**

Create `tests/test_db.py`:
```python
from pathlib import Path
import pytest
from backend.db import Database


@pytest.fixture
async def db(sample_db_path: Path) -> Database:
    database = Database(sample_db_path)
    await database.initialize()
    yield database
    await database.close()


async def test_initialize_creates_tables(db: Database):
    tables = await db.fetch_all("SELECT name FROM sqlite_master WHERE type='table'")
    table_names = {row["name"] for row in tables}
    assert "health_checks" in table_names
    assert "system_metrics" in table_names


async def test_insert_health_check(db: Database):
    await db.insert_health_check(
        app_id="test-app",
        status="healthy",
        response_time_ms=42,
        status_code=200,
    )
    rows = await db.fetch_all("SELECT * FROM health_checks WHERE app_id = 'test-app'")
    assert len(rows) == 1
    assert rows[0]["status"] == "healthy"
    assert rows[0]["response_time_ms"] == 42


async def test_get_health_history(db: Database):
    for i in range(5):
        await db.insert_health_check(
            app_id="test-app",
            status="healthy",
            response_time_ms=40 + i,
            status_code=200,
        )
    history = await db.get_health_history("test-app", limit=3)
    assert len(history) == 3
    # Most recent first
    assert history[0]["response_time_ms"] == 44


async def test_insert_system_metrics(db: Database):
    await db.insert_system_metrics(
        cpu_percent=23.5,
        memory_percent=48.2,
        disk_percent=67.0,
        net_sent_bytes=1000,
        net_recv_bytes=2000,
    )
    rows = await db.fetch_all("SELECT * FROM system_metrics")
    assert len(rows) == 1
    assert rows[0]["cpu_percent"] == 23.5


async def test_get_system_metrics_history(db: Database):
    for i in range(3):
        await db.insert_system_metrics(
            cpu_percent=20.0 + i,
            memory_percent=45.0,
            disk_percent=60.0,
            net_sent_bytes=1000 * i,
            net_recv_bytes=2000 * i,
        )
    history = await db.get_system_metrics_history(limit=2)
    assert len(history) == 2


async def test_cleanup_old_records(db: Database):
    await db.insert_health_check(
        app_id="old-app", status="healthy", response_time_ms=10, status_code=200
    )
    # Cleanup with 0 days retention should remove everything
    deleted = await db.cleanup_old_records(retention_days=0)
    assert deleted > 0
    rows = await db.fetch_all("SELECT * FROM health_checks")
    assert len(rows) == 0
```

- [ ] **Step 2: Run tests — verify they fail**

```bash
cd /home/ravikrishn/Projects/gruvboard
uv run pytest tests/test_db.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'backend.db'`

- [ ] **Step 3: Implement database layer**

Create `backend/db.py`:
```python
from __future__ import annotations

from pathlib import Path

import aiosqlite


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS health_checks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    app_id TEXT NOT NULL,
    status TEXT NOT NULL,
    response_time_ms INTEGER,
    status_code INTEGER,
    error_message TEXT,
    checked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_health_checks_app_id ON health_checks(app_id);
CREATE INDEX IF NOT EXISTS idx_health_checks_checked_at ON health_checks(checked_at);

CREATE TABLE IF NOT EXISTS system_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cpu_percent REAL NOT NULL,
    memory_percent REAL NOT NULL,
    disk_percent REAL NOT NULL,
    net_sent_bytes INTEGER NOT NULL DEFAULT 0,
    net_recv_bytes INTEGER NOT NULL DEFAULT 0,
    recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_system_metrics_recorded_at ON system_metrics(recorded_at);
"""


class Database:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self._conn: aiosqlite.Connection | None = None

    async def initialize(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = await aiosqlite.connect(self.db_path)
        self._conn.row_factory = aiosqlite.Row
        await self._conn.executescript(SCHEMA_SQL)
        await self._conn.commit()

    async def close(self) -> None:
        if self._conn:
            await self._conn.close()
            self._conn = None

    @property
    def conn(self) -> aiosqlite.Connection:
        assert self._conn is not None, "Database not initialized"
        return self._conn

    async def fetch_all(self, query: str, params: tuple = ()) -> list[dict]:
        cursor = await self.conn.execute(query, params)
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]

    async def insert_health_check(
        self,
        app_id: str,
        status: str,
        response_time_ms: int | None,
        status_code: int | None,
        error_message: str | None = None,
    ) -> None:
        await self.conn.execute(
            """INSERT INTO health_checks (app_id, status, response_time_ms, status_code, error_message)
               VALUES (?, ?, ?, ?, ?)""",
            (app_id, status, response_time_ms, status_code, error_message),
        )
        await self.conn.commit()

    async def get_health_history(
        self, app_id: str, limit: int = 100
    ) -> list[dict]:
        return await self.fetch_all(
            """SELECT * FROM health_checks
               WHERE app_id = ?
               ORDER BY checked_at DESC
               LIMIT ?""",
            (app_id, limit),
        )

    async def insert_system_metrics(
        self,
        cpu_percent: float,
        memory_percent: float,
        disk_percent: float,
        net_sent_bytes: int,
        net_recv_bytes: int,
    ) -> None:
        await self.conn.execute(
            """INSERT INTO system_metrics (cpu_percent, memory_percent, disk_percent, net_sent_bytes, net_recv_bytes)
               VALUES (?, ?, ?, ?, ?)""",
            (cpu_percent, memory_percent, disk_percent, net_sent_bytes, net_recv_bytes),
        )
        await self.conn.commit()

    async def get_system_metrics_history(self, limit: int = 100) -> list[dict]:
        return await self.fetch_all(
            """SELECT * FROM system_metrics
               ORDER BY recorded_at DESC
               LIMIT ?""",
            (limit,),
        )

    async def cleanup_old_records(self, retention_days: int) -> int:
        total = 0
        for table, col in [("health_checks", "checked_at"), ("system_metrics", "recorded_at")]:
            cursor = await self.conn.execute(
                f"DELETE FROM {table} WHERE {col} < datetime('now', '-{retention_days} days')"
            )
            total += cursor.rowcount
        await self.conn.commit()
        return total
```

- [ ] **Step 4: Run tests — verify they pass**

```bash
cd /home/ravikrishn/Projects/gruvboard
uv run pytest tests/test_db.py -v
```

Expected: All 6 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/db.py tests/test_db.py
git commit -m "feat: SQLite database layer with aiosqlite for health checks and metrics"
```

---

## Task 5: System Metrics Collector

**Files:**
- Create: `backend/models/schemas.py`
- Create: `backend/services/metrics_collector.py`
- Create: `backend/routers/system.py`
- Create: `tests/test_metrics.py`

- [ ] **Step 1: Write failing tests for metrics**

Create `tests/test_metrics.py`:
```python
import pytest
from backend.services.metrics_collector import collect_system_metrics
from backend.models.schemas import SystemMetrics


async def test_collect_system_metrics_returns_model():
    metrics = await collect_system_metrics()
    assert isinstance(metrics, SystemMetrics)


async def test_collect_system_metrics_has_cpu():
    metrics = await collect_system_metrics()
    assert 0.0 <= metrics.cpu_percent <= 100.0


async def test_collect_system_metrics_has_memory():
    metrics = await collect_system_metrics()
    assert 0.0 <= metrics.memory_percent <= 100.0
    assert metrics.memory_total_bytes > 0
    assert metrics.memory_used_bytes >= 0


async def test_collect_system_metrics_has_disk():
    metrics = await collect_system_metrics()
    assert len(metrics.disks) >= 1
    for disk in metrics.disks:
        assert disk.mountpoint
        assert disk.total_bytes > 0


async def test_collect_system_metrics_has_network():
    metrics = await collect_system_metrics()
    assert metrics.net_sent_bytes >= 0
    assert metrics.net_recv_bytes >= 0


async def test_collect_system_metrics_has_uptime():
    metrics = await collect_system_metrics()
    assert metrics.uptime_seconds > 0
```

- [ ] **Step 2: Run tests — verify they fail**

```bash
cd /home/ravikrishn/Projects/gruvboard
uv run pytest tests/test_metrics.py -v
```

Expected: FAIL — modules not found.

- [ ] **Step 3: Implement Pydantic schemas**

Create `backend/models/schemas.py`:
```python
from __future__ import annotations

from pydantic import BaseModel


# --- System Metrics ---

class DiskInfo(BaseModel):
    mountpoint: str
    device: str
    total_bytes: int
    used_bytes: int
    free_bytes: int
    percent: float


class SystemMetrics(BaseModel):
    cpu_percent: float
    cpu_count: int
    memory_percent: float
    memory_total_bytes: int
    memory_used_bytes: int
    memory_available_bytes: int
    disks: list[DiskInfo]
    net_sent_bytes: int
    net_recv_bytes: int
    uptime_seconds: float
    load_avg: tuple[float, float, float]


# --- App Health ---

class HealthStatus(BaseModel):
    app_id: str
    status: str  # "healthy", "degraded", "unhealthy", "unknown"
    response_time_ms: int | None = None
    status_code: int | None = None
    error_message: str | None = None
    checked_at: str | None = None


class SystemdUnitStatus(BaseModel):
    unit: str
    active_state: str  # "active", "inactive", "failed", "activating", "deactivating"
    sub_state: str  # "running", "dead", "failed", etc.
    load_state: str  # "loaded", "not-found", "masked"
    memory_bytes: int | None = None
    cpu_usage_ns: int | None = None
    active_enter_timestamp: int | None = None


class AppStatus(BaseModel):
    app_id: str
    name: str
    icon: str
    url: str
    category: str
    tags: list[str]
    widget: str
    health: HealthStatus
    systemd: SystemdUnitStatus | None = None


class HealthRecord(BaseModel):
    app_id: str
    status: str
    response_time_ms: int | None = None
    status_code: int | None = None
    error_message: str | None = None
    checked_at: str


# --- Config response ---

class AppConfigResponse(BaseModel):
    id: str
    name: str
    icon: str
    url: str
    category: str
    tags: list[str]
    widget: str
    systemd_unit: str


class DashboardConfigResponse(BaseModel):
    title: str
    apps: list[AppConfigResponse]
    categories: list[str]


# --- Service actions ---

class ServiceActionResponse(BaseModel):
    unit: str
    action: str
    success: bool
    message: str


# --- SSE Events ---

class SSEHealthUpdate(BaseModel):
    app_id: str
    status: str
    response_time_ms: int | None = None
    previous_status: str | None = None


class SSEMetricsUpdate(BaseModel):
    cpu_percent: float
    memory_percent: float
    disk_percent: float
    net_sent_bytes: int
    net_recv_bytes: int


class SSEServiceStateChange(BaseModel):
    unit: str
    active_state: str
    sub_state: str


class SSEAlert(BaseModel):
    level: str  # "warning", "critical"
    message: str
    app_id: str | None = None
```

- [ ] **Step 4: Implement metrics collector**

Create `backend/services/metrics_collector.py`:
```python
from __future__ import annotations

import asyncio
import time

import psutil

from backend.models.schemas import DiskInfo, SystemMetrics


async def collect_system_metrics() -> SystemMetrics:
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, _collect_sync)


def _collect_sync() -> SystemMetrics:
    cpu_percent = psutil.cpu_percent(interval=0.1)
    cpu_count = psutil.cpu_count() or 1
    mem = psutil.virtual_memory()
    net = psutil.net_io_counters()
    boot_time = psutil.boot_time()
    load_avg = psutil.getloadavg()

    disks: list[DiskInfo] = []
    for partition in psutil.disk_partitions(all=False):
        try:
            usage = psutil.disk_usage(partition.mountpoint)
            disks.append(
                DiskInfo(
                    mountpoint=partition.mountpoint,
                    device=partition.device,
                    total_bytes=usage.total,
                    used_bytes=usage.used,
                    free_bytes=usage.free,
                    percent=usage.percent,
                )
            )
        except PermissionError:
            continue

    return SystemMetrics(
        cpu_percent=cpu_percent,
        cpu_count=cpu_count,
        memory_percent=mem.percent,
        memory_total_bytes=mem.total,
        memory_used_bytes=mem.used,
        memory_available_bytes=mem.available,
        disks=disks,
        net_sent_bytes=net.bytes_sent,
        net_recv_bytes=net.bytes_recv,
        uptime_seconds=time.time() - boot_time,
        load_avg=load_avg,
    )
```

- [ ] **Step 5: Implement system router**

Create `backend/routers/system.py`:
```python
from fastapi import APIRouter

from backend.models.schemas import SystemMetrics
from backend.services.metrics_collector import collect_system_metrics

router = APIRouter(prefix="/api/system", tags=["system"])


@router.get("", response_model=SystemMetrics)
async def get_system_metrics():
    return await collect_system_metrics()
```

- [ ] **Step 6: Run tests — verify they pass**

```bash
cd /home/ravikrishn/Projects/gruvboard
uv run pytest tests/test_metrics.py -v
```

Expected: All 6 tests PASS.

- [ ] **Step 7: Commit**

```bash
git add backend/models/schemas.py backend/services/metrics_collector.py backend/routers/system.py tests/test_metrics.py
git commit -m "feat: system metrics collector with psutil and /api/system endpoint"
```

---

## Task 6: systemd D-Bus Monitor

**Files:**
- Create: `backend/services/systemd_monitor.py`

Note: D-Bus tests require a running system bus, so we test this via integration only. The module is designed to gracefully degrade if D-Bus is unavailable.

- [ ] **Step 1: Implement systemd monitor**

Create `backend/services/systemd_monitor.py`:
```python
from __future__ import annotations

import asyncio
import logging
from typing import Callable

from backend.models.schemas import SystemdUnitStatus

logger = logging.getLogger(__name__)

# Type alias for state change callback
StateChangeCallback = Callable[[str, str, str], None]


class SystemdMonitor:
    def __init__(self):
        self._bus = None
        self._manager = None
        self._unit_paths: dict[str, str] = {}
        self._callbacks: list[StateChangeCallback] = []
        self._available = False

    @property
    def available(self) -> bool:
        return self._available

    async def connect(self) -> None:
        try:
            from dbus_next.aio import MessageBus
            from dbus_next import BusType

            self._bus = await MessageBus(bus_type=BusType.SYSTEM).connect()
            introspection = await self._bus.introspect(
                "org.freedesktop.systemd1", "/org/freedesktop/systemd1"
            )
            proxy = self._bus.get_proxy_object(
                "org.freedesktop.systemd1",
                "/org/freedesktop/systemd1",
                introspection,
            )
            self._manager = proxy.get_interface("org.freedesktop.systemd1.Manager")
            self._available = True
            logger.info("Connected to systemd D-Bus")
        except Exception as e:
            logger.warning("Could not connect to systemd D-Bus: %s", e)
            self._available = False

    async def disconnect(self) -> None:
        if self._bus:
            self._bus.disconnect()
            self._bus = None
            self._manager = None
            self._available = False

    def on_state_change(self, callback: StateChangeCallback) -> None:
        self._callbacks.append(callback)

    async def get_unit_path(self, unit_name: str) -> str | None:
        if not self._available or not self._manager:
            return None
        if unit_name in self._unit_paths:
            return self._unit_paths[unit_name]
        try:
            path = await self._manager.call_load_unit(unit_name)
            self._unit_paths[unit_name] = path
            return path
        except Exception as e:
            logger.warning("Could not load unit %s: %s", unit_name, e)
            return None

    async def get_unit_status(self, unit_name: str) -> SystemdUnitStatus:
        if not self._available or not self._bus:
            return SystemdUnitStatus(
                unit=unit_name,
                active_state="unknown",
                sub_state="unknown",
                load_state="unknown",
            )

        try:
            unit_path = await self.get_unit_path(unit_name)
            if not unit_path:
                return SystemdUnitStatus(
                    unit=unit_name,
                    active_state="unknown",
                    sub_state="unknown",
                    load_state="not-found",
                )

            introspection = await self._bus.introspect(
                "org.freedesktop.systemd1", unit_path
            )
            proxy = self._bus.get_proxy_object(
                "org.freedesktop.systemd1", unit_path, introspection
            )
            unit_iface = proxy.get_interface("org.freedesktop.systemd1.Unit")
            service_iface = proxy.get_interface("org.freedesktop.systemd1.Service")

            active_state = await unit_iface.get_active_state()
            sub_state = await unit_iface.get_sub_state()
            load_state = await unit_iface.get_load_state()
            active_enter_ts = await unit_iface.get_active_enter_timestamp()

            memory_bytes = None
            cpu_usage_ns = None
            try:
                memory_bytes = await service_iface.get_memory_current()
                if memory_bytes == 2**64 - 1:  # systemd returns max uint64 when N/A
                    memory_bytes = None
            except Exception:
                pass
            try:
                cpu_usage_ns = await service_iface.get_cpu_usage_n_sec()
                if cpu_usage_ns == 2**64 - 1:
                    cpu_usage_ns = None
            except Exception:
                pass

            return SystemdUnitStatus(
                unit=unit_name,
                active_state=active_state,
                sub_state=sub_state,
                load_state=load_state,
                memory_bytes=memory_bytes,
                cpu_usage_ns=cpu_usage_ns,
                active_enter_timestamp=active_enter_ts,
            )
        except Exception as e:
            logger.warning("Error getting status for %s: %s", unit_name, e)
            return SystemdUnitStatus(
                unit=unit_name,
                active_state="unknown",
                sub_state="unknown",
                load_state="error",
            )

    async def start_unit(self, unit_name: str) -> bool:
        if not self._available or not self._manager:
            return False
        try:
            await self._manager.call_start_unit(unit_name, "replace")
            return True
        except Exception as e:
            logger.error("Failed to start %s: %s", unit_name, e)
            return False

    async def stop_unit(self, unit_name: str) -> bool:
        if not self._available or not self._manager:
            return False
        try:
            await self._manager.call_stop_unit(unit_name, "replace")
            return True
        except Exception as e:
            logger.error("Failed to stop %s: %s", unit_name, e)
            return False

    async def restart_unit(self, unit_name: str) -> bool:
        if not self._available or not self._manager:
            return False
        try:
            await self._manager.call_restart_unit(unit_name, "replace")
            return True
        except Exception as e:
            logger.error("Failed to restart %s: %s", unit_name, e)
            return False

    async def subscribe_unit_changes(self, unit_names: list[str]) -> None:
        """Subscribe to PropertiesChanged signals for the given units."""
        if not self._available or not self._bus:
            return
        try:
            await self._manager.call_subscribe()
        except Exception as e:
            logger.warning("Could not subscribe to systemd signals: %s", e)
            return

        for unit_name in unit_names:
            unit_path = await self.get_unit_path(unit_name)
            if not unit_path:
                continue
            try:
                introspection = await self._bus.introspect(
                    "org.freedesktop.systemd1", unit_path
                )
                proxy = self._bus.get_proxy_object(
                    "org.freedesktop.systemd1", unit_path, introspection
                )
                props_iface = proxy.get_interface(
                    "org.freedesktop.DBus.Properties"
                )

                def _make_handler(name: str):
                    def handler(iface_name, changed, invalidated):
                        if "ActiveState" in changed or "SubState" in changed:
                            active = changed.get("ActiveState", {}).get("value", "unknown")
                            sub = changed.get("SubState", {}).get("value", "unknown")
                            for cb in self._callbacks:
                                cb(name, active, sub)
                    return handler

                props_iface.on_properties_changed(_make_handler(unit_name))
                logger.info("Subscribed to changes for %s", unit_name)
            except Exception as e:
                logger.warning("Could not subscribe to %s: %s", unit_name, e)
```

- [ ] **Step 2: Verify it imports cleanly**

```bash
cd /home/ravikrishn/Projects/gruvboard
uv run python -c "from backend.services.systemd_monitor import SystemdMonitor; print('OK')"
```

Expected: `OK`

- [ ] **Step 3: Commit**

```bash
git add backend/services/systemd_monitor.py
git commit -m "feat: systemd D-Bus monitor for unit status and control"
```

---

## Task 7: Health Checker

**Files:**
- Create: `backend/services/health_checker.py`
- Create: `tests/test_health_checker.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_health_checker.py`:
```python
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from backend.services.health_checker import check_app_health, determine_health_status
from backend.config import AppConfig


@pytest.fixture
def app_config() -> AppConfig:
    return AppConfig(
        id="test",
        name="Test",
        url="http://localhost:8080",
        health_endpoint="/health",
        health_method="GET",
        expected_status=200,
        systemd_unit="test.service",
    )


def test_determine_health_status_healthy():
    status = determine_health_status(status_code=200, expected_status=200, response_time_ms=100)
    assert status == "healthy"


def test_determine_health_status_degraded():
    status = determine_health_status(status_code=200, expected_status=200, response_time_ms=3000)
    assert status == "degraded"


def test_determine_health_status_unhealthy_wrong_status():
    status = determine_health_status(status_code=500, expected_status=200, response_time_ms=100)
    assert status == "unhealthy"


def test_determine_health_status_unhealthy_timeout():
    status = determine_health_status(status_code=200, expected_status=200, response_time_ms=6000)
    assert status == "unhealthy"


async def test_check_app_health_success(app_config: AppConfig):
    mock_response = MagicMock()
    mock_response.status_code = 200

    mock_client = AsyncMock()
    mock_client.request = AsyncMock(return_value=mock_response)

    result = await check_app_health(app_config, mock_client)
    assert result.status in ("healthy", "degraded")
    assert result.status_code == 200
    assert result.app_id == "test"


async def test_check_app_health_failure(app_config: AppConfig):
    mock_client = AsyncMock()
    mock_client.request = AsyncMock(side_effect=Exception("Connection refused"))

    result = await check_app_health(app_config, mock_client)
    assert result.status == "unhealthy"
    assert result.error_message is not None
    assert "Connection refused" in result.error_message
```

- [ ] **Step 2: Run tests — verify they fail**

```bash
cd /home/ravikrishn/Projects/gruvboard
uv run pytest tests/test_health_checker.py -v
```

Expected: FAIL — module not found.

- [ ] **Step 3: Implement health checker**

Create `backend/services/health_checker.py`:
```python
from __future__ import annotations

import logging
import time
from datetime import datetime, timezone

import httpx

from backend.config import AppConfig
from backend.models.schemas import HealthStatus

logger = logging.getLogger(__name__)

DEGRADED_THRESHOLD_MS = 2000
UNHEALTHY_THRESHOLD_MS = 5000


def determine_health_status(
    status_code: int, expected_status: int, response_time_ms: int
) -> str:
    if status_code != expected_status:
        return "unhealthy"
    if response_time_ms >= UNHEALTHY_THRESHOLD_MS:
        return "unhealthy"
    if response_time_ms >= DEGRADED_THRESHOLD_MS:
        return "degraded"
    return "healthy"


async def check_app_health(
    app: AppConfig, client: httpx.AsyncClient
) -> HealthStatus:
    now = datetime.now(timezone.utc).isoformat()
    try:
        start = time.monotonic()
        response = await client.request(
            method=app.health_method,
            url=f"{app.url}{app.health_endpoint}",
            timeout=10.0,
        )
        elapsed_ms = int((time.monotonic() - start) * 1000)

        status = determine_health_status(
            status_code=response.status_code,
            expected_status=app.expected_status,
            response_time_ms=elapsed_ms,
        )

        return HealthStatus(
            app_id=app.id,
            status=status,
            response_time_ms=elapsed_ms,
            status_code=response.status_code,
            checked_at=now,
        )
    except Exception as e:
        logger.warning("Health check failed for %s: %s", app.id, e)
        return HealthStatus(
            app_id=app.id,
            status="unhealthy",
            error_message=str(e),
            checked_at=now,
        )
```

- [ ] **Step 4: Run tests — verify they pass**

```bash
cd /home/ravikrishn/Projects/gruvboard
uv run pytest tests/test_health_checker.py -v
```

Expected: All 6 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/services/health_checker.py tests/test_health_checker.py
git commit -m "feat: async health checker with httpx for per-app health monitoring"
```

---

## Task 8: SSE Streaming + Events Router

**Files:**
- Create: `backend/utils/sse.py`
- Create: `backend/routers/events.py`

- [ ] **Step 1: Implement SSE event manager**

Create `backend/utils/__init__.py`:
```python
```

Create `backend/utils/sse.py`:
```python
from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

logger = logging.getLogger(__name__)


class EventBus:
    """Simple pub/sub event bus for SSE streaming."""

    def __init__(self):
        self._subscribers: list[asyncio.Queue[dict[str, Any]]] = []

    def subscribe(self) -> asyncio.Queue[dict[str, Any]]:
        queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=100)
        self._subscribers.append(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue[dict[str, Any]]) -> None:
        self._subscribers = [q for q in self._subscribers if q is not queue]

    async def publish(self, event_type: str, data: Any) -> None:
        if hasattr(data, "model_dump"):
            payload = data.model_dump()
        elif isinstance(data, dict):
            payload = data
        else:
            payload = {"value": data}

        message = {"event": event_type, "data": json.dumps(payload)}
        dead_queues = []
        for queue in self._subscribers:
            try:
                queue.put_nowait(message)
            except asyncio.QueueFull:
                dead_queues.append(queue)
                logger.warning("Dropping slow SSE subscriber")
        for q in dead_queues:
            self.unsubscribe(q)

    @property
    def subscriber_count(self) -> int:
        return len(self._subscribers)
```

- [ ] **Step 2: Implement events router**

Create `backend/routers/events.py`:
```python
from __future__ import annotations

import asyncio
from typing import AsyncGenerator

from fastapi import APIRouter, Request
from sse_starlette.sse import EventSourceResponse

from backend.utils.sse import EventBus

router = APIRouter(tags=["events"])


def create_events_router(event_bus: EventBus) -> APIRouter:
    events_router = APIRouter(tags=["events"])

    @events_router.get("/api/events")
    async def event_stream(request: Request) -> EventSourceResponse:
        async def generate() -> AsyncGenerator[dict, None]:
            queue = event_bus.subscribe()
            try:
                while True:
                    if await request.is_disconnected():
                        break
                    try:
                        message = await asyncio.wait_for(queue.get(), timeout=30.0)
                        yield message
                    except asyncio.TimeoutError:
                        # Send keepalive comment
                        yield {"comment": "keepalive"}
            finally:
                event_bus.unsubscribe(queue)

        return EventSourceResponse(generate())

    return events_router
```

- [ ] **Step 3: Verify imports**

```bash
cd /home/ravikrishn/Projects/gruvboard
uv run python -c "from backend.utils.sse import EventBus; from backend.routers.events import create_events_router; print('OK')"
```

Expected: `OK`

- [ ] **Step 4: Commit**

```bash
git add backend/utils/ backend/routers/events.py
git commit -m "feat: SSE event bus and /api/events streaming endpoint"
```

---

## Task 9: REST API Assembly + FastAPI App

**Files:**
- Create: `backend/routers/apps.py`
- Create: `backend/routers/services.py`
- Create: `backend/services/app_apis/ollama.py`
- Create: `backend/services/app_apis/caddy.py`
- Create: `backend/main.py`
- Create: `tests/test_routers.py`

- [ ] **Step 1: Implement apps router**

Create `backend/routers/apps.py`:
```python
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from backend.config import GruvBoardConfig
from backend.db import Database
from backend.models.schemas import (
    AppConfigResponse,
    AppStatus,
    DashboardConfigResponse,
    HealthRecord,
    HealthStatus,
)
from backend.services.health_checker import check_app_health
from backend.services.systemd_monitor import SystemdMonitor

import httpx


def create_apps_router(
    config: GruvBoardConfig,
    db: Database,
    systemd: SystemdMonitor,
    health_cache: dict[str, HealthStatus],
    http_client: httpx.AsyncClient,
) -> APIRouter:
    router = APIRouter(prefix="/api", tags=["apps"])

    @router.get("/config", response_model=DashboardConfigResponse)
    async def get_config():
        categories = sorted(set(app.category for app in config.apps))
        return DashboardConfigResponse(
            title=config.dashboard.title,
            apps=[
                AppConfigResponse(
                    id=app.id,
                    name=app.name,
                    icon=app.icon,
                    url=app.url,
                    category=app.category,
                    tags=app.tags,
                    widget=app.widget,
                    systemd_unit=app.systemd_unit,
                )
                for app in config.apps
            ],
            categories=categories,
        )

    @router.get("/apps", response_model=list[AppStatus])
    async def get_all_apps():
        results = []
        for app in config.apps:
            health = health_cache.get(
                app.id,
                HealthStatus(app_id=app.id, status="unknown"),
            )
            systemd_status = await systemd.get_unit_status(app.systemd_unit)
            results.append(
                AppStatus(
                    app_id=app.id,
                    name=app.name,
                    icon=app.icon,
                    url=app.url,
                    category=app.category,
                    tags=app.tags,
                    widget=app.widget,
                    health=health,
                    systemd=systemd_status,
                )
            )
        return results

    @router.get("/apps/{app_id}", response_model=AppStatus)
    async def get_app(app_id: str):
        app = config.get_app(app_id)
        if not app:
            raise HTTPException(status_code=404, detail=f"App '{app_id}' not found")
        health = health_cache.get(
            app_id,
            HealthStatus(app_id=app_id, status="unknown"),
        )
        systemd_status = await systemd.get_unit_status(app.systemd_unit)
        return AppStatus(
            app_id=app.id,
            name=app.name,
            icon=app.icon,
            url=app.url,
            category=app.category,
            tags=app.tags,
            widget=app.widget,
            health=health,
            systemd=systemd_status,
        )

    @router.get("/apps/{app_id}/history", response_model=list[HealthRecord])
    async def get_app_history(app_id: str, limit: int = 100):
        app = config.get_app(app_id)
        if not app:
            raise HTTPException(status_code=404, detail=f"App '{app_id}' not found")
        rows = await db.get_health_history(app_id, limit=limit)
        return [
            HealthRecord(
                app_id=row["app_id"],
                status=row["status"],
                response_time_ms=row["response_time_ms"],
                status_code=row["status_code"],
                error_message=row.get("error_message"),
                checked_at=row["checked_at"],
            )
            for row in rows
        ]

    @router.get("/apps/{app_id}/metrics")
    async def get_app_metrics(app_id: str):
        """Proxy app-specific metrics from the app's own API."""
        app = config.get_app(app_id)
        if not app:
            raise HTTPException(status_code=404, detail=f"App '{app_id}' not found")

        if app.widget == "ollama":
            from backend.services.app_apis.ollama import get_ollama_metrics
            return await get_ollama_metrics(app.url, http_client)
        elif app.widget == "caddy":
            from backend.services.app_apis.caddy import get_caddy_metrics
            return await get_caddy_metrics(app.url, http_client)
        else:
            return {"message": "No custom metrics available for this app"}

    return router
```

- [ ] **Step 2: Implement services router**

Create `backend/routers/services.py`:
```python
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from backend.config import GruvBoardConfig
from backend.models.schemas import ServiceActionResponse
from backend.services.systemd_monitor import SystemdMonitor


def create_services_router(
    config: GruvBoardConfig, systemd: SystemdMonitor
) -> APIRouter:
    router = APIRouter(prefix="/api/services", tags=["services"])

    def _validate_unit(unit: str) -> None:
        """Only allow controlling units that are in our config."""
        allowed = {app.systemd_unit for app in config.apps}
        if unit not in allowed:
            raise HTTPException(
                status_code=403,
                detail=f"Unit '{unit}' is not managed by GruvBoard",
            )

    @router.post("/{unit}/start", response_model=ServiceActionResponse)
    async def start_service(unit: str):
        _validate_unit(unit)
        success = await systemd.start_unit(unit)
        return ServiceActionResponse(
            unit=unit,
            action="start",
            success=success,
            message="Started" if success else "Failed to start",
        )

    @router.post("/{unit}/stop", response_model=ServiceActionResponse)
    async def stop_service(unit: str):
        _validate_unit(unit)
        success = await systemd.stop_unit(unit)
        return ServiceActionResponse(
            unit=unit,
            action="stop",
            success=success,
            message="Stopped" if success else "Failed to stop",
        )

    @router.post("/{unit}/restart", response_model=ServiceActionResponse)
    async def restart_service(unit: str):
        _validate_unit(unit)
        success = await systemd.restart_unit(unit)
        return ServiceActionResponse(
            unit=unit,
            action="restart",
            success=success,
            message="Restarted" if success else "Failed to restart",
        )

    return router
```

- [ ] **Step 3: Implement Ollama API adapter**

Create `backend/services/app_apis/ollama.py`:
```python
from __future__ import annotations

import logging

import httpx

logger = logging.getLogger(__name__)


async def get_ollama_metrics(base_url: str, client: httpx.AsyncClient) -> dict:
    result: dict = {"models": [], "running": [], "version": None}
    try:
        version_resp = await client.get(f"{base_url}/api/version", timeout=5.0)
        if version_resp.status_code == 200:
            result["version"] = version_resp.json().get("version")
    except Exception as e:
        logger.warning("Failed to get Ollama version: %s", e)

    try:
        tags_resp = await client.get(f"{base_url}/api/tags", timeout=5.0)
        if tags_resp.status_code == 200:
            result["models"] = tags_resp.json().get("models", [])
    except Exception as e:
        logger.warning("Failed to get Ollama models: %s", e)

    try:
        ps_resp = await client.get(f"{base_url}/api/ps", timeout=5.0)
        if ps_resp.status_code == 200:
            result["running"] = ps_resp.json().get("models", [])
    except Exception as e:
        logger.warning("Failed to get Ollama running models: %s", e)

    return result
```

- [ ] **Step 4: Implement Caddy API adapter**

Create `backend/services/app_apis/caddy.py`:
```python
from __future__ import annotations

import logging

import httpx

logger = logging.getLogger(__name__)


async def get_caddy_metrics(base_url: str, client: httpx.AsyncClient) -> dict:
    result: dict = {"config": None, "upstreams": []}
    try:
        config_resp = await client.get(f"{base_url}/config/", timeout=5.0)
        if config_resp.status_code == 200:
            result["config"] = config_resp.json()
    except Exception as e:
        logger.warning("Failed to get Caddy config: %s", e)

    try:
        upstream_resp = await client.get(
            f"{base_url}/reverse_proxy/upstreams", timeout=5.0
        )
        if upstream_resp.status_code == 200:
            result["upstreams"] = upstream_resp.json()
    except Exception as e:
        logger.warning("Failed to get Caddy upstreams: %s", e)

    return result
```

- [ ] **Step 5: Implement FastAPI main app with lifespan**

Create `backend/main.py`:
```python
from __future__ import annotations

import asyncio
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from backend.config import GruvBoardConfig, load_config
from backend.db import Database
from backend.models.schemas import HealthStatus, SSEHealthUpdate, SSEMetricsUpdate
from backend.routers.apps import create_apps_router
from backend.routers.events import create_events_router
from backend.routers.services import create_services_router
from backend.routers.system import router as system_router
from backend.services.health_checker import check_app_health
from backend.services.metrics_collector import collect_system_metrics
from backend.services.systemd_monitor import SystemdMonitor
from backend.utils.sse import EventBus

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def _resolve_config_path() -> Path:
    env_path = os.environ.get("GRUVBOARD_CONFIG")
    if env_path:
        return Path(env_path)
    return Path(__file__).parent.parent / "config.toml"


def _resolve_db_path(config: GruvBoardConfig) -> Path:
    return Path(__file__).parent.parent / "data" / "gruvboard.db"


@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- Startup ---
    config_path = _resolve_config_path()
    logger.info("Loading config from %s", config_path)
    config = load_config(config_path)

    db = Database(_resolve_db_path(config))
    await db.initialize()

    systemd = SystemdMonitor()
    await systemd.connect()

    event_bus = EventBus()
    http_client = httpx.AsyncClient()
    health_cache: dict[str, HealthStatus] = {}

    # Register routers
    app.include_router(system_router)
    app.include_router(create_apps_router(config, db, systemd, health_cache, http_client))
    app.include_router(create_services_router(config, systemd))
    app.include_router(create_events_router(event_bus))

    # Background tasks
    async def health_check_loop():
        while True:
            for app_config in config.apps:
                try:
                    result = await check_app_health(app_config, http_client)
                    previous = health_cache.get(app_config.id)
                    health_cache[app_config.id] = result

                    await db.insert_health_check(
                        app_id=result.app_id,
                        status=result.status,
                        response_time_ms=result.response_time_ms,
                        status_code=result.status_code,
                        error_message=result.error_message,
                    )

                    if previous and previous.status != result.status:
                        await event_bus.publish(
                            "health_update",
                            SSEHealthUpdate(
                                app_id=result.app_id,
                                status=result.status,
                                response_time_ms=result.response_time_ms,
                                previous_status=previous.status,
                            ),
                        )
                except Exception as e:
                    logger.error("Health check error for %s: %s", app_config.id, e)
            await asyncio.sleep(config.dashboard.poll_interval_seconds)

    async def metrics_push_loop():
        while True:
            try:
                metrics = await collect_system_metrics()
                disk_percent = max((d.percent for d in metrics.disks), default=0.0)
                await event_bus.publish(
                    "metrics_update",
                    SSEMetricsUpdate(
                        cpu_percent=metrics.cpu_percent,
                        memory_percent=metrics.memory_percent,
                        disk_percent=disk_percent,
                        net_sent_bytes=metrics.net_sent_bytes,
                        net_recv_bytes=metrics.net_recv_bytes,
                    ),
                )

                await db.insert_system_metrics(
                    cpu_percent=metrics.cpu_percent,
                    memory_percent=metrics.memory_percent,
                    disk_percent=disk_percent,
                    net_sent_bytes=metrics.net_sent_bytes,
                    net_recv_bytes=metrics.net_recv_bytes,
                )
            except Exception as e:
                logger.error("Metrics collection error: %s", e)
            await asyncio.sleep(5)

    async def cleanup_loop():
        while True:
            try:
                deleted = await db.cleanup_old_records(config.dashboard.metrics_history_days)
                if deleted > 0:
                    logger.info("Cleaned up %d old records", deleted)
            except Exception as e:
                logger.error("Cleanup error: %s", e)
            await asyncio.sleep(3600)  # hourly

    # Subscribe to systemd state changes
    def on_state_change(unit: str, active: str, sub: str):
        from backend.models.schemas import SSEServiceStateChange
        asyncio.create_task(
            event_bus.publish(
                "service_state_change",
                SSEServiceStateChange(unit=unit, active_state=active, sub_state=sub),
            )
        )

    systemd.on_state_change(on_state_change)
    unit_names = [app.systemd_unit for app in config.apps]
    await systemd.subscribe_unit_changes(unit_names)

    tasks = [
        asyncio.create_task(health_check_loop()),
        asyncio.create_task(metrics_push_loop()),
        asyncio.create_task(cleanup_loop()),
    ]

    logger.info("GruvBoard started — monitoring %d apps", len(config.apps))

    yield

    # --- Shutdown ---
    for task in tasks:
        task.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)
    await http_client.aclose()
    await systemd.disconnect()
    await db.close()
    logger.info("GruvBoard shut down")


app = FastAPI(title="GruvBoard", lifespan=lifespan)

# Mount static files (built frontend) if the directory exists
static_dir = Path(__file__).parent / "static"
if static_dir.exists():
    app.mount("/", StaticFiles(directory=str(static_dir), html=True), name="static")
```

- [ ] **Step 6: Write API integration tests**

Create `tests/test_routers.py`:
```python
from pathlib import Path
import pytest
from unittest.mock import AsyncMock, MagicMock
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.config import load_config
from backend.db import Database
from backend.models.schemas import HealthStatus, SystemdUnitStatus
from backend.routers.apps import create_apps_router
from backend.routers.services import create_services_router
from backend.routers.system import router as system_router
from backend.services.systemd_monitor import SystemdMonitor

import httpx


@pytest.fixture
def mock_systemd() -> SystemdMonitor:
    monitor = SystemdMonitor()
    monitor._available = False
    return monitor


@pytest.fixture
async def test_db(sample_db_path: Path) -> Database:
    db = Database(sample_db_path)
    await db.initialize()
    yield db
    await db.close()


@pytest.fixture
def test_app(sample_config_path: Path, test_db: Database, mock_systemd: SystemdMonitor) -> FastAPI:
    config = load_config(sample_config_path)
    health_cache: dict[str, HealthStatus] = {
        "test-app": HealthStatus(app_id="test-app", status="healthy", response_time_ms=42, status_code=200),
    }
    http_client = httpx.AsyncClient()

    app = FastAPI()
    app.include_router(system_router)
    app.include_router(create_apps_router(config, test_db, mock_systemd, health_cache, http_client))
    app.include_router(create_services_router(config, mock_systemd))
    return app


@pytest.fixture
def client(test_app: FastAPI) -> TestClient:
    return TestClient(test_app)


def test_get_config(client: TestClient):
    resp = client.get("/api/config")
    assert resp.status_code == 200
    data = resp.json()
    assert data["title"] == "TestBoard"
    assert len(data["apps"]) == 2
    assert "AI & ML" in data["categories"]


def test_get_all_apps(client: TestClient):
    resp = client.get("/api/apps")
    assert resp.status_code == 200
    apps = resp.json()
    assert len(apps) == 2
    test_app = next(a for a in apps if a["app_id"] == "test-app")
    assert test_app["health"]["status"] == "healthy"


def test_get_single_app(client: TestClient):
    resp = client.get("/api/apps/test-app")
    assert resp.status_code == 200
    assert resp.json()["name"] == "Test App"


def test_get_nonexistent_app(client: TestClient):
    resp = client.get("/api/apps/no-such-app")
    assert resp.status_code == 404


def test_get_system_metrics(client: TestClient):
    resp = client.get("/api/system")
    assert resp.status_code == 200
    data = resp.json()
    assert "cpu_percent" in data
    assert "memory_percent" in data


def test_service_action_forbidden_unit(client: TestClient):
    resp = client.post("/api/services/not-allowed.service/restart")
    assert resp.status_code == 403
```

- [ ] **Step 7: Run tests — verify they pass**

```bash
cd /home/ravikrishn/Projects/gruvboard
uv run pytest tests/test_routers.py -v
```

Expected: All 6 tests PASS.

- [ ] **Step 8: Commit**

```bash
git add backend/main.py backend/routers/apps.py backend/routers/services.py backend/services/app_apis/ollama.py backend/services/app_apis/caddy.py tests/test_routers.py
git commit -m "feat: REST API routers, app adapters, and FastAPI app with lifespan"
```

---

## Task 10: Frontend Types + API Client + SSE Hook

**Files:**
- Create: `frontend/src/types/app.ts`
- Create: `frontend/src/types/system.ts`
- Create: `frontend/src/types/events.ts`
- Create: `frontend/src/lib/api.ts`
- Create: `frontend/src/lib/sse.ts`
- Create: `frontend/src/lib/utils.ts`

- [ ] **Step 1: Create TypeScript types matching Pydantic models**

Create `frontend/src/types/app.ts`:
```typescript
export interface AppConfig {
  id: string;
  name: string;
  icon: string;
  url: string;
  category: string;
  tags: string[];
  widget: string;
  systemd_unit: string;
}

export interface DashboardConfig {
  title: string;
  apps: AppConfig[];
  categories: string[];
}

export interface HealthStatus {
  app_id: string;
  status: "healthy" | "degraded" | "unhealthy" | "unknown";
  response_time_ms: number | null;
  status_code: number | null;
  error_message: string | null;
  checked_at: string | null;
}

export interface SystemdUnitStatus {
  unit: string;
  active_state: string;
  sub_state: string;
  load_state: string;
  memory_bytes: number | null;
  cpu_usage_ns: number | null;
  active_enter_timestamp: number | null;
}

export interface AppStatus {
  app_id: string;
  name: string;
  icon: string;
  url: string;
  category: string;
  tags: string[];
  widget: string;
  health: HealthStatus;
  systemd: SystemdUnitStatus | null;
}

export interface HealthRecord {
  app_id: string;
  status: string;
  response_time_ms: number | null;
  status_code: number | null;
  error_message: string | null;
  checked_at: string;
}

export interface ServiceActionResponse {
  unit: string;
  action: string;
  success: boolean;
  message: string;
}
```

Create `frontend/src/types/system.ts`:
```typescript
export interface DiskInfo {
  mountpoint: string;
  device: string;
  total_bytes: number;
  used_bytes: number;
  free_bytes: number;
  percent: number;
}

export interface SystemMetrics {
  cpu_percent: number;
  cpu_count: number;
  memory_percent: number;
  memory_total_bytes: number;
  memory_used_bytes: number;
  memory_available_bytes: number;
  disks: DiskInfo[];
  net_sent_bytes: number;
  net_recv_bytes: number;
  uptime_seconds: number;
  load_avg: [number, number, number];
}
```

Create `frontend/src/types/events.ts`:
```typescript
export interface SSEHealthUpdate {
  app_id: string;
  status: string;
  response_time_ms: number | null;
  previous_status: string | null;
}

export interface SSEMetricsUpdate {
  cpu_percent: number;
  memory_percent: number;
  disk_percent: number;
  net_sent_bytes: number;
  net_recv_bytes: number;
}

export interface SSEServiceStateChange {
  unit: string;
  active_state: string;
  sub_state: string;
}

export interface SSEAlert {
  level: "warning" | "critical";
  message: string;
  app_id: string | null;
}

export type SSEEventType =
  | "health_update"
  | "metrics_update"
  | "service_state_change"
  | "alert";
```

- [ ] **Step 2: Create API client**

Create `frontend/src/lib/api.ts`:
```typescript
import type { DashboardConfig, AppStatus, HealthRecord, ServiceActionResponse } from "@/types/app";
import type { SystemMetrics } from "@/types/system";

const BASE = "/api";

async function fetchJSON<T>(url: string): Promise<T> {
  const response = await fetch(`${BASE}${url}`);
  if (!response.ok) {
    throw new Error(`API error: ${response.status} ${response.statusText}`);
  }
  return response.json();
}

async function postJSON<T>(url: string): Promise<T> {
  const response = await fetch(`${BASE}${url}`, { method: "POST" });
  if (!response.ok) {
    throw new Error(`API error: ${response.status} ${response.statusText}`);
  }
  return response.json();
}

export const api = {
  getConfig: () => fetchJSON<DashboardConfig>("/config"),
  getApps: () => fetchJSON<AppStatus[]>("/apps"),
  getApp: (id: string) => fetchJSON<AppStatus>(`/apps/${id}`),
  getAppHistory: (id: string, limit = 100) =>
    fetchJSON<HealthRecord[]>(`/apps/${id}/history?limit=${limit}`),
  getAppMetrics: (id: string) => fetchJSON<Record<string, unknown>>(`/apps/${id}/metrics`),
  getSystemMetrics: () => fetchJSON<SystemMetrics>("/system"),
  startService: (unit: string) => postJSON<ServiceActionResponse>(`/services/${unit}/start`),
  stopService: (unit: string) => postJSON<ServiceActionResponse>(`/services/${unit}/stop`),
  restartService: (unit: string) => postJSON<ServiceActionResponse>(`/services/${unit}/restart`),
};
```

- [ ] **Step 3: Create SSE hook**

Create `frontend/src/lib/sse.ts`:
```typescript
import { useEffect, useRef, useCallback } from "react";
import type { SSEEventType } from "@/types/events";

type SSEHandler = (data: unknown) => void;

export function useEventStream(handlers: Partial<Record<SSEEventType, SSEHandler>>) {
  const handlersRef = useRef(handlers);
  handlersRef.current = handlers;

  const connect = useCallback(() => {
    const eventSource = new EventSource("/api/events");

    const eventTypes: SSEEventType[] = [
      "health_update",
      "metrics_update",
      "service_state_change",
      "alert",
    ];

    for (const eventType of eventTypes) {
      eventSource.addEventListener(eventType, (event: MessageEvent) => {
        const handler = handlersRef.current[eventType];
        if (handler) {
          try {
            const data = JSON.parse(event.data);
            handler(data);
          } catch {
            // ignore parse errors
          }
        }
      });
    }

    eventSource.onerror = () => {
      eventSource.close();
      // Reconnect after 3 seconds
      setTimeout(connect, 3000);
    };

    return eventSource;
  }, []);

  useEffect(() => {
    const es = connect();
    return () => es.close();
  }, [connect]);
}
```

- [ ] **Step 4: Create utils**

Create `frontend/src/lib/utils.ts`:
```typescript
import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatBytes(bytes: number): string {
  if (bytes === 0) return "0 B";
  const k = 1024;
  const sizes = ["B", "KB", "MB", "GB", "TB"];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return `${parseFloat((bytes / Math.pow(k, i)).toFixed(1))} ${sizes[i]}`;
}

export function formatUptime(seconds: number): string {
  const days = Math.floor(seconds / 86400);
  const hours = Math.floor((seconds % 86400) / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  if (days > 0) return `${days}d ${hours}h ${minutes}m`;
  if (hours > 0) return `${hours}h ${minutes}m`;
  return `${minutes}m`;
}

export function formatMs(ms: number | null): string {
  if (ms === null) return "N/A";
  if (ms < 1000) return `${ms}ms`;
  return `${(ms / 1000).toFixed(1)}s`;
}
```

- [ ] **Step 5: Verify TypeScript compiles**

```bash
cd /home/ravikrishn/Projects/gruvboard/frontend
npx tsc --noEmit --pretty 2>&1 | head -20
```

Expected: No errors (or only errors from files we haven't created yet like App.tsx).

- [ ] **Step 6: Commit**

```bash
git add frontend/src/types/ frontend/src/lib/
git commit -m "feat: TypeScript types, API client, SSE hook, and utility functions"
```

---

## Task 11: Frontend Layout Components

**Files:**
- Create: `frontend/src/components/layout/Header.tsx`
- Create: `frontend/src/components/layout/Sidebar.tsx`
- Create: `frontend/src/components/layout/SystemBar.tsx`
- Create: `frontend/src/components/common/StatusBadge.tsx`
- Create: `frontend/src/components/common/MetricGauge.tsx`
- Create: `frontend/src/components/common/SparkLine.tsx`
- Create: `frontend/src/hooks/useSystemMetrics.ts`
- Create: `frontend/src/hooks/useApps.ts`
- Create: `frontend/src/hooks/useAppHistory.ts`

- [ ] **Step 1: Create hooks**

Create `frontend/src/hooks/useSystemMetrics.ts`:
```typescript
import { useState, useEffect, useCallback } from "react";
import { api } from "@/lib/api";
import type { SystemMetrics } from "@/types/system";
import type { SSEMetricsUpdate } from "@/types/events";

export function useSystemMetrics() {
  const [metrics, setMetrics] = useState<SystemMetrics | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.getSystemMetrics().then(setMetrics).catch((e) => setError(e.message));
  }, []);

  const handleSSEUpdate = useCallback((data: SSEMetricsUpdate) => {
    setMetrics((prev) => {
      if (!prev) return prev;
      return {
        ...prev,
        cpu_percent: data.cpu_percent,
        memory_percent: data.memory_percent,
        net_sent_bytes: data.net_sent_bytes,
        net_recv_bytes: data.net_recv_bytes,
      };
    });
  }, []);

  return { metrics, error, handleSSEUpdate };
}
```

Create `frontend/src/hooks/useApps.ts`:
```typescript
import { useState, useEffect, useCallback } from "react";
import { api } from "@/lib/api";
import type { DashboardConfig, AppStatus } from "@/types/app";
import type { SSEHealthUpdate, SSEServiceStateChange } from "@/types/events";

export function useApps() {
  const [config, setConfig] = useState<DashboardConfig | null>(null);
  const [apps, setApps] = useState<AppStatus[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.getConfig(), api.getApps()])
      .then(([cfg, appList]) => {
        setConfig(cfg);
        setApps(appList);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  const handleHealthUpdate = useCallback((data: SSEHealthUpdate) => {
    setApps((prev) =>
      prev.map((app) =>
        app.app_id === data.app_id
          ? {
              ...app,
              health: {
                ...app.health,
                status: data.status as AppStatus["health"]["status"],
                response_time_ms: data.response_time_ms,
              },
            }
          : app
      )
    );
  }, []);

  const handleServiceStateChange = useCallback((data: SSEServiceStateChange) => {
    setApps((prev) =>
      prev.map((app) =>
        app.systemd?.unit === data.unit
          ? {
              ...app,
              systemd: app.systemd
                ? { ...app.systemd, active_state: data.active_state, sub_state: data.sub_state }
                : null,
            }
          : app
      )
    );
  }, []);

  return { config, apps, loading, error, handleHealthUpdate, handleServiceStateChange };
}
```

Create `frontend/src/hooks/useAppHistory.ts`:
```typescript
import { useState, useEffect } from "react";
import { api } from "@/lib/api";
import type { HealthRecord } from "@/types/app";

export function useAppHistory(appId: string | null, limit = 100) {
  const [history, setHistory] = useState<HealthRecord[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!appId) {
      setHistory([]);
      return;
    }
    setLoading(true);
    api
      .getAppHistory(appId, limit)
      .then(setHistory)
      .catch(() => setHistory([]))
      .finally(() => setLoading(false));
  }, [appId, limit]);

  return { history, loading };
}
```

- [ ] **Step 2: Create common components**

Create `frontend/src/components/common/StatusBadge.tsx`:
```tsx
import { cn } from "@/lib/utils";

interface StatusBadgeProps {
  status: "healthy" | "degraded" | "unhealthy" | "unknown";
  size?: "sm" | "md";
}

const statusConfig = {
  healthy: { label: "Healthy", dotClass: "bg-grv-green", textClass: "text-grv-green" },
  degraded: { label: "Degraded", dotClass: "bg-grv-yellow", textClass: "text-grv-yellow" },
  unhealthy: { label: "Down", dotClass: "bg-grv-red", textClass: "text-grv-red" },
  unknown: { label: "Unknown", dotClass: "bg-grv-fg3", textClass: "text-grv-fg3" },
};

export function StatusBadge({ status, size = "md" }: StatusBadgeProps) {
  const config = statusConfig[status];
  return (
    <span className={cn("inline-flex items-center gap-1.5", size === "sm" ? "text-xs" : "text-sm")}>
      <span className={cn("inline-block rounded-full animate-pulse", config.dotClass, size === "sm" ? "h-1.5 w-1.5" : "h-2 w-2")} />
      <span className={config.textClass}>{config.label}</span>
    </span>
  );
}
```

Create `frontend/src/components/common/MetricGauge.tsx`:
```tsx
import { cn } from "@/lib/utils";

interface MetricGaugeProps {
  label: string;
  value: number;
  unit?: string;
}

function getColorClass(value: number): string {
  if (value >= 90) return "bg-grv-red";
  if (value >= 75) return "bg-grv-orange";
  if (value >= 50) return "bg-grv-yellow";
  return "bg-grv-green";
}

export function MetricGauge({ label, value, unit = "%" }: MetricGaugeProps) {
  return (
    <div className="flex items-center gap-2 text-xs">
      <span className="text-grv-fg2 w-10 shrink-0">{label}</span>
      <div className="flex-1 h-1.5 rounded-full bg-grv-bg2 overflow-hidden">
        <div
          className={cn("h-full rounded-full transition-all duration-500", getColorClass(value))}
          style={{ width: `${Math.min(value, 100)}%` }}
        />
      </div>
      <span className="text-grv-fg1 w-10 text-right font-mono">
        {value.toFixed(0)}{unit}
      </span>
    </div>
  );
}
```

Create `frontend/src/components/common/SparkLine.tsx`:
```tsx
import { LineChart, Line, ResponsiveContainer } from "recharts";

interface SparkLineProps {
  data: number[];
  color?: string;
  height?: number;
}

export function SparkLine({ data, color = "var(--blue)", height = 24 }: SparkLineProps) {
  const chartData = data.map((value, index) => ({ index, value }));
  return (
    <ResponsiveContainer width="100%" height={height}>
      <LineChart data={chartData}>
        <Line
          type="monotone"
          dataKey="value"
          stroke={color}
          strokeWidth={1.5}
          dot={false}
          isAnimationActive={false}
        />
      </LineChart>
    </ResponsiveContainer>
  );
}
```

- [ ] **Step 3: Create layout components**

Create `frontend/src/components/layout/Header.tsx`:
```tsx
import { formatUptime } from "@/lib/utils";
import type { SystemMetrics } from "@/types/system";

interface HeaderProps {
  title: string;
  metrics: SystemMetrics | null;
}

export function Header({ title, metrics }: HeaderProps) {
  return (
    <header className="h-14 border-b border-grv-bg2 bg-grv-bg1 flex items-center justify-between px-6">
      <h1 className="text-lg font-semibold text-grv-fg">{title}</h1>
      <div className="flex items-center gap-4 text-sm text-grv-fg2">
        {metrics && (
          <span className="font-mono">
            Uptime: {formatUptime(metrics.uptime_seconds)}
          </span>
        )}
        <Clock />
      </div>
    </header>
  );
}

function Clock() {
  // Simple clock that updates every second
  const [time, setTime] = __import_react_useState(new Date());
  __import_react_useEffect(() => {
    const interval = setInterval(() => setTime(new Date()), 1000);
    return () => clearInterval(interval);
  }, []);
  return (
    <span className="font-mono tabular-nums">
      {time.toLocaleTimeString()}
    </span>
  );
}

// We import here instead of top-level to avoid issues with the plan format
import { useState as __import_react_useState, useEffect as __import_react_useEffect } from "react";
```

Wait — that's a formatting hack. Let me redo this properly:

Create `frontend/src/components/layout/Header.tsx`:
```tsx
import { useState, useEffect } from "react";
import { formatUptime } from "@/lib/utils";
import type { SystemMetrics } from "@/types/system";

interface HeaderProps {
  title: string;
  metrics: SystemMetrics | null;
}

export function Header({ title, metrics }: HeaderProps) {
  return (
    <header className="h-14 border-b border-grv-bg2 bg-grv-bg1 flex items-center justify-between px-6">
      <h1 className="text-lg font-semibold text-grv-fg">{title}</h1>
      <div className="flex items-center gap-4 text-sm text-grv-fg2">
        {metrics && (
          <span className="font-mono">
            Uptime: {formatUptime(metrics.uptime_seconds)}
          </span>
        )}
        <Clock />
      </div>
    </header>
  );
}

function Clock() {
  const [time, setTime] = useState(new Date());
  useEffect(() => {
    const interval = setInterval(() => setTime(new Date()), 1000);
    return () => clearInterval(interval);
  }, []);
  return (
    <span className="font-mono tabular-nums">
      {time.toLocaleTimeString()}
    </span>
  );
}
```

Create `frontend/src/components/layout/Sidebar.tsx`:
```tsx
import { useState } from "react";
import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils";

interface SidebarProps {
  categories: string[];
  selectedCategory: string | null;
  onCategorySelect: (category: string | null) => void;
  searchQuery: string;
  onSearchChange: (query: string) => void;
}

export function Sidebar({
  categories,
  selectedCategory,
  onCategorySelect,
  searchQuery,
  onSearchChange,
}: SidebarProps) {
  return (
    <aside className="w-56 border-r border-grv-bg2 bg-grv-bg1 flex flex-col p-4 gap-4 shrink-0">
      <div>
        <Input
          type="text"
          placeholder="Search apps..."
          value={searchQuery}
          onChange={(e) => onSearchChange(e.target.value)}
          className="bg-grv-bg border-grv-bg2 text-grv-fg placeholder:text-grv-fg3 text-sm"
        />
      </div>
      <nav className="flex flex-col gap-1">
        <button
          onClick={() => onCategorySelect(null)}
          className={cn(
            "text-left px-3 py-1.5 rounded text-sm transition-colors",
            selectedCategory === null
              ? "bg-grv-bg2 text-grv-fg"
              : "text-grv-fg2 hover:bg-grv-bg2 hover:text-grv-fg"
          )}
        >
          All
        </button>
        {categories.map((cat) => (
          <button
            key={cat}
            onClick={() => onCategorySelect(cat)}
            className={cn(
              "text-left px-3 py-1.5 rounded text-sm transition-colors",
              selectedCategory === cat
                ? "bg-grv-bg2 text-grv-fg"
                : "text-grv-fg2 hover:bg-grv-bg2 hover:text-grv-fg"
            )}
          >
            {cat}
          </button>
        ))}
      </nav>
    </aside>
  );
}
```

Create `frontend/src/components/layout/SystemBar.tsx`:
```tsx
import { MetricGauge } from "@/components/common/MetricGauge";
import { formatBytes } from "@/lib/utils";
import type { SystemMetrics } from "@/types/system";

interface SystemBarProps {
  metrics: SystemMetrics | null;
}

export function SystemBar({ metrics }: SystemBarProps) {
  if (!metrics) {
    return (
      <div className="h-8 bg-grv-bg-hard border-b border-grv-bg2 flex items-center px-6">
        <span className="text-xs text-grv-fg3">Loading system metrics...</span>
      </div>
    );
  }

  const maxDisk = metrics.disks.reduce((max, d) => Math.max(max, d.percent), 0);

  return (
    <div className="h-8 bg-grv-bg-hard border-b border-grv-bg2 flex items-center px-6 gap-6">
      <MetricGauge label="CPU" value={metrics.cpu_percent} />
      <MetricGauge label="RAM" value={metrics.memory_percent} />
      <MetricGauge label="Disk" value={maxDisk} />
      <div className="flex items-center gap-2 text-xs text-grv-fg2 ml-auto">
        <span className="font-mono">
          Net: {formatBytes(metrics.net_sent_bytes)} sent / {formatBytes(metrics.net_recv_bytes)} recv
        </span>
      </div>
    </div>
  );
}
```

- [ ] **Step 4: Commit**

```bash
git add frontend/src/hooks/ frontend/src/components/common/ frontend/src/components/layout/
git commit -m "feat: layout components, system bar, hooks, and common UI primitives"
```

---

## Task 12: App Grid + Cards

**Files:**
- Create: `frontend/src/components/dashboard/AppCard.tsx`
- Create: `frontend/src/components/dashboard/CategorySection.tsx`
- Create: `frontend/src/components/dashboard/AppGrid.tsx`

- [ ] **Step 1: Create AppCard**

Create `frontend/src/components/dashboard/AppCard.tsx`:
```tsx
import { ExternalLink } from "lucide-react";
import * as LucideIcons from "lucide-react";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { StatusBadge } from "@/components/common/StatusBadge";
import { formatMs } from "@/lib/utils";
import { cn } from "@/lib/utils";
import type { AppStatus } from "@/types/app";

interface AppCardProps {
  app: AppStatus;
  onClick: () => void;
}

const borderColors = {
  healthy: "border-l-grv-green",
  degraded: "border-l-grv-yellow",
  unhealthy: "border-l-grv-red",
  unknown: "border-l-grv-fg3",
};

function getIcon(iconName: string) {
  const icons = LucideIcons as Record<string, React.ComponentType<{ className?: string }>>;
  // Convert kebab-case to PascalCase
  const pascalName = iconName
    .split("-")
    .map((s) => s.charAt(0).toUpperCase() + s.slice(1))
    .join("");
  return icons[pascalName] || LucideIcons.Box;
}

export function AppCard({ app, onClick }: AppCardProps) {
  const Icon = getIcon(app.icon);
  const systemdState = app.systemd?.active_state ?? "unknown";

  return (
    <Card
      className={cn(
        "bg-grv-bg1 border-grv-bg2 border-l-4 cursor-pointer hover:bg-grv-bg2 transition-colors p-4",
        borderColors[app.health.status]
      )}
      onClick={onClick}
      tabIndex={0}
      role="button"
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          onClick();
        }
      }}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-3 min-w-0">
          <div className="shrink-0 w-9 h-9 rounded-md bg-grv-bg2 flex items-center justify-center">
            <Icon className="h-5 w-5 text-grv-blue" />
          </div>
          <div className="min-w-0">
            <h3 className="text-sm font-medium text-grv-fg truncate">{app.name}</h3>
            <StatusBadge status={app.health.status} size="sm" />
          </div>
        </div>
        <Button
          variant="ghost"
          size="icon"
          className="shrink-0 h-8 w-8 text-grv-fg2 hover:text-grv-blue hover:bg-grv-bg3"
          onClick={(e) => {
            e.stopPropagation();
            window.open(app.url, "_blank");
          }}
          title="Open in new tab"
        >
          <ExternalLink className="h-4 w-4" />
        </Button>
      </div>
      <div className="mt-3 flex items-center justify-between text-xs text-grv-fg2">
        <span className="font-mono">{formatMs(app.health.response_time_ms)}</span>
        <span className={cn(
          "font-mono",
          systemdState === "active" ? "text-grv-green" : systemdState === "failed" ? "text-grv-red" : "text-grv-fg3"
        )}>
          {systemdState}
        </span>
      </div>
    </Card>
  );
}
```

- [ ] **Step 2: Create CategorySection**

Create `frontend/src/components/dashboard/CategorySection.tsx`:
```tsx
import { useState } from "react";
import { ChevronDown, ChevronRight } from "lucide-react";
import { cn } from "@/lib/utils";
import type { AppStatus } from "@/types/app";
import { AppCard } from "./AppCard";

interface CategorySectionProps {
  category: string;
  apps: AppStatus[];
  onAppClick: (appId: string) => void;
}

export function CategorySection({ category, apps, onAppClick }: CategorySectionProps) {
  const [collapsed, setCollapsed] = useState(false);

  return (
    <section className="mb-6">
      <button
        onClick={() => setCollapsed(!collapsed)}
        className="flex items-center gap-2 mb-3 text-sm font-medium text-grv-fg2 hover:text-grv-fg transition-colors"
      >
        {collapsed ? (
          <ChevronRight className="h-4 w-4" />
        ) : (
          <ChevronDown className="h-4 w-4" />
        )}
        <span>{category}</span>
        <span className="text-xs text-grv-fg3">({apps.length})</span>
      </button>
      {!collapsed && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3">
          {apps.map((app) => (
            <AppCard key={app.app_id} app={app} onClick={() => onAppClick(app.app_id)} />
          ))}
        </div>
      )}
    </section>
  );
}
```

- [ ] **Step 3: Create AppGrid**

Create `frontend/src/components/dashboard/AppGrid.tsx`:
```tsx
import type { AppStatus } from "@/types/app";
import { CategorySection } from "./CategorySection";

interface AppGridProps {
  apps: AppStatus[];
  categories: string[];
  selectedCategory: string | null;
  searchQuery: string;
  onAppClick: (appId: string) => void;
}

export function AppGrid({
  apps,
  categories,
  selectedCategory,
  searchQuery,
  onAppClick,
}: AppGridProps) {
  const filtered = apps.filter((app) => {
    if (selectedCategory && app.category !== selectedCategory) return false;
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      return (
        app.name.toLowerCase().includes(q) ||
        app.tags.some((t) => t.toLowerCase().includes(q)) ||
        app.app_id.toLowerCase().includes(q)
      );
    }
    return true;
  });

  const groupedByCategory = categories
    .map((cat) => ({
      category: cat,
      apps: filtered.filter((a) => a.category === cat),
    }))
    .filter((group) => group.apps.length > 0);

  if (filtered.length === 0) {
    return (
      <div className="flex items-center justify-center h-48 text-grv-fg3">
        No apps found
      </div>
    );
  }

  return (
    <div className="p-6">
      {groupedByCategory.map((group) => (
        <CategorySection
          key={group.category}
          category={group.category}
          apps={group.apps}
          onAppClick={onAppClick}
        />
      ))}
    </div>
  );
}
```

- [ ] **Step 4: Commit**

```bash
git add frontend/src/components/dashboard/
git commit -m "feat: app grid with cards, category sections, and status indicators"
```

---

## Task 13: Drill-down Drawer

**Files:**
- Create: `frontend/src/components/drilldown/AppDrawer.tsx`
- Create: `frontend/src/components/drilldown/HealthChart.tsx`
- Create: `frontend/src/components/drilldown/ServiceControls.tsx`

- [ ] **Step 1: Create HealthChart**

Create `frontend/src/components/drilldown/HealthChart.tsx`:
```tsx
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
} from "recharts";
import type { HealthRecord } from "@/types/app";

interface HealthChartProps {
  history: HealthRecord[];
}

export function HealthChart({ history }: HealthChartProps) {
  // Reverse so oldest is first (left side of chart)
  const data = [...history]
    .reverse()
    .map((r) => ({
      time: new Date(r.checked_at).toLocaleTimeString(),
      response_time: r.response_time_ms,
      status: r.status,
    }));

  if (data.length === 0) {
    return (
      <div className="h-48 flex items-center justify-center text-grv-fg3 text-sm">
        No history data yet
      </div>
    );
  }

  return (
    <div className="h-48">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--bg2)" />
          <XAxis
            dataKey="time"
            tick={{ fill: "var(--fg2)", fontSize: 10 }}
            stroke="var(--bg2)"
          />
          <YAxis
            tick={{ fill: "var(--fg2)", fontSize: 10 }}
            stroke="var(--bg2)"
            label={{
              value: "ms",
              angle: -90,
              position: "insideLeft",
              style: { fill: "var(--fg3)", fontSize: 10 },
            }}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: "var(--bg1)",
              border: "1px solid var(--bg2)",
              borderRadius: "6px",
              color: "var(--fg)",
              fontSize: 12,
            }}
          />
          <Line
            type="monotone"
            dataKey="response_time"
            stroke="var(--blue)"
            strokeWidth={2}
            dot={false}
            name="Response Time"
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
```

- [ ] **Step 2: Create ServiceControls**

Create `frontend/src/components/drilldown/ServiceControls.tsx`:
```tsx
import { useState } from "react";
import { Play, Square, RotateCcw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

interface ServiceControlsProps {
  onAction: (action: "start" | "stop" | "restart") => Promise<void>;
  activeState: string;
}

export function ServiceControls({ onAction, activeState }: ServiceControlsProps) {
  const [loading, setLoading] = useState<string | null>(null);
  const [confirmAction, setConfirmAction] = useState<string | null>(null);

  async function handleAction(action: "start" | "stop" | "restart") {
    if (confirmAction !== action) {
      setConfirmAction(action);
      // Auto-clear confirm after 3 seconds
      setTimeout(() => setConfirmAction(null), 3000);
      return;
    }
    setConfirmAction(null);
    setLoading(action);
    try {
      await onAction(action);
    } finally {
      setLoading(null);
    }
  }

  const isRunning = activeState === "active";

  return (
    <div className="flex items-center gap-2">
      {!isRunning && (
        <Button
          variant="ghost"
          size="sm"
          onClick={() => handleAction("start")}
          disabled={loading !== null}
          className={cn(
            "text-grv-green hover:bg-grv-green-dim/20",
            confirmAction === "start" && "ring-1 ring-grv-green"
          )}
        >
          <Play className="h-4 w-4 mr-1" />
          {confirmAction === "start" ? "Confirm?" : "Start"}
        </Button>
      )}
      {isRunning && (
        <Button
          variant="ghost"
          size="sm"
          onClick={() => handleAction("stop")}
          disabled={loading !== null}
          className={cn(
            "text-grv-red hover:bg-grv-red-dim/20",
            confirmAction === "stop" && "ring-1 ring-grv-red"
          )}
        >
          <Square className="h-4 w-4 mr-1" />
          {confirmAction === "stop" ? "Confirm?" : "Stop"}
        </Button>
      )}
      <Button
        variant="ghost"
        size="sm"
        onClick={() => handleAction("restart")}
        disabled={loading !== null}
        className={cn(
          "text-grv-yellow hover:bg-grv-yellow-dim/20",
          confirmAction === "restart" && "ring-1 ring-grv-yellow"
        )}
      >
        <RotateCcw className={cn("h-4 w-4 mr-1", loading === "restart" && "animate-spin")} />
        {confirmAction === "restart" ? "Confirm?" : "Restart"}
      </Button>
    </div>
  );
}
```

- [ ] **Step 3: Create AppDrawer**

Create `frontend/src/components/drilldown/AppDrawer.tsx`:
```tsx
import { useEffect, useState } from "react";
import { X, ExternalLink } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import { ScrollArea } from "@/components/ui/scroll-area";
import { StatusBadge } from "@/components/common/StatusBadge";
import { HealthChart } from "./HealthChart";
import { ServiceControls } from "./ServiceControls";
import { useAppHistory } from "@/hooks/useAppHistory";
import { formatBytes, formatUptime, formatMs, cn } from "@/lib/utils";
import { api } from "@/lib/api";
import { widgetRegistry } from "@/widgets/registry";
import type { AppStatus, AppConfig } from "@/types/app";

interface AppDrawerProps {
  app: AppStatus | null;
  appConfig: AppConfig | null;
  onClose: () => void;
}

export function AppDrawer({ app, appConfig, onClose }: AppDrawerProps) {
  const { history } = useAppHistory(app?.app_id ?? null);

  // Close on Escape key
  useEffect(() => {
    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") onClose();
    }
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [onClose]);

  if (!app || !appConfig) return null;

  const activeState = app.systemd?.active_state ?? "unknown";
  const subState = app.systemd?.sub_state ?? "unknown";
  const memoryBytes = app.systemd?.memory_bytes;
  const activeEnterTs = app.systemd?.active_enter_timestamp;

  const uptimeStr =
    activeEnterTs && activeEnterTs > 0
      ? formatUptime((Date.now() / 1000 - activeEnterTs / 1_000_000))
      : "N/A";

  async function handleServiceAction(action: "start" | "stop" | "restart") {
    await api[`${action}Service`](appConfig!.systemd_unit);
  }

  // Look up custom widget
  const Widget = widgetRegistry[app.widget];

  return (
    <>
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-grv-bg-hard/60 z-40"
        onClick={onClose}
      />

      {/* Drawer */}
      <div className="fixed right-0 top-0 h-full w-full max-w-lg bg-grv-bg1 border-l border-grv-bg2 z-50 flex flex-col animate-in slide-in-from-right duration-200">
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b border-grv-bg2">
          <h2 className="text-lg font-semibold text-grv-fg">{app.name}</h2>
          <Button variant="ghost" size="icon" onClick={onClose} className="text-grv-fg2 hover:text-grv-fg">
            <X className="h-5 w-5" />
          </Button>
        </div>

        <ScrollArea className="flex-1">
          <div className="p-4 space-y-4">
            {/* Status row */}
            <div className="flex items-center justify-between">
              <StatusBadge status={app.health.status} />
              <span className="text-sm text-grv-fg2 font-mono">
                Uptime: {uptimeStr}
              </span>
            </div>

            {/* Systemd info */}
            <div className="bg-grv-bg rounded-md p-3 space-y-1 text-sm font-mono">
              <div className="flex justify-between">
                <span className="text-grv-fg2">systemd:</span>
                <span className={cn(
                  activeState === "active" ? "text-grv-green" : activeState === "failed" ? "text-grv-red" : "text-grv-fg3"
                )}>
                  {activeState} ({subState})
                </span>
              </div>
              {memoryBytes != null && (
                <div className="flex justify-between">
                  <span className="text-grv-fg2">Memory:</span>
                  <span className="text-grv-fg1">{formatBytes(memoryBytes)}</span>
                </div>
              )}
              <div className="flex justify-between">
                <span className="text-grv-fg2">Response:</span>
                <span className="text-grv-fg1">{formatMs(app.health.response_time_ms)}</span>
              </div>
            </div>

            {/* Controls */}
            <div className="flex items-center gap-2">
              <ServiceControls onAction={handleServiceAction} activeState={activeState} />
              <Button
                variant="ghost"
                size="sm"
                className="ml-auto text-grv-blue hover:bg-grv-blue-dim/20"
                onClick={() => window.open(app.url, "_blank")}
              >
                <ExternalLink className="h-4 w-4 mr-1" />
                Open Web UI
              </Button>
            </div>

            <Separator className="bg-grv-bg2" />

            {/* Response Time Chart */}
            <div>
              <h3 className="text-sm font-medium text-grv-fg2 mb-2">Response Time (Recent)</h3>
              <HealthChart history={history} />
            </div>

            <Separator className="bg-grv-bg2" />

            {/* Custom Widget */}
            {Widget && (
              <Widget
                app={appConfig}
                status={app}
                history={history}
                onServiceAction={handleServiceAction}
              />
            )}
          </div>
        </ScrollArea>
      </div>
    </>
  );
}
```

- [ ] **Step 4: Commit**

```bash
git add frontend/src/components/drilldown/
git commit -m "feat: drill-down drawer with health chart, service controls, and widget slot"
```

---

## Task 14: Widget System

**Files:**
- Create: `frontend/src/widgets/types.ts`
- Create: `frontend/src/widgets/registry.ts`
- Create: `frontend/src/widgets/GenericWidget.tsx`
- Create: `frontend/src/widgets/OllamaWidget.tsx`
- Create: `frontend/src/widgets/CaddyWidget.tsx`

- [ ] **Step 1: Create widget types and registry**

Create `frontend/src/widgets/types.ts`:
```typescript
import type { AppConfig, AppStatus, HealthRecord } from "@/types/app";

export interface WidgetProps {
  app: AppConfig;
  status: AppStatus;
  history: HealthRecord[];
  onServiceAction: (action: "start" | "stop" | "restart") => Promise<void>;
}
```

Create `frontend/src/widgets/registry.ts`:
```typescript
import type { ComponentType } from "react";
import type { WidgetProps } from "./types";
import { GenericWidget } from "./GenericWidget";
import { OllamaWidget } from "./OllamaWidget";
import { CaddyWidget } from "./CaddyWidget";

export const widgetRegistry: Record<string, ComponentType<WidgetProps>> = {
  generic: GenericWidget,
  ollama: OllamaWidget,
  caddy: CaddyWidget,
};
```

- [ ] **Step 2: Create GenericWidget**

Create `frontend/src/widgets/GenericWidget.tsx`:
```tsx
import { formatBytes, formatMs } from "@/lib/utils";
import { SparkLine } from "@/components/common/SparkLine";
import type { WidgetProps } from "./types";

export function GenericWidget({ status, history }: WidgetProps) {
  const responseTimes = history
    .slice(0, 30)
    .reverse()
    .map((r) => r.response_time_ms ?? 0);

  return (
    <div>
      <h3 className="text-sm font-medium text-grv-fg2 mb-2">Overview</h3>
      <div className="bg-grv-bg rounded-md p-3 space-y-3">
        <div className="grid grid-cols-2 gap-3 text-sm">
          <div>
            <span className="text-grv-fg3 text-xs">Status</span>
            <p className="text-grv-fg font-mono">{status.health.status}</p>
          </div>
          <div>
            <span className="text-grv-fg3 text-xs">Response</span>
            <p className="text-grv-fg font-mono">{formatMs(status.health.response_time_ms)}</p>
          </div>
          {status.systemd?.memory_bytes != null && (
            <div>
              <span className="text-grv-fg3 text-xs">Memory</span>
              <p className="text-grv-fg font-mono">{formatBytes(status.systemd.memory_bytes)}</p>
            </div>
          )}
          <div>
            <span className="text-grv-fg3 text-xs">systemd</span>
            <p className="text-grv-fg font-mono">
              {status.systemd?.active_state ?? "unknown"} ({status.systemd?.sub_state ?? "?"})
            </p>
          </div>
        </div>
        {responseTimes.length > 2 && (
          <div>
            <span className="text-grv-fg3 text-xs">Response Trend</span>
            <SparkLine data={responseTimes} height={32} />
          </div>
        )}
      </div>
    </div>
  );
}
```

- [ ] **Step 3: Create OllamaWidget**

Create `frontend/src/widgets/OllamaWidget.tsx`:
```tsx
import { useState, useEffect } from "react";
import { Brain } from "lucide-react";
import { api } from "@/lib/api";
import { formatBytes } from "@/lib/utils";
import { GenericWidget } from "./GenericWidget";
import type { WidgetProps } from "./types";

interface OllamaModel {
  name: string;
  size: number;
  digest: string;
  modified_at: string;
}

interface OllamaRunning {
  name: string;
  size: number;
  size_vram: number;
  digest: string;
}

interface OllamaMetrics {
  version: string | null;
  models: OllamaModel[];
  running: OllamaRunning[];
}

export function OllamaWidget(props: WidgetProps) {
  const [metrics, setMetrics] = useState<OllamaMetrics | null>(null);

  useEffect(() => {
    api
      .getAppMetrics(props.app.id)
      .then((data) => setMetrics(data as unknown as OllamaMetrics))
      .catch(() => {});
  }, [props.app.id]);

  return (
    <div className="space-y-4">
      <GenericWidget {...props} />

      {metrics && (
        <div>
          <h3 className="text-sm font-medium text-grv-fg2 mb-2 flex items-center gap-1.5">
            <Brain className="h-4 w-4" />
            Ollama
          </h3>
          <div className="bg-grv-bg rounded-md p-3 space-y-3">
            {metrics.version && (
              <div className="text-xs text-grv-fg3">Version: {metrics.version}</div>
            )}

            {/* Running models */}
            {metrics.running.length > 0 && (
              <div>
                <span className="text-xs text-grv-fg3 mb-1 block">Running Models</span>
                <div className="space-y-1.5">
                  {metrics.running.map((model) => (
                    <div
                      key={model.digest}
                      className="flex items-center justify-between text-sm bg-grv-bg1 rounded px-2 py-1.5"
                    >
                      <span className="text-grv-fg font-mono text-xs">{model.name}</span>
                      <span className="text-grv-aqua text-xs font-mono">
                        {formatBytes(model.size_vram)} VRAM
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Installed models */}
            {metrics.models.length > 0 && (
              <div>
                <span className="text-xs text-grv-fg3 mb-1 block">
                  Installed Models ({metrics.models.length})
                </span>
                <div className="space-y-1">
                  {metrics.models.map((model) => (
                    <div
                      key={model.digest}
                      className="flex items-center justify-between text-xs text-grv-fg2 font-mono"
                    >
                      <span>{model.name}</span>
                      <span>{formatBytes(model.size)}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {metrics.models.length === 0 && metrics.running.length === 0 && (
              <p className="text-xs text-grv-fg3">No models loaded</p>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
```

- [ ] **Step 4: Create CaddyWidget**

Create `frontend/src/widgets/CaddyWidget.tsx`:
```tsx
import { useState, useEffect } from "react";
import { Shield } from "lucide-react";
import { api } from "@/lib/api";
import { GenericWidget } from "./GenericWidget";
import type { WidgetProps } from "./types";

interface CaddyUpstream {
  address: string;
  num_requests: number;
  fails: number;
}

interface CaddyMetrics {
  config: Record<string, unknown> | null;
  upstreams: CaddyUpstream[];
}

export function CaddyWidget(props: WidgetProps) {
  const [metrics, setMetrics] = useState<CaddyMetrics | null>(null);

  useEffect(() => {
    api
      .getAppMetrics(props.app.id)
      .then((data) => setMetrics(data as unknown as CaddyMetrics))
      .catch(() => {});
  }, [props.app.id]);

  return (
    <div className="space-y-4">
      <GenericWidget {...props} />

      {metrics && (
        <div>
          <h3 className="text-sm font-medium text-grv-fg2 mb-2 flex items-center gap-1.5">
            <Shield className="h-4 w-4" />
            Caddy Reverse Proxy
          </h3>
          <div className="bg-grv-bg rounded-md p-3 space-y-3">
            {/* Upstreams */}
            {metrics.upstreams.length > 0 ? (
              <div>
                <span className="text-xs text-grv-fg3 mb-1 block">Upstreams</span>
                <div className="space-y-1.5">
                  {metrics.upstreams.map((upstream) => (
                    <div
                      key={upstream.address}
                      className="flex items-center justify-between text-xs bg-grv-bg1 rounded px-2 py-1.5"
                    >
                      <span className="text-grv-fg font-mono">{upstream.address}</span>
                      <div className="flex gap-3">
                        <span className="text-grv-aqua">
                          {upstream.num_requests} req
                        </span>
                        {upstream.fails > 0 && (
                          <span className="text-grv-red">{upstream.fails} fails</span>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <p className="text-xs text-grv-fg3">No upstream data available</p>
            )}

            {/* Config present indicator */}
            {metrics.config && (
              <div className="text-xs text-grv-fg3">
                Config loaded ({Object.keys(metrics.config).length} top-level keys)
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
```

- [ ] **Step 5: Commit**

```bash
git add frontend/src/widgets/
git commit -m "feat: widget system with registry, generic, Ollama, and Caddy widgets"
```

---

## Task 15: App.tsx Assembly + Integration + Deploy

**Files:**
- Modify: `frontend/src/main.tsx`
- Create: `frontend/src/App.tsx` (rewrite)
- Create: `deploy/gruvboard.service`
- Create: `justfile`
- Create: `.gitignore`
- Create: `README.md`

- [ ] **Step 1: Create App.tsx — main application shell**

Write `frontend/src/App.tsx`:
```tsx
import { useState, useCallback } from "react";
import { Header } from "@/components/layout/Header";
import { SystemBar } from "@/components/layout/SystemBar";
import { Sidebar } from "@/components/layout/Sidebar";
import { AppGrid } from "@/components/dashboard/AppGrid";
import { AppDrawer } from "@/components/drilldown/AppDrawer";
import { useApps } from "@/hooks/useApps";
import { useSystemMetrics } from "@/hooks/useSystemMetrics";
import { useEventStream } from "@/lib/sse";
import type { SSEHealthUpdate, SSEMetricsUpdate, SSEServiceStateChange } from "@/types/events";

export default function App() {
  const { config, apps, loading, error, handleHealthUpdate, handleServiceStateChange } = useApps();
  const { metrics, handleSSEUpdate } = useSystemMetrics();

  const [selectedCategory, setSelectedCategory] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [drawerAppId, setDrawerAppId] = useState<string | null>(null);

  // SSE event handlers
  useEventStream({
    health_update: (data) => handleHealthUpdate(data as SSEHealthUpdate),
    metrics_update: (data) => handleSSEUpdate(data as SSEMetricsUpdate),
    service_state_change: (data) => handleServiceStateChange(data as SSEServiceStateChange),
  });

  const drawerApp = apps.find((a) => a.app_id === drawerAppId) ?? null;
  const drawerAppConfig = config?.apps.find((a) => a.id === drawerAppId) ?? null;

  const handleCloseDrawer = useCallback(() => setDrawerAppId(null), []);

  if (loading) {
    return (
      <div className="h-screen bg-grv-bg flex items-center justify-center">
        <div className="text-grv-fg2 text-lg">Loading GruvBoard...</div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="h-screen bg-grv-bg flex items-center justify-center">
        <div className="text-center">
          <p className="text-grv-red text-lg mb-2">Failed to load dashboard</p>
          <p className="text-grv-fg3 text-sm font-mono">{error}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="h-screen bg-grv-bg flex flex-col overflow-hidden">
      <SystemBar metrics={metrics} />
      <Header title={config?.title ?? "GruvBoard"} metrics={metrics} />
      <div className="flex flex-1 overflow-hidden">
        <Sidebar
          categories={config?.categories ?? []}
          selectedCategory={selectedCategory}
          onCategorySelect={setSelectedCategory}
          searchQuery={searchQuery}
          onSearchChange={setSearchQuery}
        />
        <main className="flex-1 overflow-y-auto">
          <AppGrid
            apps={apps}
            categories={config?.categories ?? []}
            selectedCategory={selectedCategory}
            searchQuery={searchQuery}
            onAppClick={setDrawerAppId}
          />
        </main>
      </div>

      <AppDrawer
        app={drawerApp}
        appConfig={drawerAppConfig}
        onClose={handleCloseDrawer}
      />
    </div>
  );
}
```

- [ ] **Step 2: Update main.tsx**

Write `frontend/src/main.tsx`:
```tsx
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import App from "./App";
import "./globals.css";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>
);
```

- [ ] **Step 3: Create systemd unit file**

```bash
mkdir -p /home/ravikrishn/Projects/gruvboard/deploy
```

Create `deploy/gruvboard.service`:
```ini
[Unit]
Description=GruvBoard - Homelab Dashboard
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=gruvboard
Group=gruvboard
WorkingDirectory=/opt/gruvboard
ExecStart=/opt/gruvboard/.venv/bin/uvicorn backend.main:app --host 127.0.0.1 --port 9500
Restart=on-failure
RestartSec=5
Environment=GRUVBOARD_CONFIG=/opt/gruvboard/config.toml

# Security hardening
NoNewPrivileges=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=/opt/gruvboard/data
PrivateTmp=true

[Install]
WantedBy=multi-user.target
```

- [ ] **Step 4: Create justfile**

Create `justfile`:
```just
# GruvBoard — Homelab Dashboard

set dotenv-load

project_dir := justfile_directory()
backend_dir := project_dir
frontend_dir := project_dir / "frontend"

# Development: run backend with hot reload
dev-backend:
    cd {{backend_dir}} && uv run uvicorn backend.main:app --host 127.0.0.1 --port 9500 --reload

# Development: run frontend Vite dev server
dev-frontend:
    cd {{frontend_dir}} && pnpm dev

# Build frontend for production
build-frontend:
    cd {{frontend_dir}} && pnpm build

# Copy built frontend to backend static dir
build: build-frontend
    rm -rf {{backend_dir}}/backend/static
    cp -r {{frontend_dir}}/dist {{backend_dir}}/backend/static

# Install all dependencies
install:
    cd {{backend_dir}} && uv sync
    cd {{frontend_dir}} && pnpm install

# Run backend tests
test:
    cd {{backend_dir}} && uv run pytest -v

# Lint backend
lint-backend:
    cd {{backend_dir}} && uv run ruff check backend/ tests/

# Lint frontend
lint-frontend:
    cd {{frontend_dir}} && npx tsc --noEmit

# Lint all
lint: lint-backend lint-frontend

# Deploy: build + install systemd service
deploy: build
    sudo cp deploy/gruvboard.service /etc/systemd/system/
    sudo systemctl daemon-reload
    sudo systemctl enable gruvboard
    sudo systemctl restart gruvboard

# Check service status
status:
    systemctl status gruvboard
```

- [ ] **Step 5: Create .gitignore**

Create `.gitignore`:
```gitignore
# Python
__pycache__/
*.py[cod]
*.egg-info/
.venv/
dist/

# Frontend
frontend/node_modules/
frontend/dist/
frontend/.vite/

# Data
data/
*.db

# IDE
.idea/
.vscode/
*.swp

# OS
.DS_Store

# Built static assets served by backend
backend/static/

# Environment
.env
.env.local
```

- [ ] **Step 6: Create README.md**

Create `README.md`:
```markdown
# GruvBoard

Custom self-hosted homelab dashboard with real-time health monitoring, systemd integration, and a plugin-based widget system. Styled in Gruvbox Dark.

## Requirements

- Python 3.12+ (with `uv` package manager)
- Node.js 18+ (with `pnpm` package manager)
- systemd (for service management via D-Bus)
- CachyOS / Arch Linux (or any systemd-based distro)

## Quick Start

### Install dependencies

```bash
just install
```

### Development

Run backend and frontend in separate terminals:

```bash
just dev-backend    # FastAPI on :9500
just dev-frontend   # Vite on :5173 (proxies /api to :9500)
```

### Production Build

```bash
just build   # Builds frontend, copies to backend/static/
```

### Deploy as systemd service

```bash
just deploy  # Copies service file, enables and starts gruvboard
```

## Configuration

Edit `config.toml` to add/remove monitored apps. Each `[[apps]]` block defines:

- `id` — unique identifier
- `name` — display name
- `icon` — lucide icon name
- `url` — app's web UI URL
- `health_endpoint` — path to ping for health checks
- `systemd_unit` — systemd service name
- `widget` — widget type (`generic`, `ollama`, `caddy`, or custom)
- `category` — grouping category
- `tags` — searchable tags

## Architecture

- **Backend:** FastAPI + uvicorn (async), psutil, dbus-next, httpx, aiosqlite
- **Frontend:** React 18 + TypeScript, Vite, Tailwind CSS (Gruvbox), shadcn/ui, Recharts
- **Data:** SQLite for health check history and metrics snapshots
- **Real-time:** SSE (Server-Sent Events) for live updates
- **systemd:** D-Bus integration for native service status and control

## Upstream

Backend listens on `127.0.0.1:9500`. Configure your reverse proxy (e.g., Caddy) to proxy to this address.
```

- [ ] **Step 7: Verify frontend builds**

```bash
cd /home/ravikrishn/Projects/gruvboard/frontend
pnpm build
```

Expected: Build succeeds.

- [ ] **Step 8: Verify backend starts (briefly)**

```bash
cd /home/ravikrishn/Projects/gruvboard
timeout 5 uv run uvicorn backend.main:app --host 127.0.0.1 --port 9500 2>&1 || true
```

Expected: Starts without import errors (may warn about D-Bus connection).

- [ ] **Step 9: Run all backend tests**

```bash
cd /home/ravikrishn/Projects/gruvboard
uv run pytest -v
```

Expected: All tests pass.

- [ ] **Step 10: Commit everything**

```bash
git add frontend/src/App.tsx frontend/src/main.tsx deploy/ justfile .gitignore README.md
git commit -m "feat: complete GruvBoard — app shell, systemd service, justfile, and README"
```

---

## Self-Review Checklist

### Spec Coverage
- [x] Config loader with TOML + Pydantic — Task 3
- [x] System metrics with psutil — Task 5
- [x] systemd D-Bus integration — Task 6
- [x] Health checker with httpx — Task 7
- [x] SSE streaming — Task 8
- [x] SQLite persistence — Task 4
- [x] React shell with Gruvbox theme — Tasks 2, 11
- [x] App grid + cards — Task 12
- [x] Drill-down drawer with charts — Task 13
- [x] Widget system (generic + Ollama + Caddy) — Task 14
- [x] Service controls (start/stop/restart) — Task 13
- [x] systemd unit file — Task 15
- [x] Justfile with all targets — Task 15
- [x] .gitignore — Task 15
- [x] README — Task 15
- [x] All API endpoints from spec — Task 9
- [x] SSE event types from spec — Tasks 5, 8
- [x] Gruvbox Dark palette as CSS vars — Task 2
- [x] JetBrains Mono + Inter fonts — Task 2
- [x] lucide-react icons — Task 12
- [x] shadcn/ui components — Task 2
- [x] Recharts for charts — Task 13
- [x] Keyboard navigation (Escape to close drawer, Enter on cards) — Tasks 12, 13
- [x] Error resilience (graceful degradation) — Throughout
- [x] Config-driven (adding app = adding TOML block) — Task 3

### Placeholder Scan
- No TBD/TODO/fill-in-later patterns found
- All code blocks are complete implementations
- All file paths are exact

### Type Consistency
- `HealthStatus` used consistently across schemas.py, types/app.ts, and hooks
- `AppStatus` consistent across backend schemas and frontend types
- `SystemMetrics` consistent across backend and frontend
- `WidgetProps` interface matches what AppDrawer passes
- Widget registry keys match config.toml `widget` field values
- API endpoint paths match between router definitions and frontend api.ts
