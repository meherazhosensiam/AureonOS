# Changelog

All notable changes to **AUREON OS** will be documented in this file.

The format is based on **Keep a Changelog**, and this project follows **Semantic Versioning** where practical.

---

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
