# PROJECT_STATE

Keep this file short and factual. Update it at the end of every working session.

## Identity

- OS name: AUREON OS
- Tagline / purpose: Debian-based desktop for productivity, security work, and development
- Maintainer / repository owner: meherazhosensiam (from `origin` URL)
- Repository: https://github.com/meherazhosensiam/AureonOS.git
- Authoritative release state: `1.0.0 Initial Release` (default version `1.0` in `build.sh`/`auto/config`)
- Identity colors: `#D90429` red, `#16A34A` green, `#101820` dark, `#F8FAFC` light

## Targets

- Debian release: `trixie` (Debian 13), from `auto/config`
- Architecture(s): `amd64` only; `build.sh` and `auto/config` reject `i386`, `armhf`, `arm64`, and any other value
- Archive areas: `main contrib non-free-firmware non-free`
- Boot modes supported: BIOS (Syslinux live menu; GRUB i386-pc for installed systems via `grub-pc-bin`) + UEFI (GRUB EFI + `shim-signed`); Secure Boot runtime: UNVERIFIED
- Desktop: GNOME + GDM3; Calamares `displaymanager.conf` configures `gdm` only
- Installer: Calamares, own configuration under `config/includes.chroot/etc/calamares/`; `calamares-settings-debian` is removed post-install
- GTK theme: Fluent (`Fluent-red-Dark`, light variant installed), pinned to `2026-12-26` (`781a4b267faf55935141bdbd86af6a726c24ffaf`) at build time
- Cursor theme: Fluent-cursors, from the pinned icon-theme repo (`2026-07-27`, `c70c2441bcf2ab8bbc267e55635c76d69f659a8b`)
- Icon theme: Fluent-red, from the pinned icon-theme repo (`2026-07-27`, `c70c2441bcf2ab8bbc267e55635c76d69f659a8b`)
- Live user: `aureon` (from `bootappend-live` in `auto/config`)
- Debian Installer: disabled (`--debian-installer false`)

## Build environment

- Build host OS/version: Debian GNU/Linux 13 (trixie)
- live-build version: `1:20250505+deb13u1`
- Build command: `sudo ./build.sh`
- Available host tools: `xorriso`, `mksquashfs`, `dconf`, `desktop-file-validate`, `apt-cache`
- Validation tools extracted under `/tmp/opencode` (not installed host-wide): `shellcheck` 0.10.0, PyYAML 6.0.2, Qt6 `qmllint` 6.8.2 with Qt libraries from the pre-fix chroot
- Missing tools: `debootstrap`, `qemu-system-x86_64`, host-wide `shellcheck`/PyYAML; no isolated GNOME/QML renderer
- Privileges: session user is not root; no passwordless sudo
- Typical build time / ISO size: UNKNOWN (no build executed here)

## Status

