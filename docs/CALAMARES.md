# AUREON OS — Calamares

## Overview

AUREON OS uses the Debian Calamares package as its graphical installer. Calamares runs in the live session and copies the live squashfs to the selected target disk. Installer configuration is shipped via `config/includes.chroot/etc/calamares/` and is included in the installed system by `unpackfs`.

No installation has been executed in the verification environment; see [`VERIFICATION.md`](VERIFICATION.md).

## Configuration layout

```text
config/includes.chroot/etc/calamares/
├── settings.conf
├── modules/
│   ├── welcome.conf
│   ├── users.conf
│   ├── displaymanager.conf
│   ├── unpackfs.conf
│   ├── machineid.conf
│   ├── mount.conf
│   ├── fstab.conf
│   ├── bootloader.conf.in
│   ├── packages.conf
│   ├── plymouthcfg.conf
│   ├── shellprocess.conf
│   └── finished.conf
└── branding/aureon/
    ├── branding.desc.in
    ├── show.qml.in
    ├── stylesheet.qss
    ├── logo.png
    ├── welcome.png
    ├── applications.png
    └── desktop.png
```

A second copy of the AUREON branding exists at `config/includes.chroot/usr/share/calamares/branding/aureon/`. `settings.conf` documents that `/etc/calamares/branding` takes precedence over `SHARE/calamares/branding`, so both copies are kept in sync rather than deleted. Upstream `usr/share/calamares/branding/default/` remains available as a Calamares fallback.

## Module sequence

From `settings.conf`:

**Show phase:** `welcome → locale → keyboard → partition → users → summary`

**Exec phase:** `partition → mount → unpackfs → luksbootkeyfile → machineid → fstab → locale → keyboard → localecfg → users → displaymanager → networkcfg → hwclock → services-systemd → bootloader → grubcfg → packages → plymouthcfg → initramfscfg → initramfs → shellprocess → umount`

**Final phase:** `finished`

`modules-search: [local, /usr/lib/calamares/modules]` means local `.conf` files override packaged module defaults; modules without a local config use their Calamares defaults.

## Important modules

### unpackfs

```yaml
unpack:
  - source: "/run/live/medium/live/filesystem.squashfs"
    sourcefs: "squashfs"
    destination: ""
```

This copies the customized live filesystem to the target, including the theme, dconf databases, wallpapers, Plymouth theme, skel, and local packages.

### users

- Creates the user selected during installation.
- `defaultShell: /bin/zsh`.
- Adds the user to the standard device groups and `sudo`.
- `setRootPassword: false`; the root account is not given a password by Calamares.

### displaymanager

The shipped config lists display managers in this order: `slim`, `sddm`, `lightdm`, `gdm`, `mdm`, `lxdm`, `kdm`. Only those present in the image are configured; `gdm3` is the display manager installed by AUREON OS. `basicSetup` and `sysconfigSetup` are disabled.

### packages

Removes live-only packages from the installed system: `live-boot`, `live-boot-doc`, `live-config`, `live-config-doc`, `live-config-systemd`, `live-tools`, `live-task-localisation`, `live-task-recommended`, and `calamares-settings-debian`.

### plymouthcfg

```yaml
plymouth_theme: "aureon"
```

Runs inside the target after `unpackfs`; `initramfscfg` and `initramfs` then rebuild the target initramfs.

### shellprocess

```yaml
dontChroot: true
timeout: 120
script:
  - "/usr/local/lib/calamares/remove-installer-launcher.sh"
```

Runs in the live environment while `/target` is mounted. The script reads `PROJECT_ID` from `/target/etc/aureon/project.conf` and removes:

- `/usr/share/applications/install-${PROJECT_ID}.desktop`
- `/etc/skel/Desktop/install-${PROJECT_ID}.desktop`
- `/usr/share/icons/hicolor/256x256/apps/install-aureon.png`

The helper was restored during remediation; previously `shellprocess.conf` referenced a missing file.

### welcome and finished

`welcome.conf` requires 15 GB storage, 1 GB RAM, power, and root checks, with links enabled. `finished.conf` offers a checked restart-now button running `systemctl -i reboot`.

## Branding

`branding.desc.in` uses `componentName: aureon`, matching the branding directory name; `@PROJECT_NAME@` and `@PROJECT_VERSION@` are substituted at build time. Logos/welcome images resolve to `/usr/share/@PROJECT_ID@/assets/`.

Colors follow the AUREON palette:

| Role | Color |
|---|---|
| Red accent / selected items | `#D90429` |
| Green progress accent | `#16A34A` |
| Dark backgrounds | `#101820` |
| Light text | `#F8FAFC` |

The two branding copies are kept byte-identical for `branding.desc.in`, `stylesheet.qss`, and `show.qml.in`.

## Installer launcher chain

```text
normal/0500 creates /usr/share/applications/install-aureonos.desktop
        │
        ▼
normal/9997 marks it trusted with gio
        │
        ▼
Calamares shellprocess removes it from /target before umount
```

## Customization

1. Edit templates under `config/includes.chroot/etc/calamares/` (and mirror changes to the `usr/share/calamares/branding/aureon/` copy when touching branding).
2. Keep `componentName` equal to the branding directory name.
3. Only add module configs for modules present in `/usr/lib/calamares/modules` or locally installed Calamares module paths.
4. Rebuild and run a full test installation before documenting behavior as verified.

## Troubleshooting

| Symptom | Check |
|---|---|
| Branding component error | `componentName` must match the `aureon` directory name |
| Launcher still present after install | Confirm `shellprocess` is in the Exec sequence and the helper exists in the target image |
| Missing logo | Confirm `/usr/share/aureonos/assets/logo.png` exists after placeholder substitution |
| Plymouth not applied | Confirm `plymouthcfg.conf`, target theme files, and initramfs order |
| User shell wrong | Confirm `zsh` is installed and `users.conf` sets `/bin/zsh` |
| Module not found | Check `/usr/lib/calamares/modules` and local module paths |

Logs: `~/.cache/calamares/session.log` in the live session and `/var/log/calamares.log` on the installed system, where present.
