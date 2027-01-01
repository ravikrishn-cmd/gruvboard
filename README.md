# GruvBoard

Custom self-hosted homelab dashboard with real-time health monitoring, systemd integration, and a plugin-based widget system. Styled in Gruvbox Dark.

## Requirements

- Python 3.14 (managed by `uv`)
- Node.js 22+ (with `pnpm` package manager)
- GTK 4, libadwaita, PyGObject and WebKitGTK 6 for the desktop window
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

### Install the desktop app

```bash
sudo pacman -S --needed python-gobject gtk4 libadwaita webkitgtk-6.0
sudo systemctl disable --now gruvboard   # only if the old system service is installed
just install-app
```

Open GruvBoard from the app library, then right-click its dock icon to pin it. Run
`just install-app` again to upgrade, and `just uninstall-app` to remove it. Both keep your
config and history.

The dashboard runs as a user service, so it keeps recording when the window is closed. To keep it
running while you are logged out, enable lingering: `loginctl enable-linger`.

- Config: `~/.config/gruvboard/config.toml` (copied from the repo on first install)
- History: `~/.local/share/gruvboard/gruvboard.db`
- Status and log: `just status`, `just logs`

A source checkout (`just dev-backend`) uses `config.toml` and `data/` in the repo instead.

## Configuration

Edit `config.toml` to add/remove monitored apps, then restart the service with
`systemctl --user restart gruvboard`. Each `[[apps]]` block defines:

- `id` — unique identifier
- `name` — display name
- `icon` — any lucide icon name in kebab-case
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

## Architecture

- **Backend:** FastAPI + uvicorn (async), psutil, dbus-next, httpx, aiosqlite
- **Frontend:** React 19 + TypeScript, Vite, Tailwind CSS (Gruvbox), shadcn/ui, Recharts
- **Data:** SQLite for health check history and metrics snapshots
- **Real-time:** SSE (Server-Sent Events) for live updates
- **systemd:** D-Bus integration for native service status and control

- **Desktop:** GTK 4 + WebKitGTK window (`desktop/gruvboard`) around the same web UI

## Access and security

The backend listens on `127.0.0.1:9500` (`host` and `port` in `config.toml`) and has no login.

- Requests with an unknown `Host` are refused. Add reverse proxy domains to `allowed_hosts`.
- Service controls work only when opened directly on this machine. Access through a reverse proxy
  is read-only.
- State-changing requests need an `X-GruvBoard` header, so other websites cannot send them.
