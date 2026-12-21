# AUREON OS — Architecture

This document maps the current source tree after the `refactor/audit` remediation. It describes what exists on disk and how components interact. It is not a claim that an ISO was built or booted; see [`VERIFICATION.md`](VERIFICATION.md) for executed checks.

## 1. Build and runtime model

```text
config/project.conf
        │ identity, version, base distribution
        ▼
build.sh ──► auto/config ──► lb config ──► lb build ──► ISO + SHA256
   │                                            │
   │                                            ├─ config/package-lists/*.chroot
   │                                            ├─ config/hooks/{normal,live}/
   │                                            ├─ config/includes.chroot/
   │                                            ├─ config/includes.binary/
   │                                            └─ config/bootloaders/
   └─► release-clean.sh (optional, post-build)
```

- `build.sh` is automation, not configuration. It resolves CLI options, checks dependencies, optionally runs `lb clean`, calls `auto/config`, runs `lb build`, names the ISO, writes the checksum, and optionally invokes `release-clean.sh`.
- `auto/config` is the live-build configuration source of truth. It sources `config/project.conf` and forwards CLI overrides for distribution, name, and ISO volume.
- `config/common`, `config/binary`, `config/chroot`, `config/bootstrap`, and `config/source` are generated `lb config` snapshots. Do not edit them by hand; `auto/config` regenerates them.
- `binary/`, `chroot/`, `cache/`, `.build/`, and `logs/` are generated outputs.

## 2. Directory map

| Path | Role | Source / generated |
|---|---|---|
| `auto/config` | `lb config` invocation: suite `trixie`, `amd64` default, archive areas, boot parameters, ISO metadata, no Debian Installer | Source |
| `auto/clean` | Thin `lb clean` wrapper | Source |
| `config/project.conf` | Canonical `PROJECT_NAME`, `PROJECT_ID`, `PROJECT_USERNAME`, `PROJECT_VERSION`, `BASE_DISTRIBUTION` | Source |
| `config/package-lists/aureon.list.chroot` | Main package set: GNOME, GDM3, Calamares, Plymouth, Firefox ESR, fonts, security/networking tools, Flatpak, guest utilities | Source |
| `config/package-lists/live.list.chroot` | Live-boot/live-config packages | Source |
| `config/hooks/normal/` | 32 build-time chroot hooks: sudo, launcher, mtab, locales, apt caches, reproducibility cleanup, branding cleanup, wallpaper cleanup | Source |
| `config/hooks/live/` | 17 later chroot-stage hooks: project-config refresh, placeholder substitution, Plymouth, GDM, local `.deb` install, Fluent themes, services, dconf compile | Source |
| `config/includes.chroot/` | 1,249 runtime files: dconf databases, Calamares config/branding, skel, systemd units, wallpapers, logo, Plymouth theme, shell extensions, Security Center `.deb` | Source |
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
| `0500-calamares-launcher` | Creates `/usr/share/applications/install-${PROJECT_ID}.desktop` and icon |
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
| `0005-copy-project-config` | Refreshes `/etc/aureon/project.conf` from `/live-build/config/project.conf` |
| `0010-project-identity-substitution` | Replaces `@PROJECT_*@` placeholders in `.in`/`.template` files |
| `0010-disable-kexec-tools`, `0050-disable-sysvinit-tmpfs` | Debconf and legacy tmpfs adjustments |
| `0011-set-plymouth-theme` | Sets the AUREON Plymouth theme and rebuilds initramfs |
| `0012-set-display-manager` | Enables GDM |
| `9700-install-custom-packages` | Installs local `.deb` packages from `/usr/local/share/aureon/packages/` |
| `9800-aureon-theme` | Installs and verifies Fluent GTK/icon/cursor themes |
| `98-*` | Lightweight startup, zsh default, service stripping |
| `99-*` | Flatpak, cleanup timer, memory cleanup, USBGuard |
| `9998-aureon-terminal-profile` | Terminal profile defaults |
| `9999-aureon-compile-dconf` | Compiles dconf databases last, after themes exist |

### Critical dependencies

```text
0005 project config ──► 0010 placeholder substitution ──► dconf/Calamares/GDM
9800 theme install ──► 9999 dconf compile
0500 launcher create ──► 9997 trust launcher ──► Calamares shellprocess cleanup
0011 Plymouth theme ──► initramfs ──► boot splash
```

The duplicate live-stage `9997` trust hook and `0090` initramfs hook were removed; one copy of each responsibility remains.

