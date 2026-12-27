# AUREON OS — Architecture

This document maps the current source tree after the `refactor/audit` remediation. It describes what exists on disk and how components interact. It is not a claim that an ISO was built or booted; see [`VERIFICATION.md`](VERIFICATION.md) for executed checks.

## 1. Build and runtime model

```text
auto/config ──► lb config ──► lb build ──► ISO + SHA256
   │                                            │
   │                                            ├─ config/package-lists/*.chroot
   │                                            ├─ config/hooks/{normal,live}/
   │                                            ├─ config/includes.chroot/
   │                                            ├─ config/includes.binary/
   │                                            └─ config/bootloaders/
   └─► release-clean.sh (optional, post-build)
```

- `build.sh` is automation, not configuration. It resolves CLI options, checks dependencies, optionally runs `lb clean`, calls `auto/config`, runs `lb build`, names the ISO, writes the checksum, and optionally invokes `release-clean.sh`.
- `auto/config` is the live-build configuration source of truth. It uses hardcoded AUREON OS identity values and forwards CLI overrides for distribution, name, and ISO volume.
- `config/common`, `config/binary`, `config/chroot`, `config/bootstrap`, and `config/source` are generated `lb config` snapshots. Do not edit them by hand; `auto/config` regenerates them.
- `binary/`, `chroot/`, `cache/`, `.build/`, and `logs/` are generated outputs.

## 2. Directory map

| Path | Role | Source / generated |
|---|---|---|
| `auto/config` | `lb config` invocation: suite `trixie`, `amd64` only, archive areas, boot parameters, ISO metadata, no Debian Installer | Source |
| `auto/clean` | Thin `lb clean` wrapper | Source |
| `config/package-lists/aureon.list.chroot` | Main package set: GNOME, GDM3, Calamares, Plymouth, Firefox ESR, fonts, security/networking tools, Flatpak, guest utilities | Source |
| `config/package-lists/live.list.chroot` | Live-boot/live-config packages | Source |
| `config/hooks/normal/` | Build-time chroot hooks: sudo, launcher, mtab, locales, apt caches, reproducibility cleanup, branding cleanup, wallpaper cleanup | Source |
| `config/hooks/live/` | Later chroot-stage hooks: Plymouth, GDM, local `.deb` install, Fluent themes, services, dconf compile | Source |
| `config/includes.chroot/` | Runtime files: dconf databases, Calamares config/branding, skel, systemd units, wallpapers, logo, Plymouth theme, shell extensions | Source |
| `config/includes.chroot/usr/share/gnome-shell/extensions/` | 29 bundled extensions; 17 are enabled by dconf | Source |
| `config/includes.binary/boot/grub/grub.cfg` | Live ISO GRUB menu | Source |
| `config/bootloaders/` | GRUB theme and Syslinux/Isolinux menu fragments | Source |
| `build.sh`, `release-clean.sh` | Build and maintenance automation | Source |
| `docs/` | Architecture, build, hooks, installer, desktop, and verification documentation | Source |
| `tests/` | Static validation helpers | Source |
| `PROJECT_STATE.md` | Session continuity: verified state, decisions, open issues | Source |
| `applications.png`, `desktop.png` | Repository screenshots | Source |

Empty live-build placeholder directories (`apt/`, `archives/`, `debian-installer/`, `preseed/`, `rootfs/`, `packages/`, `packages.binary/`, `packages.chroot/`, `includes.installer/`, `includes.source/`) are retained because live-build expects the layout; they carry no custom configuration.

## 3. Hook responsibilities and ordering

Hooks are executable scripts named `NNNN-name.hook.chroot`. Lower numbers run first; normal-stage hooks run before live-stage hooks. Both stages execute inside the build chroot.

### Key normal hooks

| Hook | Responsibility |
|---|---|
| `0400-default-user-sudo` | Adds the configured live user to sudo |
| `0450-remove-old-calamares-launcher` | Removes obsolete launcher filenames |
| `0500-calamares-launcher` | Creates `/usr/share/applications/install-aureonos.desktop` and icon |
| `1000`–`1020` | mtab symlink, cryptsetup initramfs support, locale generation |
| `5000`–`5050` | apt/xapian/GLX/plocate/NVIDIA caches, dracut configuration |
| `8000`–`8110` | Reproducibility cleanup: logs, machine IDs, host keys, temp files, udev rules |
| `9000`–`9020` | Cache removal: GNOME icons, Python bytecode, man pages |
| `9985` | `/tmp` mount hardening |
| `9990` | Removes firmware installer entries |
| `9995` | Removes Debian branding |
| `9997` | Marks the installer launcher trusted with `gio` |
| `9999` | Removes stock GNOME wallpapers |

### Key live hooks

| Hook | Responsibility |
|---|---|
| `0011-set-plymouth-theme` | Sets the AUREON Plymouth theme and rebuilds initramfs |
| `0012-set-display-manager` | Enables GDM |
| `9700-install-custom-packages` | Installs local `.deb` packages from `/usr/local/share/aureon/packages/` |
| `9800-aureon-theme` | Installs commit-pinned Fluent GTK/icon/cursor themes, verifies the pinned HEADs, overrides AUREON vendor emblem/icon/GDM logo |
| `98-*` | Lightweight startup, zsh default, service stripping |
| `99-*` | Flatpak, cleanup timer, memory cleanup, USBGuard |
| `9998-aureon-terminal-profile` | Terminal profile defaults |
| `9999-aureon-compile-dconf` | Compiles dconf databases last, after themes exist |