| Area | State | Notes |
|---|---|---|
| Baseline ISO boots (BIOS) | UNKNOWN | no ISO built or booted in this workspace |
| Baseline ISO boots (UEFI) | UNKNOWN | no ISO built or booted in this workspace |
| Calamares install works | UNKNOWN | config reviewed; no install test |
| Installed system boots | UNKNOWN | no install test |
| Theme defaults applied | Static verified | all 216 dconf keys match full `/org/gnome/...` paths/schema/type/range; no live session test |
| Branding | Static verified | branding SVGs mode 0644; vendor emblem/GDM/ArcMenu/installer/Calamares integration checked; PNG Plymouth assets generated from authoritative SVGs; runtime appearance untested |
| Tool metapackages | N/A | curated package list, no metapackages |
| Package names | Verified | 105 unique names found in host apt index (incl. `grub-pc-bin`) |
| Static source checks | Passed | `./tests/static-checks.sh` re-run 2026-12-27: shell syntax, dconf compile/216 keys against 329 schemas, 17 enabled Shell-48-compatible extensions, branding SVG XML/permissions, GNOME About/GDM/ArcMenu/Calamares/installer integration, 5 Plymouth PNG images, 4 desktop entries, 105 apt package names, branding colors, no `/home/siam` paths, amd64-only architecture and option forwarding |
| Tool-based static validation | Passed | `shellcheck -x -S info` clean on 54 shell files; PyYAML parsed 16 Calamares YAML files and `validate-calamares.py` passed (gdm-only displaymanager, 25 sequence modules present); Qt6 `qmllint` on Calamares `show.qml` exited 0; `validate-docs.py` resolved 38 local links across 17 docs |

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
- 2026-12-27: Fix branding readability and integration: all shipped branding SVGs mode `0644`; override Debian's compile-time GNOME About vendor emblem and Fluent `distributor-logo` with the AUREON SVG; declare `LOGO=aureon-logo`; point GDM greeter defaults and ArcMenu at the readable SVG; install the installer icon under `hicolor/scalable/apps` and clean scalable/legacy paths from installed targets.
- 2026-12-27: Restore Plymouth PNG loading; keep authoritative SVGs under `/usr/share/aureonos/assets/`, render `logo.png`/`text-logo.png` into the theme with `scripts/generate-plymouth-pngs.py`, and remove unused SVG duplicates from the initramfs theme directory.
- 2026-12-27: Align tests and docs with the concrete non-template identity tree; single Calamares branding copy under `etc/calamares/branding/aureon`.
- 2026-12-27: Pin Fluent GTK theme to tag `2026-12-26` (`781a4b267faf55935141bdbd86af6a726c24ffaf`) and Fluent icon/cursor theme to tag `2026-07-27` (`c70c2441bcf2ab8bbc267e55635c76d69f659a8b`); the hook fetches each tag ref shallowly, checks out `FETCH_HEAD`, and fails unless `git rev-parse HEAD` equals the pinned commit.
- 2026-12-27: Narrow Calamares `displaymanager.conf` to `displaymanagers: [gdm]`; Calamares `DMgdm` handles `gdm3`, the only display manager installed.
- 2026-12-27: Restrict the supported build architecture to `amd64` in `build.sh`, `auto/config`, tests, and docs; `i386`/`armhf`/`arm64` are rejected because package lists, GRUB EFI/shim packages, and installer config are amd64-specific.
- 2026-12-27: Keep the 12 disabled bundled extensions as optional capabilities (recorded earlier); document that decision rather than listing it as an open issue.

## Open issues

- [ ] No ISO build, QEMU boot, or Calamares installation has been executed; blocked by missing root/`debootstrap`/QEMU.
- [ ] Boot splash readability/animation on real BIOS+UEFI boot not verified (PNG theme assets fixed statically only; no initramfs rebuild or boot test).
- [ ] Icon/accent/wallpaper defaults, GNOME Settings > About logo, GDM logo, ArcMenu button, and installer icon not verified in a running GNOME session (paths/permissions/XML validated statically only).
- [ ] Desktop installer shortcut visibility not verified in a running live session (skel Desktop file added).
- [ ] Generated `chroot/`/`binary/` artifacts dated 2026-12-24 predate the 2026-12-27 branding/Plymouth and fix-all source changes; a new ISO build is required before runtime verification.
- [ ] Calamares BIOS/MBR, BIOS/GPT (BIOS Boot Partition), UEFI/GPT installs and installed-system boots not tested; no root/debootstrap/QEMU.
- [ ] Pre-existing WIP deleted `extensions/`, first-login service, and Debian Calamares branding; preserved as-is, not restored.

## Third-party sources

| Name | URL | Pinned version/commit | License | Used for |
|---|---|---|---|---|
| Fluent GTK theme | https://github.com/vinceliuice/Fluent-gtk-theme.git | Pin: tag `2026-12-26` = `781a4b267faf55935141bdbd86af6a726c24ffaf` (verified via `git ls-remote --tags`; hook checks `git rev-parse HEAD`) | upstream repo | GTK theme |
| Fluent icon/cursor theme | https://github.com/vinceliuice/Fluent-icon-theme.git | Pin: tag `2026-07-27` = `c70c2441bcf2ab8bbc267e55635c76d69f659a8b` (verified via `git ls-remote --tags`; hook checks `git rev-parse HEAD`) | upstream repo | Icon and cursor themes |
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

## This session (2026-12-27)

