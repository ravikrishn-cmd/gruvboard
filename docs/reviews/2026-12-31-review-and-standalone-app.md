# GruvBoard review, fixes and standalone app

Review date: 2026-12-31. Branch: `feat/standalone-app`.
Boxes are ticked when the change is implemented and checked.

## 1. Bugs

- [x] **B1. Live systemd updates never arrive.** `systemd_monitor.py` calls `.get()` on a D-Bus
  `Variant`, which has only `.value`, so the handler raises on every signal. Read `.value`, and
  keep the last known state when a signal carries only one of `ActiveState` / `SubState`.
- [x] **B2. Failed service actions look successful.** The API answers HTTP 200 with
  `success: false` and the drawer ignores it. Return the real reason and show it.
- [x] **B3. Chart times are off by the UTC offset.** SQLite stores UTC without a zone and the
  browser parses it as local time. Return ISO 8601 with `Z`.
- [x] **B4. One slow app delays all others.** Checks run in sequence with a 10 s timeout each.
  Run them concurrently with a limit, and write each round in one transaction.
- [x] **B5. Stale values.** Response times are pushed only when the status changes; disks, load and
  uptime are never pushed. Push every health result and the full system metrics.
- [x] **B6. Connection handling.** The reconnect timer outlives the page component, state missed
  while disconnected is never refetched, and a failed first load is final.
- [x] **B7. Slow event subscribers go silent.** A subscriber with a full queue is removed but its
  stream stays open, so the page gets no more events and never reconnects. Drop the oldest
  message instead.

## 2. Security

- [x] **S1. Cross-site requests can control services.** Any web page can POST to
  `127.0.0.1:9500`. Require an `X-GruvBoard` header on state-changing requests (browsers will not
  send it cross-site without permission) and reject unknown `Host` names (DNS rebinding).
- [x] **S2. `gruvboard.home` has no login.** Service controls work only when opened directly on
  this machine. Requests through the proxy are read-only, and the UI hides the buttons.
- [x] **S3. Caddy admin API (outside this repo).** `/etc/caddy/Caddyfile` had `admin :2019`,
  which listened on every interface without a login. Changed to `admin localhost:2019` on
  2027-01-01. Caddy Manager still connects, because it uses host networking.

## 3. Performance and cleanup

- [x] **P1.** Store system metrics once per minute instead of every 5 s. Nothing reads them yet.
- [x] **P2.** SQLite: WAL mode, `(app_id, checked_at)` index, bounded history `limit`.
- [x] **P3.** Load only the needed Lucide icons, with a lazy fallback so any icon name in
  `config.toml` still works. Load the drawer and its charts on first use.
- [x] **P4.** Bundle the fonts instead of loading Google Fonts.
- [x] **P5.** `just lint` type-checked nothing (`tsc --noEmit` on a config with no files). Use
  `tsc -b`, add ESLint, fix its errors.
- [x] **P6.** Honour `host` and `port` from the config. Remove unused components, assets and
  dependencies, tracked bytecode, and stale README claims.

## 4. Standalone app

- [x] **A1. Package.** Build backend and a `gruvboard-server` command, with the built UI included.
  Installed with `uv tool install`, independent of this repo.
- [x] **A2. Standard paths.** Config in `~/.config/gruvboard/config.toml`, database in
  `~/.local/share/gruvboard/`. A source checkout keeps using the repo files.
- [x] **A3. User service** on port 9500, so the Caddy route keeps working. Runs from boot because
  lingering is enabled.
- [ ] **A4. Service actions** request interactive authorization, so the desktop can ask for a
  password. Fallback if that fails on COSMIC: a polkit rule limited to the configured units.
- [x] **A5. Desktop window** (`desktop/gruvboard`): GTK4 + WebKitGTK, single instance, starts the
  service if needed, remembers its size, opens app links in the default browser.
- [x] **A6. Dock entry and icon.** The `.desktop` file name matches the window's application ID.
- [x] **A7. `just install-app` / `just uninstall-app`.** Uninstall keeps config and data.

### Alternatives considered

- Chrome `--app` shortcut: least work, but it remains a Chrome window.
- Tauri: native binary, but adds a Rust build and also needs WebKitGTK.
- Electron: ships a whole browser for one page.

## 5. Verification

Done on this machine, with the installer run into a throwaway home directory:

- 70 backend tests, ruff, `tsc` and ESLint pass.
- The installed server reported all 20 apps healthy and subscribed to the 3 systemd units.
- A POST without the header and an unknown host got 403; the proxied domain reported read-only.
- The window waited for the server, loaded the dashboard, opened links externally, stayed a
  single window, showed the connection banner when the server died, and recovered.
- Main script went from 1,226 kB to 246 kB.

Confirmed on the real installation (2027-01-01): the user service is running and enabled, all 20
apps are healthy, the window opens, and `gruvboard.home` works through Caddy and is read-only.

Not tested yet:

- A4: the COSMIC password prompt for start/stop/restart. The code is in place.
- B1 with a real unit changing state (covered by unit tests only).
- Dock icon, pinning and an actual start at boot.

Found while testing: `dbus-next` is unmaintained and does not import on Python 3.15. The app is
pinned to Python 3.14; moving to `dbus-fast` would lift that limit.

## 6. Later ideas

Desktop notifications when an app goes down, tray icon, Docker start/stop, editing apps in the UI.
