# AUREON OS

> **A Debian-based Linux distribution for productivity, customization, security work, and development.**

[![Release](https://img.shields.io/badge/Release-1.0.0-brightgreen)](https://github.com/meherazhosensiam/AureonOS/releases)
[![License](https://img.shields.io/badge/License-GPLv3-green.svg)](LICENSE.md)
![Base](https://img.shields.io/badge/Based%20on-Debian%2013%20trixie-red)
![GNOME](https://img.shields.io/badge/Desktop-GNOME-4A86CF?logo=gnome\&logoColor=white)
![Calamares](https://img.shields.io/badge/Installer-Calamares-00AEEF)
![Architecture](https://img.shields.io/badge/Architecture-amd64-blue)
![Build system](https://img.shields.io/badge/Built%20With-live--build-red)

---

<p align="center">
  <img src="config/includes.chroot/usr/share/aureonos/assets/logo.svg" alt="AUREON OS logo" width="180">
</p>

<h1 align="center">AUREON OS</h1>

<p align="center">A modern GNOME desktop experience built on a Debian foundation.</p>

---

## Screenshots

### Desktop

![Desktop](desktop.png)

### Application menu

![Application menu](applications.png)

---

## About

AUREON OS is built with Debian [live-build](https://live-team.pages.debian.net/live-manual/), the GNOME desktop, and the Calamares graphical installer. It is an independently maintained distribution intended for:

- general-purpose desktop use,
- software development,
- security research and learning,
- Linux experimentation and customization.

The identity uses the AUREON red accent `#D90429`, green accent `#16A34A`, the dark neutral `#101820`, and the light neutral `#F8FAFC`.

**Authoritative source state:** `1.0.0 Initial Release` (see [CHANGELOG.md](CHANGELOG.md)). Build and boot verification results for this working tree are recorded in [docs/VERIFICATION.md](docs/VERIFICATION.md); documentation does not claim a test that has not been run.

---

## Features

- Debian 13 (`trixie`) base, `amd64` target.
- GNOME desktop with GDM3.
- Calamares graphical installer with AUREON branding.
- AUREON wallpapers, logo, Plymouth splash, GRUB menu, and dconf defaults.
- Fluent-inspired GTK, icon, and cursor theme defaults.
- Bundled GNOME Shell extensions with a single enabled set.
- Firefox ESR, productivity tools, and a curated security/networking tool set.
- Concrete AUREON identity files under `config/includes.chroot/` and build parameters in `auto/config` and `build.sh`.

---

## Repository layout

```text
AureonOS/
├── auto/                         # live-build entry points (config, clean)
├── config/
│   ├── package-lists/            # packages installed in the live image
│   ├── hooks/normal/             # chroot-stage hooks
│   ├── hooks/live/               # later chroot-stage hooks
│   ├── includes.chroot/          # files copied into the image
│   ├── includes.binary/          # files copied into the ISO root
│   └── bootloaders/              # GRUB/Syslinux branding
├── build.sh                      # build automation wrapper
├── release-clean.sh              # optional release-tree cleanup
├── scripts/                      # helper scripts (Plymouth PNG renderer)
├── docs/                         # architecture and component documentation
├── tests/                        # static validation helpers
├── PROJECT_STATE.md              # current project state and open issues
├── README.md
├── BUILD.md
├── CHANGELOG.md
├── SECURITY.md
├── SUPPORTED.md
├── CONTRIBUTING.md
└── LICENSE.md
```

Generated directories (`binary/`, `chroot/`, `cache/`, `.build/`, `logs/`) are not source files and must not be edited by hand. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the full component map.

---

## Building

See [BUILD.md](BUILD.md) for prerequisites, supported options, and troubleshooting, and [docs/BUILD_PIPELINE.md](docs/BUILD_PIPELINE.md) for stage-by-stage detail.

```bash
sudo ./build.sh
```

Identity values are defined in `auto/config` and `build.sh`, with matching concrete AUREON files under `config/includes.chroot/`. Command-line overrides for architecture, version, name, ISO filename/volume, and distribution are forwarded to `auto/config`.

> Building from a modified working tree may produce an experimental image. Validate every generated ISO before use.

---

## Testing

Static checks available in this repository:

```bash
bash tests/static-checks.sh
python3 tests/validate-dconf.py
python3 tests/validate-release-config.py
python3 tests/validate-calamares.py
python3 tests/validate-docs.py
```

`validate-calamares.py` parses the Calamares YAML when `python3-yaml` is available and reports a skip otherwise. `static-checks.sh` also runs `shellcheck` when it is installed.

Plymouth PNGs are generated from the authoritative SVGs in `config/includes.chroot/usr/share/aureonos/assets/` by `scripts/generate-plymouth-pngs.py` (requires `python3-gi`, `gir1.2-rsvg-2.0`, `python3-gi-cairo`, and the Inter font).

See [docs/VERIFICATION.md](docs/VERIFICATION.md) for what has actually been executed, tool availability, and environment limitations. Full ISO generation and QEMU boot/install testing require root, `debootstrap`, and `qemu-system-x86_64`.

---

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Build instructions](BUILD.md) and [build pipeline](docs/BUILD_PIPELINE.md)
- [Hooks](docs/HOOKS.md)
- [Calamares](docs/CALAMARES.md)
- [Desktop configuration](docs/DESKTOP_CONFIGURATION.md)
- [Verification report](docs/VERIFICATION.md)
- [Support policy](SUPPORTED.md) and [security policy](SECURITY.md)

---

## Open source components

AUREON OS builds on the work of Debian, the Linux kernel, GNOME, systemd, Calamares, live-build, GRUB, Plymouth, GTK, Mesa, and NetworkManager. Each remains under its own license; AUREON OS does not replace or modify upstream licenses.

---

## Contributing

Bug reports, testing, documentation, packaging fixes, and focused pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md) for reporting guidelines.

---

## License

AUREON OS source, configuration, and scripts in this repository are licensed under the **GNU General Public License v3.0**. See [LICENSE.md](LICENSE.md) for the complete text. Third-party components retain their respective licenses.
