# PROJECT_STATE

Keep this file short and factual. Update it at the end of every working session.

## Identity

- OS name: AUREON OS
- Tagline / purpose: Debian-based desktop for productivity, security work, and development
- Maintainer / repository owner: meherazhosensiam (from `origin` URL)
- Repository: https://github.com/meherazhosensiam/AureonOS.git
- Authoritative release state: `1.0.0 Initial Release` (`config/project.conf` version `1.0`)
- Identity colors: `#D90429` red, `#16A34A` green, `#101820` dark, `#F8FAFC` light

## Targets

- Debian release: `trixie` (Debian 13), from `config/project.conf` and `auto/config`
- Architecture(s): `amd64` default; `i386` and `armhf` accepted by `build.sh`/`auto/config`; `arm64` not supported
- Archive areas: `main contrib non-free-firmware non-free`
- Boot modes supported: BIOS (Syslinux live menu; GRUB i386-pc for installed systems via `grub-pc-bin`) + UEFI (GRUB EFI + `shim-signed`); Secure Boot runtime: UNVERIFIED
- Desktop: GNOME + GDM3
- Installer: Calamares, own configuration under `config/includes.chroot/etc/calamares/`; `calamares-settings-debian` is removed post-install
- GTK theme: Fluent (`Fluent-red-Dark`, light variant installed), cloned from upstream at build time; version/commit not pinned
- Cursor theme: Fluent-cursors
- Icon theme: Fluent-red
- Live user: `aureon` (from `bootappend-live` in `auto/config`)
- Debian Installer: disabled (`--debian-installer false`)

## Build environment

- Build host OS/version: Debian GNU/Linux 13 (trixie)
- live-build version: `1:20250505+deb13u1`
- Build command: `sudo ./build.sh`
- Available tools: `xorriso`, `mksquashfs`, `dconf`, `desktop-file-validate`, `apt-cache`
- Missing tools: `debootstrap`, `qemu-system-x86_64`, `shellcheck`
- Privileges: session user is not root; no passwordless sudo
- Typical build time / ISO size: UNKNOWN (no build executed here)

## Status

| Area | State | Notes |
|---|---|---|
| Baseline ISO boots (BIOS) | UNKNOWN | no ISO built or booted in this workspace |
| Baseline ISO boots (UEFI) | UNKNOWN | no ISO built or booted in this workspace |
| Calamares install works | UNKNOWN | config reviewed; no install test |
| Installed system boots | UNKNOWN | no install test |
| Theme defaults applied | Static verified | all 217 dconf keys match full `/org/gnome/...` paths/schema/type/range; no live session test |
| Branding | Static verified | Calamares/GRUB colors aligned; runtime appearance untested |
| Tool metapackages | N/A | curated package list, no metapackages |
| Package names | Verified | 105 unique names found in host apt index (incl. `grub-pc-bin`) |
| Static source checks | Passed | `./tests/static-checks.sh` re-run 2026-12-23: 216 dconf keys, 17 enabled Shell-48-compatible extensions, 5 self-contained Plymouth images, 105 apt package names, shell syntax, desktop entries, branding colors, no `/home/siam` paths |

## Decisions (append, never silently overwrite)

- 2026-12-21: Work in a writable copy (`/home/siyam/AureonOS-refactor`); original root-owned repository stays untouched.
- 2026-12-21: Preserve all pre-existing uncommitted changes as checkpoint commit `ff0b48f`; rollback tag `pre-refactor`.
- 2026-12-21: Apply all remediation areas in small, logically grouped commits on `refactor/audit`.
- 2026-12-21: Treat `1.0.0 Initial Release` as authoritative; align docs and tools to it.
- 2026-12-21: `arm64` is not supported; remove docs/help claims and reject it in dry-run validation.
- 2026-12-21: Preserve AUREON identity colors; align Calamares and GRUB branding to them.
- 2026-12-21: Keep duplicated AUREON Calamares branding in `etc/` and `usr/share/`; `settings.conf` documents `/etc` precedence and the second copy is a fallback.
- 2026-12-21: Keep the 12 shipped-but-disabled GNOME extensions; removal would reduce capabilities rather than complexity.
- 2026-12-21: Remove the orphan npm workflow, dead `chroot_local-includes` script, duplicate hooks, machine-specific paths, and dangling appearance command.
- 2026-12-22: Add `quiet splash` to live bootappend so Plymouth can render on live boot.
- 2026-12-22: Remove Security Center artifact, dconf references, and Security-Center-only python3-pip/pipx deps; remove dead `install-extensions.sh`.
- 2026-12-22: Restore installer desktop shortcut via `/etc/skel/Desktop/install-aureonos.desktop` (live user) and keep applications-menu launcher.
- 2026-12-22: Do not auto-enable USBGuard (no policy shipped) to avoid blocking USB input devices.
- 2026-12-22: Keep Calamares branding in `/etc/calamares/branding/aureon` (settings.conf precedence); removed duplicate shipped copy in `/usr/share/calamares/branding/`.
- 2026-12-22: Align bootloader splash assets to official dark wallpaper for branding consistency (readability to be verified in boot test).
- 2026-12-22: Include `grub-pc-bin` (not `grub-pc`, which conflicts with `grub-efi-amd64`) for Legacy BIOS GRUB installation; add a Calamares `grub-install` diagnostics wrapper that does not add `--force`.
- 2026-12-22: Restore GNOME extension config from `ff0b48f^:extensions/dconf-db/aureon.d/` only (no user data); use full `/org/gnome/...` dconf section paths, one `10-*` fragment per extension, and system dconf defaults that never override user preferences.
- 2026-12-22: Exclude `ding@rastersoft.com` (stub, not shipped) and machine-specific backup values (`siam-vmwarevirtualplatform`, `/home/siam/Downloads`, removed Security Center).
- 2026-12-22: Make the AUREON Plymouth theme self-contained inside `ImageDir` so Debian's initramfs hook copies all assets; pulse progress only until real boot progress arrives.