### Critical dependencies

```text
9800 theme install ──► 9999 dconf compile
0500 launcher create ──► 9997 trust launcher ──► Calamares shellprocess cleanup
0011 Plymouth theme ──► initramfs ──► boot splash
```

The duplicate live-stage `9997` trust hook and `0090` initramfs hook were removed; one copy of each responsibility remains.

## 4. Identity and desktop configuration flow

- All identity values (AUREON OS, aureonos, 1.0) are hardcoded directly in configuration files; no template substitution or identity abstraction layer is used.
- `config/includes.chroot/etc/dconf/db/local.d/` contains the user-system defaults; `gdm.d/` contains login-screen defaults. `profile/user` and `profile/gdm` select those databases.
- `config/includes.chroot/etc/dconf/db/local.d/00-aureon-extensions` is the single enabled-extension list; per-extension settings live in `10-*` files.
- AUREON wallpapers are under `/usr/share/backgrounds/aureon/`; authoritative logo assets are under `/usr/share/aureonos/assets/` and are installed mode `0644`.
- Branding integration: GNOME Settings > About reads Debian's compile-time vendor emblem path `/usr/share/icons/vendor/scalable/emblems/emblem-vendor.svg`, overridden by `9800-aureon-theme.hook.chroot`; `os-release` declares `LOGO=aureon-logo`, installed into `hicolor`/Fluent icon themes; GDM reads `gdm.d/00-aureon-login` and `/etc/gdm3/greeter.dconf-defaults`; ArcMenu points at `/usr/share/aureonos/assets/logo.svg`; the installer launcher uses `hicolor/scalable/apps/install-aureon.svg`.
- Plymouth defaults to `Theme=aureon` in `/etc/plymouth/plymouthd.conf`; the theme source is under `/usr/share/plymouth/themes/aureon/` and loads PNG assets only (SVG is not supported by Plymouth's image loader). `scripts/generate-plymouth-pngs.py` renders those PNGs from the authoritative SVGs.
- GRUB live-menu branding is in `config/bootloaders/` and `config/includes.binary/boot/grub/grub.cfg`.

## 5. Calamares flow

Configuration root: `config/includes.chroot/etc/calamares/`.

| File | Role |
|---|---|
| `settings.conf` | Module search paths and Show/Exec sequences |
| `modules/unpackfs.conf` | Copies `/run/live/medium/live/filesystem.squashfs` to the target |
| `modules/users.conf` | User groups, sudo, Zsh default shell, no root password |
| `modules/displaymanager.conf` | Configures GDM only (`displaymanagers: [gdm]`) |
| `modules/plymouthcfg.conf` | Sets the AUREON splash on the target |
| `modules/shellprocess.conf` | Runs `remove-installer-launcher.sh` with `dontChroot: true` |
| `modules/welcome.conf`, `mount.conf`, `fstab.conf`, `machineid.conf`, `bootloader.conf`, `finished.conf` | Remaining install steps |
| `branding/aureon/` | `branding.desc`, `show.qml`, SVG logo/slides, stylesheet |

The cleanup script at `config/includes.chroot/usr/local/lib/calamares/remove-installer-launcher.sh` removes the generated launcher, skel copy, and hicolor icon from `/target` before unmount.

Only `/etc/calamares/branding/aureon/` is shipped; upstream `/usr/share/calamares/branding/default/` remains available as a fallback. See [`CALAMARES.md`](CALAMARES.md).

## 6. Custom applications and services

- `usr/local/bin/` contains the system cleanup helper and Tor helper. The dead `install-extensions.sh` script was removed in the earlier remediation.
- systemd units under `etc/systemd/system/` and `etc/systemd/user/` implement cleanup timers and memory cleanup; no first-login installer shortcut service exists in the current tree.

## 7. Duplication and simplification status

| Area | Current decision |
|---|---|
| Identity values | Hardcoded in configuration files; no abstraction layer |
| Trust/initramfs hooks | Duplicates removed; one implementation per responsibility |
| Plymouth theme | Single default in `plymouthd.conf`; one theme-setting hook |
| Dconf appearance command | Dangling `aureonos-appearance` replaced with `gnome-tweaks` |
| Personal `/home/...` paths | Removed from shipped config |
| Legacy `config/chroot_local-includes/` | Removed; live-build uses `config/includes.chroot/` |
| Calamares branding | Single copy under `etc/calamares/branding/aureon` (`settings.conf` precedence); no duplicate under `usr/share/` |
| Bundled extensions | 29 shipped, 17 enabled; unused ones retained until a package-size review is performed |
| Generated `config/*` snapshots | Kept as live-build artifacts; `auto/config` remains authoritative |

## 8. Known open issues

- No ISO build, QEMU boot, or Calamares install has been executed in this environment; tool and privilege limitations are documented in [`VERIFICATION.md`](VERIFICATION.md).
- Runtime appearance in a live GNOME session (About/GDM/ArcMenu/installer icon, Plymouth animation, extension defaults) and a clean Calamares install remain unverified; only static/XML/permission/configuration checks were run.
- Generated `chroot/`, `binary/`, and `cache/` artifacts predate the latest source fixes and require a rebuild before runtime validation.
- No GitHub Actions workflow is present; the orphan npm publishing template was removed because it had no root `package.json` or build integration.

Decisions already applied: `amd64` is the only supported architecture (other values are rejected), the AUREON palette is aligned to `#D90429` / `#16A34A` / `#101820` / `#F8FAFC`, and Security Center was removed from the image (no source or packaged artifact shipped).
