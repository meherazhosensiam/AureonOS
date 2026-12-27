# Building AUREON OS

This document describes how to build the AUREON OS ISO from the source tree. Identity and version defaults live in `build.sh` and `auto/config`; the files under `config/includes.chroot/` carry the matching concrete AUREON values.

## Requirements

- Debian 13 (`trixie`) host with `live-build` from that release
- Root access (`sudo`) for the actual build; `--dry-run` and `--help` do not require root
- 8 GB RAM minimum (16 GB recommended)
- 50 GB free disk space recommended; builds are likely to fail below ~30 GB
- Stable internet access for Debian package downloads

`build.sh` checks and installs these build packages by default: `live-build`, `debootstrap`, `xorriso`, `squashfs-tools`, `dosfstools`, `mtools`, `git`, `curl`, plus the amd64 BIOS/UEFI GRUB packages.

## Clone

```bash
git clone https://github.com/meherazhosensiam/AureonOS.git
cd AureonOS
```

## Build

```bash
sudo ./build.sh
```

The generated ISO and its `.sha256` checksum are written to the project root, for example:

```text
aureonos-1.0-amd64.iso
aureonos-1.0-amd64.iso.sha256
```

## Options

```text
sudo ./build.sh [OPTIONS]
```

| Option | Effect |
|---|---|
| `-a, --arch ARCH` | Target architecture: `amd64` (default and only supported target). Any other value is rejected. |
| `-v, --version VERSION` | Override the version used in the ISO filename. Default: `1.0`. |
| `-n, --name NAME` | Override the display/ISO application name. Also updates the ISO volume unless `--iso-volume` is given. |
| `--iso-name NAME` | Set the exact output ISO filename. |
| `--iso-volume NAME` | Set the ISO volume label. |
| `--distribution NAME` | Debian suite passed to `auto/config`. Default: `trixie`. |
| `--clean`, `--force` | Equivalent aliases; run `lb clean` before the build. |
| `--no-deps` | Skip dependency installation checks. |
| `--no-release-clean` | Skip the optional post-build `release-clean.sh` prompt. |
| `--skip-cleanup`, `--keep-build` | Accepted for compatibility. No post-build cleanup is performed by default; the live-build cache is preserved. |
| `--non-interactive` | Run release cleanup automatically with `--force` and no prompts. |
| `--dry-run` | Print the resolved configuration without building; does not require root. |
| `--debug` | Enable Bash tracing. |
| `-h, --help` | Show built-in help. |

### Examples

```bash
# Standard amd64 build
sudo ./build.sh

# Custom version and ISO name
sudo ./build.sh --version 1.1 --iso-name AUREON-1.1.iso

# Explicit amd64 target (the only supported architecture)
sudo ./build.sh --arch amd64

# Inspect resolved options without building (no root required)
./build.sh --dry-run --name "Test OS" --iso-volume TESTVOL

# Fully automated build
sudo ./build.sh --non-interactive --no-release-clean
```

A full build typically takes 15–60 minutes depending on hardware and network speed.

## Configuration sources

| File | Purpose |
|---|---|
| `build.sh` | Build wrapper and default name, ID, version, and ISO filename |
| `auto/config` | `lb config` options and default name/ID/live user/version, with caller overrides |
| `config/package-lists/` | Packages installed in the live filesystem |
| `config/hooks/normal/`, `config/hooks/live/` | Build-time configuration scripts |
| `config/includes.chroot/` | Files copied into the live filesystem |
| `config/includes.binary/` | Files copied into the ISO root |
| `config/bootloaders/` | GRUB and Syslinux branding |
| `config/includes.chroot/etc/calamares/` | Installer modules and branding |

Generated directories (`binary/`, `chroot/`, `cache/`, `.build/`, `logs/`) must not be edited by hand. See [`docs/BUILD_PIPELINE.md`](docs/BUILD_PIPELINE.md) for the stage-by-stage flow.

## Validating an ISO

At minimum, verify:

- the ISO and checksum are present;
- live boot works in BIOS and UEFI mode;
- GNOME starts and AUREON defaults are applied;
- Calamares launches with AUREON branding;
- a test installation completes and the installed system boots.

See [`docs/VERIFICATION.md`](docs/VERIFICATION.md) for the checks actually executed in the current environment and for known limitations.

## Troubleshooting

| Symptom | Action |
|---|---|
| Package download failure | Retry; check connectivity and the mirror configured in `auto/config`. |
| Missing package name | Check `config/package-lists/*.chroot` against the `trixie` repository. |
| Hook failure | Read `logs/build-<timestamp>.log`; hooks run with failure aborting the build. |
| dconf compilation failure | Validate `.d` files with `dconf compile` and confirm theme hooks ran. |
| Plymouth theme missing | Confirm `config/includes.chroot/etc/plymouth/plymouthd.conf` uses `Theme=aureon` and the initramfs was rebuilt. |
| Calamares branding error | Confirm `componentName: aureon` matches the branding directory name. |
| No space left on device | Free at least 30 GB, preferably 50 GB. |
| Permission denied | Run the real build with `sudo`; use `--dry-run` to inspect without root. |

When reporting a build issue, include the Debian version, `live-build` version, the full log from `logs/`, and the exact command used.

## License

AUREON OS source is licensed under GPL-3.0. See [`LICENSE.md`](LICENSE.md).
