# AUREON OS — Hooks

## Execution model

Hooks are executable scripts under `config/hooks/`:

- `config/hooks/normal/` — chroot-stage hooks run by live-build.
- `config/hooks/live/` — later chroot-stage hooks run by live-build, in lexical order after normal hooks.

Both stages execute inside the build chroot. Naming is `NNNN-description.hook.chroot`; lower numbers run first. Hooks should be idempotent, use `set -e`, and print one short line of what they did.

Do not edit files under `chroot/`, `binary/`, `cache/`, or `.build/`; those are generated.

## Normal hooks

| Order | Hook | Purpose |
|---|---|---|
| 0400 | `default-user-sudo.chroot` | Adds the live user to the sudo group |
| 0450 | `remove-old-calamares-launcher.chroot` | Removes obsolete launcher names |
| 0500 | `calamares-launcher.chroot` | Creates `install-${PROJECT_ID}.desktop` and installs the hicolor icon |
| 1000 | `create-mtab-symlink.hook.chroot` | Links `/etc/mtab` to `/proc/self/mounts` |
| 1010 | `enable-cryptsetup.hook.chroot` | Adds cryptsetup support to initramfs |
| 1020 | `create-locales-files.hook.chroot` | Generates configured locales |
| 5000 | `update-apt-file-cache.hook.chroot` | Refreshes apt-file cache |
| 5010 | `update-apt-xapian-index.hook.chroot` | Refreshes Xapian index |
| 5020 | `update-glx-alternative.hook.chroot` | Updates the GLX alternative |
| 5030 | `update-plocate-database.hook.chroot` | Refreshes plocate database |
| 5040 | `update-nvidia-alternative.hook.chroot` | Updates NVIDIA alternatives |
| 5050 | `dracut.hook.chroot` | Dracut-related configuration |
| 8000 | `remove-adjtime-configuration.hook.chroot` | Clears adjtime from the image |
| 8010 | `remove-backup-files.hook.chroot` | Removes backup files |
| 8020 | `remove-dbus-machine-id.hook.chroot` | Removes D-Bus machine ID |
| 8030 | `truncate-log-files.hook.chroot` | Truncates logs |
| 8040 | `remove-mdadm-configuration.hook.chroot` | Removes mdadm state |
| 8050 | `remove-openssh-server-host-keys.hook.chroot` | Removes generated SSH host keys |
| 8060 | `remove-systemd-machine-id.hook.chroot` | Removes systemd machine ID |
| 8070 | `remove-temporary-files.hook.chroot` | Removes temporary files |
| 8080 | `reproducible-glibc.hook.chroot` | Reproducibility adjustment |
| 8090 | `remove-ssl-cert-snakeoil.hook.chroot` | Removes generated snakeoil certificate |
| 8100 | `remove-udev-persistent-cd-rules.hook.chroot` | Removes persistent CD rules |
| 8110 | `remove-udev-persistent-net-rules.hook.chroot` | Removes persistent network rules |
| 9000 | `remove-gnome-icon-cache.hook.chroot` | Removes generated icon cache |
| 9010 | `remove-python-pyc.hook.chroot` | Removes Python bytecode |
| 9020 | `remove-man-cache.hook.chroot` | Removes man-page cache |
| 9985 | `tmp-mount-hardening.hook.chroot` | Hardens `/tmp` via systemd |
| 9990 | `remove-firmware-installers.hook.chroot` | Removes firmware installer entries |
| 9995 | `aureon-branding-cleanup.hook.chroot` | Removes Debian branding assets |
| 9997 | `trust-installer-desktop.hook.chroot` | Marks the installer launcher trusted |
| 9999 | `remove-gnome-wallpapers.chroot` | Removes stock GNOME wallpapers |

## Live hooks

| Order | Hook | Purpose |
|---|---|---|
| 0005 | `copy-project-config.hook.chroot` | Refreshes `/etc/aureon/project.conf` from the canonical build config |
| 0010 | `disable-kexec-tools.hook.chroot` | Preseeds kexec-tools to avoid a prompt |
| 0010 | `project-identity-substitution.hook.chroot` | Substitutes `@PROJECT_*@` placeholders in `.in`/`.template` files |
| 0011 | `set-plymouth-theme.hook.chroot` | Sets `aureon` as the Plymouth theme and rebuilds initramfs |
| 0012 | `set-display-manager.hook.chroot` | Enables GDM |
| 0050 | `disable-sysvinit-tmpfs.hook.chroot` | Disables legacy SysV tmpfs handling |
| 9700 | `install-custom-packages.hook.chroot` | Installs local `.deb` files from `/usr/local/share/aureon/packages/` |
| 9800 | `aureon-theme.hook.chroot` | Installs and verifies Fluent GTK/icon/cursor themes |
| 98 | `lightweight-startup.hook.chroot` | Disables unnecessary autostart entries |
| 98 | `set-zsh-default.hook.chroot` | Sets Zsh as the default shell |
| 98 | `strip-services.hook.chroot` | Disables selected unused services |
| 9998 | `aureon-terminal-profile.hook.chroot` | Applies the AUREON terminal profile |
| 9999 | `aureon-compile-dconf.hook.chroot` | Compiles dconf databases after all settings are in place |
| 99 | `configure-flatpak.hook.chroot` | Adds the Flathub remote |
| 99 | `enable-cleanup-timer.hook.chroot` | Enables the AUREON cleanup timer |
| 99 | `enable-clear-memory.hook.chroot` | Enables the memory cleanup service |
| 99 | `usbguard.hook.chroot` | Enables USBGuard |

Ordering is lexical on the full filename: `0010-disable...` runs before `0010-project...`, `98-*` sorts before `9800-aureon-theme`, and `99-*` sorts after `9800`. All live-stage hooks run after all normal-stage hooks regardless of their numeric prefixes; use zero-padded four-digit prefixes for new hooks.

## Critical chains

```text
0500 launcher ──► 9997 trust ──► Calamares shellprocess cleanup
0005 config ──► 0010 substitution ──► dconf / GDM / Calamares templates
9800 themes ──► 9999 dconf compile
0011 Plymouth theme ──► initramfs ──► boot splash
```

## Removed hooks and why

- `config/hooks/normal/99-fix-menus.hook.chroot` — removed with pre-existing work; no current build reference.
- `config/hooks/normal/99-set-plymouth-theme.hook.chroot.disabled` — superseded by live hook `0011-set-plymouth-theme.hook.chroot`.
- `config/hooks/live/9997-trust-installer-desktop.hook.chroot` — byte-identical duplicate of the normal hook.
- `config/hooks/live/0090-update-initramfs.hook.chroot` — duplicated Plymouth/initramfs work already performed by `0011`.

## Adding a hook

1. Choose the stage and numeric prefix based on dependencies.
2. Create an executable `NNNN-name.hook.chroot` with `set -e` (or `set -euo pipefail` for Bash).
3. Verify syntax: `sh -n` or `bash -n`.
4. Keep it idempotent: check before creating, copy, or enabling.
5. Rebuild and inspect `logs/build-<timestamp>.log`.

## Validation

```bash
while IFS= read -r -d '' f; do
  case "$(head -n1 "$f")" in
    '#!/bin/bash'*) bash -n "$f" ;;
    '#!/bin/sh'*)   sh -n "$f" ;;
  esac
done < <(find config/hooks -type f -print0)
```

`shellcheck` is recommended but was unavailable in the verification environment; see [`VERIFICATION.md`](VERIFICATION.md).