## Open issues

- [ ] No ISO build, QEMU boot, or Calamares installation has been executed; blocked by missing root/`debootstrap`/QEMU.
- [ ] Fluent theme repos are cloned at `HEAD` (`git clone --depth=1`); pin to a tag/commit for reproducibility.
- [ ] `displaymanager.conf` lists several display managers though only GDM is installed; validate against a real install before narrowing it.
- [ ] `shellcheck`, PyYAML, and a QML renderer are unavailable; those validations remain unrun.
- [ ] 12 bundled extensions are enabled=false; confirm whether they are intentional user options or removable image weight.
- [ ] Pre-existing WIP deleted `extensions/`, first-login service, and Debian Calamares branding; preserved as-is, not restored.
- [ ] Boot splash readability/animation on real BIOS+UEFI boot not verified (theme assets and initramfs behavior fixed statically only).
- [ ] Icon/accent/wallpaper defaults not verified in a running live/installed GNOME session (217 dconf keys validated against GSettings schemas).
- [ ] Desktop installer shortcut visibility not verified in a running live session (skel Desktop file added).
- [ ] Calamares BIOS/MBR, BIOS/GPT (BIOS Boot Partition), UEFI/GPT installs and installed-system boots not tested; no root/debootstrap/QEMU.
- [ ] `i386`/`armhf` architectures would need arch-specific GRUB package lists (amd64-only GRUB packages already used).

## Third-party sources

| Name | URL | Pinned version/commit | License | Used for |
|---|---|---|---|---|
| Fluent GTK theme | https://github.com/vinceliuice/Fluent-gtk-theme.git | UNVERIFIED (`--depth=1`, no pin). Tags available via `git ls-remote --tags <url>`; latest `2025-04-17` = `76f8112ff22d81b372f7081c4fad13e9a08227de` | upstream repo | GTK theme |
| Fluent icon/cursor theme | https://github.com/vinceliuice/Fluent-icon-theme.git | UNVERIFIED (`--depth=1`, no pin). Tags available via `git ls-remote --tags <url>`; latest `2025-02-26` = `e18d747d1ee0761e349caf290ee2c0405bf07851` | upstream repo | Icon and cursor themes |
| Calamares | Debian package `calamares` | suite version | upstream | Installer |
| GNOME Shell extensions | vendored under `config/includes.chroot/usr/share/gnome-shell/extensions/` | UNKNOWN per extension | upstream per extension | Desktop shell |

## Backup Recovery (this session)

- Source: Git history at `ff0b48f^:extensions/dconf-db/aureon.d/` (deleted by checkpoint commit `ff0b48f`).
- Recovered: `00-extensions` enabled-UUID list (18 UUIDs) and `10-*` per-extension dconf fragments.
- Restored in `config/includes.chroot/etc/dconf/db/local.d/`: `00-aureon-extensions` (17 shipped UUIDs) and `10-*` fragments.
- Excluded (machine-specific / not shipped): `ding@rastersoft.com` (not shipped; superseded by `gtk4-ding@smedius.gitlab.com`), `gsconnect` name `siam-vmwarevirtualplatform`, `lockscreen-extension` path `/home/siam/Downloads`, Security Center references, `blur-wallpaper@fthx` and `dash-in-panel@fthx` (not shipped).
- Not restored: `extensions/assets/`, `extensions/configs/exported/`, `extensions/reports/`, `extensions/schemas/` (reports, user data, exports, machine-specific assets).
- Original backup preserved in git history; not overwritten.

## Last session (2026-12-22)

- Goal: bootloader repair, GNOME extension configuration restoration/architecture, Plymouth boot animation fix, and system-wide cleanup.
- Result: all source fixes applied; extended static validation passed (`./tests/static-checks.sh`, `docs/IMPLEMENTATION_REPORT.md`).
- Not run: ISO build, QEMU/VMware BIOS/UEFI boot, Calamares install, Plymouth/extension runtime verification.
- Blockers: no root/passwordless sudo, no `debootstrap`, no `qemu-system-x86_64`, no `shellcheck`.

## This session (2026-12-23)

- Goal: complete discovery, verify restored configuration statically, document backup recovery and root causes, leave a handoff for build/test.
- Result: re-ran `./tests/static-checks.sh` — ALL PASS (216 dconf keys, 17 enabled Shell-48-compatible extensions, 5 self-contained Plymouth images, 105 apt packages, shell syntax, desktop entries, branding colors, no `/home/siam` paths). Confirmed backup location `ff0b48f^:extensions/dconf-db/aureon.d/`. Confirmed Fluent theme tags available for pinning via `git ls-remote`.
- No code changes made (environment cannot build/test; changes would be unverifiable).
- Blocker unchanged: no root/passwordless sudo, no `debootstrap`, no `qemu-system-x86_64`, no `shellcheck`, no VMware.

## Last build

- Date: none in this workspace
- Result: not attempted (environment blocked)
- Log: `docs/VERIFICATION.md` records static checks only
- Tested in: none (no QEMU BIOS/UEFI or hardware run)
