# AUREON OS — Desktop Configuration

## Overview

GNOME settings are applied from system dconf databases installed by `config/includes.chroot/etc/dconf/`, then compiled during the build by `9999-aureon-compile-dconf.hook.chroot`. Settings reach both the live session and installed system through the chroot/squashfs.

No live desktop session was started in the verification environment; see [`VERIFICATION.md`](VERIFICATION.md).

## Configuration layers

### 1. dconf databases

| Database | Profile | Applies to | Sources |
|---|---|---|---|
| `local` | `user` | All users | `etc/dconf/db/local.d/` |
| `gdm` | `gdm` | Login screen | `etc/dconf/db/gdm.d/00-aureon-login` |

Profiles:

```text
/etc/dconf/profile/user: user-db:user, system-db:local
/etc/dconf/profile/gdm:  user-db:user, system-db:gdm
```

`local.d/` contains:

- `00-aureon-extensions` — single enabled-extension list (17 UUIDs)
- `01-aureon-defaults` — full-path GSettings defaults (interface, background, shell, app folders, keybindings)
- `10-*` — per-extension settings for the enabled extensions
- `10-lockscreen-extension` — lockscreen background folder (empty default; no machine path)

All identity values are hardcoded in configuration files; no template substitution is used.

### 2. User skeleton (`/etc/skel`)

Current files:

- `.bashrc`, `.zshrc`
- `.config/autostart/evolution-data-server.desktop`, `.config/autostart/gnome-software-service.desktop` (disabled entries)
- `.config/gtk-3.0/settings.ini`, `.config/gtk-4.0/settings.ini`
- `.config/fastfetch/` configuration
- `.config/tiling-assistant/` layouts

The previous machine-specific GTK bookmarks file was removed because it pointed at another user's home directory. GNOME Files still shows the standard XDG places.

`.zshrc` adds `$HOME/.local/bin` to `PATH` instead of a builder-specific path.

### 3. Autostart and services

- `/etc/xdg/autostart/aureonos-welcome.desktop` launches `/usr/bin/aureonos-welcome` in GNOME.
- systemd units: `aureon-cleanup.timer`, `aureon-cleanup.service`, `clear-memory.service`.
- No first-login installer-shortcut service exists in the current tree.

## Themes and wallpapers

`9800-aureon-theme.hook.chroot` installs and verifies:

| Component | Installed name | dconf key |
|---|---|---|
| GTK theme (dark) | `Fluent-red-Dark` | `gtk-theme` |
| Icon theme | `Fluent-red` | `icon-theme` |
| Cursor theme | `Fluent-cursors` | `cursor-theme` |

The hook also installs light GTK variants and keeps only the Fluent-red family plus the Fluent cursor themes, and it pins the upstream Fluent GTK/icon repositories to verified tags/commits before installing. `9999-aureon-compile-dconf.hook.chroot` runs last so compiled defaults reference installed themes.

Wallpapers:

- `/usr/share/backgrounds/aureon/dark.png`
- `/usr/share/backgrounds/aureon/light.png`

`01-aureon-defaults` sets the desktop and screensaver pictures; `00-aureon-login` and `/etc/gdm3/greeter.dconf-defaults` set the GDM logo to `/usr/share/aureonos/assets/logo.svg` and the dark wallpaper. Fluent-red's generic `distributor-logo.svg` and Debian's compiled GNOME About vendor emblem are overridden with the AUREON logo by `9800-aureon-theme.hook.chroot`; `os-release` declares `LOGO=aureon-logo`, installed under `hicolor/scalable/apps`. ArcMenu's `menu-button-icon` points directly at `/usr/share/aureonos/assets/logo.svg`, which is mode `0644` so the live user can read it.

AUREON identity colors are `#D90429` (red), `#16A34A` (green), `#101820` (dark), and `#F8FAFC` (light). GNOME uses the named accent `red`; Calamares and GRUB use the hex palette.

## GNOME Shell extensions

29 extension directories are bundled under `/usr/share/gnome-shell/extensions/`; the following 17 are enabled by `00-aureon-extensions`:

```text
appindicatorsupport@rgcjonas.gmail.com
arcmenu@arcmenu.com
blur-my-shell@aunetx
burn-my-windows@schneegans.github.com
caffeine@patapon.info
clipboard-indicator@tudmotu.com
dash-to-panel@jderose9.github.com
date-menu-formatter@marcinjakubowski.github.com
gsconnect@andyholmes.github.io
gtk4-ding@smedius.gitlab.com
just-perfection-desktop@just-perfection
lockscreen-extension@pratap.fastmail.fm
perfect-fit@ryliov.work.com
quick-settings-tweaks@qwreey
tiling-assistant@leleat-on-github
user-theme@gnome-shell-extensions.gcampax.github.com
window-switcher@tbepdb
```

The dangling `ding@rastersoft.com` entry was removed; `gtk4-ding@smedius.gitlab.com` is the shipped implementation. Per-extension keys are split into `10-*` files; ArcMenu and dash-to-panel settings live in their own `10-*` fragments and `01-aureon-defaults`.

## Interface defaults

- Fonts: Inter 10 (UI), JetBrains Mono 10 (monospace).
- Color scheme: `prefer-dark`.
- Favorites: Terminal, Nautilus, Firefox ESR, Text Editor.
- Window buttons: right-side minimize/maximize/close.
- Night light: enabled with manual schedule.
- Tiling Assistant provides Super+arrow/keypad layouts; GNOME edge tiling is disabled.

## Live vs installed users

| | Live user | Installed user |
|---|---|---|
| Username | `aureon` from `bootappend-live` | Chosen in Calamares |
| Home | `/home/aureon` | `/home/<username>` |
| Skeleton | Copied by live-config | Copied by Calamares `users` |
| dconf | System `local` database | Same database copied via `unpackfs` |
| Autologin | Enabled for live session | Not enabled by Calamares |

## Customization

1. Change theme defaults in `local.d/01-aureon-defaults` and `gdm.d/00-aureon-login` (plus `/etc/gdm3/greeter.dconf-defaults` for the greeter).
2. Change the enabled extension set only in `local.d/00-aureon-extensions`; add per-extension keys in a matching `10-*` file.
3. Replace wallpaper files under `/usr/share/backgrounds/aureon/`.
4. Rebuild, then verify inside a booted session.

## Static verification

```bash
dconf compile /tmp/aureon-local.db config/includes.chroot/etc/dconf/db/local.d
grep -o "'[^']*'" config/includes.chroot/etc/dconf/db/local.d/00-aureon-extensions | wc -l
```

Runtime verification commands (`gsettings get ...`, `gio info`, extension list) require a booted GNOME session and are listed as untested in [`VERIFICATION.md`](VERIFICATION.md).