- Goal: audit and repair AUREON branding/logo integration (ArcMenu, installer launcher, GNOME About/GDM, pixmaps/icon theme, Calamares) and restore the broken Plymouth boot animation.
- Root causes found: (1) all newly added branding SVGs were mode `0600`, so non-root desktop consumers could not read them while root-run Calamares still could; (2) `aureon.script` loaded `logo.svg`/`text-logo.svg` although Plymouth's image loader does not support SVG, and the theme PNG logos had been removed; (3) Debian's GNOME Settings binary is compiled with `DISTRIBUTOR_LOGO=/usr/share/icons/vendor/scalable/emblems/emblem-vendor.svg`, while `os-release` had no `LOGO=`; (4) the installer launcher installed an SVG under `hicolor/256x256/apps`; (5) GDM greeter defaults still pointed at a removed Debian vendor-logo path.
- Result: source fixes applied; `logo.png`/`text-logo.png` regenerated from authoritative SVGs; hooks, tests, and docs updated; `bash tests/static-checks.sh` passed (shell syntax, 216 dconf keys, 17 enabled Shell-48 extensions, branding/SVG/GNOME/GDM/ArcMenu/Calamares/installer checks, 5 Plymouth PNG images, 4 desktop entries, 105 apt packages).
- Not run: clean ISO rebuild, initramfs regeneration, QEMU/VMware BIOS/UEFI boot, live GNOME About/GDM/ArcMenu/installer/Plymouth runtime checks, Calamares installation.
- Blockers unchanged: no root/passwordless sudo, no `debootstrap`, no `qemu-system-x86_64`, no host-wide `shellcheck`, no ISO present.

## This session (2026-12-27) — fix-all follow-up

- Goal: resolve all remaining source-addressable open issues and documentation/test gaps.
- Changes:
  - `9800-aureon-theme.hook.chroot`: pinned Fluent GTK/icon/cursor repos to exact tags/commits with shallow tag fetch, `FETCH_HEAD` checkout, and `git rev-parse HEAD` verification; preserved Fluent cursor themes during cleanup.
  - `displaymanager.conf`: narrowed to `displaymanagers: [gdm]`.
  - Build architecture: restricted `build.sh`, `auto/config`, tests, and docs to `amd64`; reject `i386`, `armhf`, `arm64`.
  - Shell/QML fixes: shellcheck-clean hooks/wrappers (`8030`, `8090`, `8100`, `8110`, `5000`, `aureon-tor`, `release-clean.sh`), qualified `show.qml` accesses and removed unused import; fixed `release-clean.sh` protected paths and printf safety.
  - Tests: added `tests/validate-calamares.py`, `tests/validate-docs.py`; extended `validate-release-config.py` and `static-checks.sh` for pins, gdm-only displaymanager, amd64-only enforcement, `auto/config` overrides, and docs links; removed dead substitution code from `validate-dconf.py`.
  - Docs: reconciled BUILD, ARCHITECTURE, BUILD_PIPELINE, CALAMARES, HOOKS, DESKTOP_CONFIGURATION, IMPLEMENTATION_REPORT, VERIFICATION, README, CHANGELOG.
- Validation passed: `bash tests/static-checks.sh`; `validate-dconf.py`; `validate-release-config.py`; `validate-calamares.py` (with PyYAML); `validate-docs.py`; `shellcheck -x -S info` (54 shell files); `qmllint` on `show.qml` (exit 0); YAML parse of 16 Calamares files.
- Not run: clean ISO build, initramfs regeneration, QEMU/VMware BIOS/UEFI boot, live GNOME/Plymouth/Calamares runtime checks.
- Blockers: no root/passwordless sudo, no `debootstrap`, no `qemu-system-x86_64`, no ISO present; validation tools extracted under `/tmp/opencode` (not host-installed).

## Last build

- Date: 2026-12-24 pre-fix artifacts inspected (`chroot/`, `binary/`, `cache/`); not rebuilt after the 2026-12-27 fixes
- Result: not attempted in this session (environment blocked)
- Log: `logs/build-2026-12-23_23-32-48.log` (pre-fix build); `docs/VERIFICATION.md` records static checks only
- Tested in: none (no QEMU BIOS/UEFI or hardware run)
