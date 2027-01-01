# GruvBoard — Homelab Dashboard

set dotenv-load

project_dir := justfile_directory()
frontend_dir := project_dir / "frontend"

# Development: run backend with hot reload
dev-backend:
    uv run uvicorn backend.main:app --host 127.0.0.1 --port 9500 --reload

# Development: run frontend Vite dev server
dev-frontend:
    cd {{frontend_dir}} && pnpm dev

# Build frontend for production
build-frontend:
    cd {{frontend_dir}} && pnpm build

# Copy built frontend to backend static dir
build: build-frontend
    rm -rf backend/static
    cp -r {{frontend_dir}}/dist backend/static

# Install all dependencies
install:
    uv sync
    cd {{frontend_dir}} && pnpm install

# Run backend tests
test:
    uv run pytest -v

# Lint backend
lint-backend:
    uv run ruff check backend/ tests/

# Lint frontend
lint-frontend:
    cd {{frontend_dir}} && pnpm exec tsc -b && pnpm lint

# Lint all
lint: lint-backend lint-frontend

# Build and install the desktop app and its user service
install-app: build
    ./desktop/install.sh install

# Remove the desktop app and its service; keeps config and data
uninstall-app:
    ./desktop/install.sh uninstall

# Check service status
status:
    systemctl --user status gruvboard

# Follow the service log
logs:
    journalctl --user -u gruvboard -f
