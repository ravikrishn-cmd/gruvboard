#!/usr/bin/env bash
# Installs GruvBoard for the current user. Run it through `just install-app`, which builds the
# frontend first. Safe to run again to upgrade: existing config and data are kept.
set -euo pipefail

repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
app_id="home.gruvboard.GruvBoard"
bin_dir="$HOME/.local/bin"
data_home="${XDG_DATA_HOME:-$HOME/.local/share}"
config_home="${XDG_CONFIG_HOME:-$HOME/.config}"
data_dir="$data_home/gruvboard"
config_dir="$config_home/gruvboard"
unit_dir="$config_home/systemd/user"
desktop_file="$data_home/applications/$app_id.desktop"
icon_file="$data_home/icons/hicolor/scalable/apps/$app_id.svg"

fail() { echo "error: $*" >&2; exit 1; }

refresh_caches() {
    update-desktop-database "$data_home/applications" 2>/dev/null || true
    gtk4-update-icon-cache -qtf "$data_home/icons/hicolor" 2>/dev/null || true
}

uninstall() {
    systemctl --user disable --now gruvboard.service || true
    rm -f "$unit_dir/gruvboard.service" "$bin_dir/gruvboard" "$desktop_file" "$icon_file"
    systemctl --user daemon-reload
    uv tool uninstall gruvboard || true
    refresh_caches
    echo "GruvBoard removed. Kept: $config_dir and $data_dir"
}

check_requirements() {
    [[ -f "$repo/backend/static/index.html" ]] || fail "frontend not built; run 'just install-app'"
    /usr/bin/python3 -c '
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("WebKit", "6.0")' 2>/dev/null ||
        fail "missing system packages; run: sudo pacman -S --needed python-gobject gtk4 libadwaita webkitgtk-6.0"
    # Both services use the same port, and the database must not change while it is copied.
    if systemctl is-active --quiet gruvboard.service; then
        fail "the old system service is running; run: sudo systemctl disable --now gruvboard"
    fi
}

# Copies through a temporary name, so an interrupted copy is never mistaken for a finished one.
migrate_data() {
    mkdir -p "$config_dir" "$data_dir"
    if [[ ! -e "$config_dir/config.toml" ]]; then
        cp "$repo/config.toml" "$config_dir/config.toml"
        echo "Copied config to $config_dir/config.toml"
    fi
    if [[ ! -e "$data_dir/gruvboard.db" && -e "$repo/data/gruvboard.db" ]]; then
        rm -f "$data_dir/gruvboard.db.new"
        /usr/bin/python3 - "$repo/data/gruvboard.db" "$data_dir/gruvboard.db.new" <<'PY'
import sqlite3
import sys

source = sqlite3.connect(sys.argv[1])
source.execute("VACUUM INTO ?", (sys.argv[2],))
source.close()
PY
        mv "$data_dir/gruvboard.db.new" "$data_dir/gruvboard.db"
        echo "Copied history to $data_dir/gruvboard.db"
    fi
}

install_app() {
    check_requirements
    migrate_data
    # Use the tested versions from uv.lock, and a uv-managed Python, which a system upgrade
    # cannot replace underneath the installed app.
    local constraints
    constraints="$(mktemp)"
    uv export --project "$repo" --frozen --no-dev --no-emit-project --no-hashes -q -o "$constraints"
    uv tool install --force --reinstall --python-preference only-managed --python 3.14 \
        --constraints "$constraints" "$repo"
    rm -f "$constraints"
    install -Dm755 "$repo/desktop/gruvboard" "$bin_dir/gruvboard"
    install -Dm644 "$repo/frontend/public/favicon.svg" "$icon_file"
    mkdir -p "$unit_dir" "$data_home/applications"
    sed "s|@BIN_DIR@|$bin_dir|g" "$repo/desktop/$app_id.desktop.in" > "$desktop_file"
    sed "s|@BIN_DIR@|$bin_dir|g" "$repo/desktop/gruvboard.service.in" > "$unit_dir/gruvboard.service"
    refresh_caches
    systemctl --user daemon-reload
    systemctl --user enable gruvboard.service
    systemctl --user restart gruvboard.service
    echo "GruvBoard installed. Open it from the app library, then pin it to the dock."
}

case "${1:-install}" in
    install) install_app ;;
    uninstall) uninstall ;;
    *) fail "usage: $0 [install|uninstall]" ;;
esac
