# GruvBoard

Custom self-hosted homelab dashboard with real-time health monitoring, systemd integration, and a plugin-based widget system. Styled in Gruvbox Dark.

## Requirements

- Python 3.12+ (with `uv` package manager)
- Node.js 18+ (with `pnpm` package manager)
- systemd (for service management via D-Bus)
- Docker CLI with permission to list local containers when using Docker checks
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
- `health_url` — optional local base URL for probes and the Ollama widget
- `systemd_unit` — optional systemd service name for status and controls
- `docker_containers` — names of all containers required by this app
- `widget` — widget type (`generic`, `ollama`, `caddy`, or custom)
- `category` — grouping category
- `tags` — searchable tags

### Docker monitoring

GruvBoard reads container state once per polling cycle with `docker ps -a`.
Each listed container must be running and pass its Docker health check if
one is defined. HTTP checks still run for apps whose containers are ready.
When the Docker CLI is unavailable, a passing HTTP check shows as degraded.

For a service without HTTP, use `health_method = "DOCKER"`. This requires
a Docker health check on each listed container. PostgreSQL uses its existing
`pg_isready` check and links to Portainer. Search by container name to find
the corresponding app. Docker monitoring provides no start or stop actions.

On this machine Docker stores its data under `/mnt/ai-storage/cachyos/docker`.
Compose files live in sibling directories. Docker waits for the storage
mount through `docker.service.d/ai-storage.conf`. The Ollama container owns
loopback port 11434. Keep the native `ollama.service` disabled. Open WebUI
runs under systemd and connects to PostgreSQL using `postgresql+psycopg://`.
Restart `gruvboard.service` after changing `config.toml`.

## Architecture

- **Backend:** FastAPI + uvicorn (async), psutil, dbus-next, httpx, aiosqlite
- **Frontend:** React 18 + TypeScript, Vite, Tailwind CSS (Gruvbox), shadcn/ui, Recharts
- **Data:** SQLite for health check history and metrics snapshots
- **Real-time:** SSE (Server-Sent Events) for live updates
- **systemd:** D-Bus integration for native service status and control

## Upstream

Backend listens on `127.0.0.1:9500`. Configure your reverse proxy (e.g., Caddy) to proxy to this address.
