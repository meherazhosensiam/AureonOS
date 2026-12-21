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
- Boot modes supported: BIOS (Syslinux) + UEFI (GRUB EFI); Secure Boot: UNKNOWN / no shim package configured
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
| Theme defaults applied | UNKNOWN | dconf compiles; no live session test |
| Branding | Static verified | Calamares/GRUB colors aligned; runtime appearance untested |
| Tool metapackages | N/A | curated package list, no metapackages |
| Package names | Verified | 106 unique names found in host apt index |
| Static source checks | Passed | `./tests/static-checks.sh` |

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

## Open issues

- [ ] No ISO build, QEMU boot, or Calamares installation has been executed; blocked by missing root/`debootstrap`/QEMU.
- [ ] Security Center source is absent; only `aureon-security-center_1.0.0_all.deb` is shipped.
- [ ] `config/includes.chroot/usr/local/bin/install-extensions.sh` has no build/runtime references; retained until a maintainer decides whether it is a useful manual utility.
- [ ] Fluent theme repos are cloned at `HEAD` (`git clone --depth=1`); pin to a tag/commit for reproducibility.
- [ ] `displaymanager.conf` lists several display managers though only GDM is installed; validate against a real install before narrowing it.
- [ ] `shellcheck`, PyYAML, and a QML renderer are unavailable; those validations remain unrun.
- [ ] 12 bundled extensions are enabled=false; confirm whether they are intentional user options or removable image weight.
- [ ] The pre-existing WIP deleted `extensions/`, first-login service, skel installer shortcut, and Debian Calamares branding; preserved as-is, not restored.

## Third-party sources

| Name | URL | Pinned version/commit | License | Used for |
|---|---|---|---|---|
| Fluent GTK theme | https://github.com/vinceliuice/Fluent-gtk-theme.git | UNVERIFIED (`--depth=1`, no pin) | upstream repo | GTK theme |
| Fluent icon/cursor theme | https://github.com/vinceliuice/Fluent-icon-theme.git | UNVERIFIED (`--depth=1`, no pin) | upstream repo | Icon and cursor themes |
| Calamares | Debian package `calamares` | suite version | upstream | Installer |
| GNOME Shell extensions | vendored under `config/includes.chroot/usr/share/gnome-shell/extensions/` | UNKNOWN per extension | upstream per extension | Desktop shell |
| Security Center | local `.deb` only | `1.0.0` | UNKNOWN | AUREON companion app |

## Last build

- Date: none in this workspace
- Result: not attempted (environment blocked)
- Log: `docs/VERIFICATION.md` records static checks only
- Tested in: none (no QEMU BIOS/UEFI or hardware run)
