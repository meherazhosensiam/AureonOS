# AUREON OS — Historical Fix Notes

> This file records fixes made before the `refactor/audit` remediation work. It is kept for provenance only. Current configuration is documented in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md), [`docs/CALAMARES.md`](docs/CALAMARES.md), and [`docs/DESKTOP_CONFIGURATION.md`](docs/DESKTOP_CONFIGURATION.md); release history is in [`CHANGELOG.md`](CHANGELOG.md).

## Previously addressed issues

- Calamares branding `componentName` was changed from the `@PROJECT_ID@` placeholder (`aureonos`) to the directory name `aureon`.
- Calamares slideshow references were corrected to use shipped images.
- The installer launcher became hook-generated from `PROJECT_ID` instead of a static duplicate.
- The AUREON logo is installed into the hicolor icon theme for reliable launcher lookup.
- The Fluent GTK/icon/cursor theme hook gained verification of installed theme directories.
- dconf profiles and compilation were aligned with theme installation order.

## Superseded or removed items

- The old first-login desktop shortcut and user systemd service are not present in the current tree.
- Duplicate live-stage trust and Plymouth hooks were removed; `plymouthd.conf` now uses `Theme=aureon` directly.
- The dangling `@PROJECT_ID@-appearance` context-menu command was replaced with `gnome-tweaks`.
- Machine-specific home paths were removed from live defaults.
- The missing Calamares cleanup script was restored at `config/includes.chroot/usr/local/lib/calamares/remove-installer-launcher.sh`.

## Validation checklist for a built ISO

Run these checks on an actual ISO; they are not claims that a build or boot was performed here.

```bash
gsettings get org.gnome.desktop.interface gtk-theme
gsettings get org.gnome.desktop.interface icon-theme
gsettings get org.gnome.desktop.interface cursor-theme
gsettings get org.gnome.desktop.interface color-scheme
desktop-file-validate /usr/share/applications/install-aureonos.desktop
calamares -d
```

After a test installation, confirm that `/usr/share/applications/install-aureonos.desktop` has been removed from the target system.

## Build command

```bash
sudo ./build.sh
```

See [`BUILD.md`](BUILD.md) for supported options and [`docs/VERIFICATION.md`](docs/VERIFICATION.md) for the verification status of this working tree.