## 4. Identity and desktop configuration flow

- `config/project.conf` is the canonical identity table.
- `0005-copy-project-config.hook.chroot` makes it available at `/etc/aureon/project.conf`.
- `0010-project-identity-substitution.hook.chroot` substitutes `@PROJECT_NAME@`, `@PROJECT_ID@`, `@PROJECT_USERNAME@`, `@PROJECT_VERSION@`, and related values in shipped templates.
- `config/includes.chroot/etc/dconf/db/local.d/` contains the user-system defaults; `gdm.d/` contains login-screen defaults. `profile/user` and `profile/gdm` select those databases.
- `config/includes.chroot/etc/dconf/db/local.d/00-aureon-extensions` is the single enabled-extension list; per-extension settings live in `10-*` files.
- AUREON wallpapers are under `/usr/share/backgrounds/aureon/`; logo assets are under `/usr/share/aureonos/assets/`.
- Plymouth defaults to `Theme=aureon` in `/etc/plymouth/plymouthd.conf`; the theme source is under `/usr/share/plymouth/themes/aureon/`.
- GRUB live-menu branding is in `config/bootloaders/` and `config/includes.binary/boot/grub/grub.cfg`.

## 5. Calamares flow

Configuration root: `config/includes.chroot/etc/calamares/`.

| File | Role |
|---|---|
| `settings.conf` | Module search paths and Show/Exec sequences |
| `modules/unpackfs.conf` | Copies `/run/live/medium/live/filesystem.squashfs` to the target |
| `modules/users.conf` | User groups, sudo, Zsh default shell, no root password |
| `modules/displaymanager.conf` | Display-manager candidates including GDM |
| `modules/plymouthcfg.conf` | Sets the AUREON splash on the target |
| `modules/shellprocess.conf` | Runs `remove-installer-launcher.sh` with `dontChroot: true` |
| `modules/welcome.conf`, `mount.conf`, `fstab.conf`, `machineid.conf`, `bootloader.conf.in`, `finished.conf` | Remaining install steps |
| `branding/aureon/` | `branding.desc.in`, `show.qml.in`, logo/welcome images, stylesheet |

The cleanup script at `config/includes.chroot/usr/local/lib/calamares/remove-installer-launcher.sh` removes the generated launcher, skel copy, and hicolor icon from `/target` before unmount.

Branding is also present under `config/includes.chroot/usr/share/calamares/branding/aureon/`; its role is consolidated in [`CALAMARES.md`](CALAMARES.md).

## 6. Custom applications and services

- AUREON Security Center is shipped as `config/includes.chroot/usr/local/share/aureon/packages/aureon-security-center_1.0.0_all.deb`. Its source is not in this repository.
- `usr/local/bin/` contains the system cleanup helper, Tor helper, and a legacy `install-extensions.sh`. The latter has no build/runtime references and is retained pending an explicit removal decision.
- systemd units under `etc/systemd/system/` and `etc/systemd/user/` implement cleanup timers and memory cleanup; no first-login installer shortcut service exists in the current tree.

## 7. Duplication and simplification status

| Area | Current decision |
|---|---|
| Identity values | Centralized in `config/project.conf`; chroot copy refreshed at build time |
| Trust/initramfs hooks | Duplicates removed; one implementation per responsibility |
| Plymouth theme | Single default in `plymouthd.conf`; one theme-setting hook |
| Dconf appearance command | Dangling `@PROJECT_ID@-appearance` replaced with `gnome-tweaks` |
| Personal `/home/...` paths | Removed from shipped config |
| Legacy `config/chroot_local-includes/` | Removed; live-build uses `config/includes.chroot/` |
| Calamares branding | Duplicated under `etc/` and `usr/share/`; kept until an install test confirms which path Calamares loads |
| Bundled extensions | 29 shipped, 17 enabled; unused ones retained until a package-size review is performed |
| Generated `config/*` snapshots | Kept as live-build artifacts; `auto/config` remains authoritative |

## 8. Known open issues

- No ISO build, QEMU boot, or Calamares install has been executed in this environment; tool and privilege limitations are documented in [`VERIFICATION.md`](VERIFICATION.md).
- `arm64` is not supported despite older documentation; docs now state `amd64`, `i386`, and `armhf`.
- Branding color consistency is being reconciled with `#D90429` / `#16A34A`.
- No GitHub Actions workflow is present; the orphan npm publishing template was removed because it had no root `package.json` or build integration.
- Security Center source is unavailable; only the built `.deb` is present.
