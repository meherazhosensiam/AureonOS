# Changelog

All notable changes to **AUREON OS** will be documented in this file.

The format is based on **Keep a Changelog**, and this project follows **Semantic Versioning** where practical.

---

## [Unreleased] — 2026-12-27 branding and Plymouth repair

### Fixed

- **Branding SVG permissions:** all shipped AUREON branding SVGs are now mode `0644` (previously `0600`, unreadable by the non-root desktop user). The installer launcher hook installs `install-aureon.svg` with `install -m 0644` into `hicolor/scalable/apps` instead of the invalid `256x256/apps` SVG location, and `remove-installer-launcher.sh` removes both scalable and legacy paths.
- **GNOME Settings > About:** Debian's `gnome-control-center` is compiled with `DISTRIBUTOR_LOGO=/usr/share/icons/vendor/scalable/emblems/emblem-vendor.svg`; `9800-aureon-theme.hook.chroot` now replaces that alternatives-managed symlink with the AUREON logo and overrides Fluent-red's generic `distributor-logo.svg`. `os-release` now declares `LOGO=aureon-logo`, installed into the hicolor/Fluent icon themes.
- **GDM login branding:** `00-aureon-login` points to the readable AUREON SVG, `/etc/gdm3/greeter.dconf-defaults` is overridden with the AUREON logo path (the hook also patches both greeter-default copies), and branding cleanup removes the dangling `vendor-logos` symlinks.
- **Plymouth boot animation:** restored PNG image loads in `aureon.script` (`logo.png`, `text-logo.png`); regenerated the theme PNGs from the authoritative SVGs and removed unused SVG duplicates from the initramfs theme directory.
- **Tests and documentation:** updated `tests/validate-release-config.py` and `tests/static-checks.sh` for the concrete non-template filenames and added branding/XML/permission/PNG checks; reconciled README, BUILD, architecture, Calamares, desktop, hooks, implementation, and verification docs; removed stray empty `Checking`/`Configuring` artifacts.
- **Fluent theme reproducibility:** `9800-aureon-theme.hook.chroot` now pins Fluent GTK to tag `2026-12-26` (`781a4b267faf55935141bdbd86af6a726c24ffaf`) and Fluent icon/cursor theme to tag `2026-07-27` (`c70c2441bcf2ab8bbc267e55635c76d69f659a8b`). Each repo is fetched shallowly by tag ref, checked out at `FETCH_HEAD`, and rejected unless `git rev-parse HEAD` matches the pinned commit. Fluent cursor themes are preserved when pruning non-red icon themes.
- **Calamares display manager:** `displaymanager.conf` now lists only `gdm`, matching `DMgdm` and the `gdm3` package installed in the image, instead of listing seven unused display managers.
- **Architecture scope:** `build.sh`, `auto/config`, tests, and docs now consistently restrict the build target to `amd64`; `i386`, `armhf`, `arm64`, and unknown values are rejected to match the amd64-only GRUB EFI/shim packages and package list. Caller overrides for `PROJECT_NAME`, `ISO_VOLUME`, and `DISTRIBUTION` still reach `lb config`.
- **Shell/QML lint fixes:** fixed shellcheck findings in hooks `8030`/`8090`/`8100`/`8110`/`5000`, `aureon-tor` (nft chain braces quoted correctly for the shell), and `release-clean.sh` (declaration/command-substitution separation, `printf` safety, protected paths including `docs/`, `tests/`, `scripts/`, `local/`, `PROJECT_STATE.md`, `FIX_SUMMARY.md`, and `release-clean.sh`). Fixed Calamares `show.qml` qmllint findings by removing the unused `QtQuick.Controls` import and qualifying `root.currentSlide`, `root.totalSlides`, and `root.getSource`.
- **Documentation consistency:** updated BUILD, ARCHITECTURE, BUILD_PIPELINE, CALAMARES, HOOKS, DESKTOP_CONFIGURATION, IMPLEMENTATION_REPORT, VERIFICATION, README, PROJECT_STATE, and release notes for current counts (`216` keys/`329` schemas, 34 POSIX hooks), amd64-only support, gdm-only display manager, pinned themes, and tooling/blocker status.

### Added

- `scripts/generate-plymouth-pngs.py` — reproducible renderer for Plymouth `logo.png`/`text-logo.png` from the authoritative SVGs (uses Inter, `python3-gi`, `Rsvg`, Cairo).
- `tests/validate-calamares.py` — optional-PyYAML validation of all Calamares YAML files, `settings.conf` wiring/sequence modules, gdm-only `displaymanager.conf`, Plymouth/unpackfs/shellprocess/packages/users settings, and branding paths.
- `tests/validate-docs.py` — checks local Markdown link and image targets across repository documentation.

### Verification

- `bash tests/static-checks.sh` passed (shell syntax: 12 bash/34 sh hooks and Python syntax; dconf compile and 216 keys against 329 schemas; 17 enabled Shell-48 extensions; branding SVG XML/permissions; GNOME About/GDM/ArcMenu/Calamares/installer integration; pinned Fluent commits; 5 Plymouth PNG images; 4 desktop entries; 105 apt package names; branding colors; no `/home/siam` paths; amd64-only architecture and `auto/config` override forwarding).
- `python3 tests/validate-release-config.py`, `python3 tests/validate-dconf.py`, `python3 tests/validate-calamares.py` (PyYAML extracted under `/tmp/opencode`), and `python3 tests/validate-docs.py` (38 local links across 17 docs) passed.
- `shellcheck -x -S info` (0.10.0 extracted under `/tmp/opencode`) passed on all 54 hook/script/wrapper files; Qt6 `qmllint` 6.8.2 on `show.qml` exited 0; all 16 Calamares YAML files parsed with PyYAML 6.0.2.
- Not performed: clean ISO rebuild, initramfs regeneration, QEMU/VMware BIOS/UEFI boot, live GNOME About/GDM/ArcMenu/installer/Plymouth runtime checks, Calamares installation (no root/passwordless sudo, `debootstrap`, QEMU, or ISO present).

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

- `./tests/static-checks.sh` passed (216 validated dconf keys against 329 schemas, 17 compatible enabled extensions, 5 self-contained Plymouth images, 105 apt package names).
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
- `shellcheck` validation (unavailable at that time; later run on 2026-12-27 using an extracted binary — see the top [Unreleased] entry).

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
* `amd64` is the only supported build target; `i386`, `armhf`, and `arm64` are rejected.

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
