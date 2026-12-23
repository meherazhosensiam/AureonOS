# Changelog

All notable changes to **AUREON OS** will be documented in this file.

The format is based on **Keep a Changelog**, and this project follows **Semantic Versioning** where practical.

---

## [Unreleased]

### Fixed

- **Legacy BIOS GRUB installation:** added `grub-pc-bin` to the chroot package list so `grub-install --target=i386-pc` has `/usr/lib/grub/i386-pc/` modules in the live filesystem and Calamares target (no conflict with `grub-efi-amd64`).
- **Calamares bootloader diagnostics:** route `grubInstall` through `/usr/lib/aureon/calamares-grub-install`, which logs command, stdout/stderr, target/device, exit status and GRUB module inventory without adding `--force`.
- **GNOME defaults:** replaced all 37 short dconf section paths in `01-aureon-defaults.in` with full `/org/gnome/...` paths, removed invalid/stale/duplicate keys and machine-specific values, and removed the duplicate `01-window-buttons.in`.
- **GNOME extensions:** restored enabled UUIDs and per-extension settings from the pre-refactor backup into clean `10-*` fragments; fixed ArcMenu schema path and Dash to Panel key/type errors; excluded non-shipped or obsolete extensions.
- **Live boot animation:** made the AUREON Plymouth theme self-contained inside `ImageDir` (added `text-logo.png`, relative image loads), replaced `Font("Inter", 16)` with initramfs-safe `Font("Sans", 16)`, and stopped the refresh pulse from overriding real boot progress.
- Added `quiet splash` to live boot parameters, restored the live installer desktop shortcut, removed Security Center and its dependencies, and fixed service/cleanup names.
- `build.sh` no longer fails a rootless `--dry-run` when `logs/` is root-owned.

### Added

- `tests/validate-dconf.py` and `tests/validate-release-config.py` wired into `tests/static-checks.sh` for GSettings path/schema/key/type/range, enabled-extension compatibility, Plymouth asset, and BIOS+UEFI GRUB checks.
- `docs/IMPLEMENTATION_REPORT.md` documenting root causes, architecture, and verification status.

### Verification

- `./tests/static-checks.sh` passed (217 validated dconf keys, 17 compatible enabled extensions, 5 self-contained Plymouth images, 105 apt package names).
- No ISO build, QEMU/VMware boot, Calamares installation, or live GNOME/Plymouth runtime test was possible in this environment (no root/passwordless sudo, `debootstrap`, QEMU, or VMware).

## [Unreleased] — 2026-12-23 session

### Verified

- Re-ran `./tests/static-checks.sh`: all checks pass (216 dconf keys, 17 enabled Shell-48-compatible extensions, 5 self-contained Plymouth images, 105 apt package names, shell syntax, desktop entries, branding colors, no `/home/siam` paths).
- Confirmed GNOME extension backup source in Git history at `ff0b48f^:extensions/dconf-db/aureon.d/` (18 enabled UUIDs restored as 17 shipped UUIDs; machine-specific values excluded).
- Confirmed Fluent theme repo tags available for reproducibility pinning via `git ls-remote --tags`: GTK `2025-04-17` (`76f8112f...`), icon `2025-02-26` (`e18d747d...`).

### Not performed (environment blocked)

- Clean `lb build` / ISO generation (no root/passwordless `sudo`, no `debootstrap`).
- QEMU or VMware boot in Legacy BIOS and UEFI modes (no `qemu-system-x86_64`, no VMware).
- Calamares installation and post-install boot.
- Plymouth animation, live GNOME session, extension activation, new-user defaults.
- `shellcheck` validation (unavailable).

## [1.0.0] - Initial Release

### Added

* First public release of AUREON OS.
* Debian 13 (`trixie`) based system.
* GNOME desktop environment.
* Calamares graphical installer.
* UEFI and Legacy BIOS boot support.
* Custom AUREON branding.
* Custom wallpapers, icons, and themes.
* Preconfigured GNOME desktop.
* Essential productivity applications.
* Security and networking tools.
* Firefox web browser.
* Fastfetch system information utility.
* Git support.

### Changed

* Replaced Debian branding with AUREON branding.
* Customized boot menu and splash screen.
* Optimized default GNOME settings.
* Improved system appearance and usability.

### Fixed

* Various live-build configuration issues.
* Bootloader compatibility improvements.
* Package dependency fixes.
* Installer configuration improvements.

### Known Issues

* Some GNOME extensions may require updates after major GNOME releases.
* Hardware support depends on the Debian 13 kernel and firmware available at build time.
* `arm64` is not a supported build target; supported architectures are `amd64`, `i386`, and `armhf`.

---

## [Unreleased] — Refactor/audit remediation

### Added

- `PROJECT_STATE.md` for cross-session continuity.
- `docs/VERIFICATION.md` recording executed checks and environment limitations.
- `tests/static-checks.sh` for repeatable source validation.
- Restored Calamares shellprocess cleanup script.

### Changed

- Build options for distribution, name, and ISO volume now reach `auto/config`.
- `--dry-run` no longer requires root; option help and architecture validation were corrected.
- `release-clean.sh` protects the active build log and always operates on its own repository root.
- Chroot `project.conf` is refreshed from the canonical build config.
- Plymouth defaults to the AUREON theme; the dangling shell-extension and appearance-command references were removed.
- Calamares and GRUB colors were aligned with the AUREON palette.
- Documentation was rebuilt around the current source tree and the 1.0.0 release state.

### Removed

- Duplicate live-stage Plymouth/trust hooks.
- Dead legacy `chroot_local-includes` extension installer.
- Orphan npm publishing workflow.
- Machine-specific home paths and broken skel bookmarks.

### Verification

- Static checks passed; no ISO build, QEMU boot, or installer test was executed in this environment. See `docs/VERIFICATION.md`.

---

## Upcoming

### Planned

* AUREON Security Center improvements.
* More preinstalled cybersecurity tools.
* Enhanced hardware detection.
* Additional desktop customization.
* Performance optimizations.
* Automatic update improvements.
* Improved documentation.
* Localization support.
* New wallpapers and themes.
* Additional installer customization.
