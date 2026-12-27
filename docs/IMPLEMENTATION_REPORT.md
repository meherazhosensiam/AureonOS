# AUREON OS — Bootloader Repair, GNOME Restoration & Reliability Report

Date: 2026-12-22  
Workspace: `/home/siyam/AureonOS-refactor` (branch `refactor/audit`)  
Target: Debian 13 (`trixie`), AMD64, GNOME Shell 48, Calamares 3.3.14, GRUB 2.12  

This report covers the second remediation phase: GRUB BIOS/UEFI installation,
restoration and architecture of GNOME extension configuration, Plymouth live
boot animation, and system-wide configuration cleanup. Runtime verification was
blocked by the environment; see section 8.

---

## 1. Root Cause Analysis

### A. GRUB installation failure on Legacy BIOS

Observed Calamares error: `grub-install --target=i386-pc --recheck --force /dev/sda`
exited with status 1.

Evidence:

- Built ISO package manifest (`live-image-amd64.packages`) contained only
  `grub-common`, `grub2-common`, `grub-efi-amd64`, `grub-efi-amd64-bin`,
  `grub-efi-amd64-signed`, `grub-efi-amd64-unsigned`, `shim-signed`, `efibootmgr`.
- `grep -c 'i386-pc' live-image-amd64.files` returned `0`.
- `apt-cache depends grub-pc` shows `Conflicts: grub-efi-amd64`; installing
  `grub-pc` alongside UEFI GRUB would break UEFI support.
- `apt-cache depends grub-pc-bin` shows no Conflicts and provides
  `/usr/lib/grub/i386-pc/boot.img` and `/usr/lib/grub/i386-pc/modinfo.sh`.
- `build.sh` installed `grub-pc-bin` on the **build host** (for live-build's
  own BIOS ISO image), which masked the fact that the live/installed root
  filesystem lacked BIOS GRUB modules.

Root cause: the live root filesystem (source for Calamares `unpackfs`) had no
`grub-pc-bin`, so `grub-install --target=i386-pc` inside the target chroot could
not find `/usr/lib/grub/i386-pc/` modules or `boot.img`. `--force` is emitted by
upstream Calamares and cannot compensate for missing target platform modules.

### B. GNOME desktop defaults not applied

Evidence: `config/includes.chroot/etc/dconf/db/local.d/01-aureon-defaults`
used 37 short section names such as `[desktop/interface]` and
`[shell/extensions/arc-menu]`. `dconf compile` reported success, but compiling
such a keyfile and loading it through a dconf profile produced
`/desktop/interface/icon-theme` instead of `/org/gnome/desktop/interface/icon-theme`;
`gsettings get org.gnome.desktop.interface icon-theme` returned `'Adwaita'`,
whereas the full path returned `'Fluent-red'`.

Root cause: dconf keyfile section names are **absolute paths**, not schema
suffixes. All theme, icon, cursor, wallpaper, keybinding and extension settings
in that file were written to dead paths and ignored by GNOME. Additional defects
found by schema validation:

- Invalid ArcMenu schema path `arc-menu` (hyphen); the shipped extension schema
  is `org.gnome.shell.extensions.arcmenu` at `/org/gnome/shell/extensions/arcmenu/`.
- Stale keys from older ArcMenu versions (`arc-menu-icon`, `button-padding`,
  `custom-menu-button-icon`, `distro-icon`, `enable-menu-hotkey`, etc.).
- Duplicate keys within one section (`menu-button-appearance`, `menu-button-icon`).
- Invalid keys in `10-dash-to-panel` (`available-monitors`) and wrong value
  type for `primary-monitor` (integer `0` instead of string `'0'`).
- Invalid key `[org/gnome/login-screen] background` (GDM background is set via
  `org.gnome.desktop.background` / `org.gnome.desktop.screensaver`).
- Invalid key `picture-uri-dark` in `[org/gnome/desktop/screensaver]`.
- Redundant duplicate file `01-window-buttons` duplicating `button-layout`.
- Machine/user-specific leftovers (`Dhaka` weather location, `app-picker-layout`
  with third-party app IDs, `siam-vmwarevirtualplatform` hostname in backup
  `10-gsconnect`, `com.aureon.SecurityCenter.desktop` pinned app).

### C. Lost GNOME extension configuration

The pre-refactor working configuration was located in Git history at
`ff0b48f^:extensions/` (deleted by the checkpoint commit `ff0b48f`). It contained
`dconf-db/aureon.d/00-extensions` with 18 enabled UUIDs plus `10-*` per-extension
fragments. Only the enabled-UUID list and extension settings were extracted; no
home directories, cached state, export dumps, or reports were copied.

Differences against current source:

- `ding@rastersoft.com` was in the backup list, but no extension directory is
  shipped; `gtk4-ding@smedius.gitlab.com` is shipped and enabled instead. The
  backup's own final report describes `ding@rastersoft.com` as a stub.
- `blur-wallpaper@fthx` and `dash-in-panel@fthx` have no shipped extensions;
  the orphan `dash-in-panel` GSettings schema was removed.
- `10-dash-to-panel` referenced the removed `aureon-appearance` command; current
  config uses `gnome-tweaks`.
- `10-lockscreen-extension` contained `/home/siam/Downloads`; current config
  uses `''`.
- `10-arcmenu` contained removed Security Center and per-machine recent-apps.

### D. Live boot animation not working

Evidence:

- `config/includes.chroot/usr/share/plymouth/themes/aureon/aureon.script`
  loads `logo.png` and `text-logo.png` relative to the theme `ImageDir`.
- Debian's `/usr/share/initramfs-tools/hooks/plymouth` copies only
  `${THEMES}/${THEME_NAME}` into the initramfs (`cp -r`), not `/usr/share/aureonos/assets/`.
  Those `Image()` calls therefore fail during early boot and abort the script.
- `aureon.script` registered `Plymouth.SetRefreshFunction` that continuously
  overwrote the progress bar opacity with a pulse, fighting
  `SetBootProgressFunction`/`SetProgressFunction` and producing a frozen/erratic
  indicator.
- `Font("Inter", 16)` depends on a font not guaranteed in the initramfs; Debian's
  hook installs a `Plymouth.ttf` fallback accessible as `Sans`.

Root cause: theme not self-contained inside `ImageDir` (initramfs asset missing)
plus progress callback conflict; `quiet splash` had already been added to live
boot parameters in the first phase.

---

## 2. Files Modified

| File | Responsibility |
|---|---|
| `config/package-lists/aureon.list.chroot` | Added `grub-pc-bin` for BIOS GRUB target modules alongside UEFI GRUB packages |
| `config/includes.chroot/etc/calamares/modules/bootloader.conf` | `grubInstall` points to AUREON diagnostics wrapper; retains Calamares disk selection |
| `config/includes.chroot/usr/lib/aureon/calamares-grub-install` (new) | Executes `/usr/sbin/grub-install` unchanged, forwards stdout/stderr, logs command/exit status/module inventory to `/var/log/aureon-grub-install.log`; does not add `--force` |
| `config/includes.chroot/usr/share/calamares/helpers/calamares-bootloader-config` | Documents BIOS + UEFI GRUB packages pre-installed in live root |
| `config/includes.chroot/etc/dconf/db/local.d/01-aureon-defaults` | Rewritten with 23 full `[org/gnome/...]` sections; extension settings moved to `10-*`; removed stale/dev-specific entries |
| `config/includes.chroot/etc/dconf/db/local.d/00-aureon-extensions` | Header documenting system-default precedence and excluded backup UUIDs; 17 shipped compatible UUIDs |
| `config/includes.chroot/etc/dconf/db/local.d/10-arcmenu` | Restored ArcMenu settings at valid `/org/gnome/shell/extensions/arcmenu/` path, cleaned of obsolete keys and removed apps |
| `config/includes.chroot/etc/dconf/db/local.d/10-dash-to-panel` | Removed invalid `available-monitors`; corrected `primary-monitor` string type |
| `config/includes.chroot/etc/dconf/db/local.d/10-appindicator`, `10-date-menu-formatter`, `10-just-perfection`, `10-quick-settings-tweaks`, `10-*` (existing) | One clean fragment per extension; full paths only |
| `config/includes.chroot/etc/dconf/db/gdm.d/00-aureon-login` | Removed invalid `[org/gnome/login-screen] background` key |
| `config/includes.chroot/usr/share/plymouth/themes/aureon/aureon.script` | Rewritten to load all assets relative to `ImageDir`, scale to screen, use `Font("Sans", 16)`, and pulse only until real boot progress arrives |
| `config/includes.chroot/usr/share/plymouth/themes/aureon/text-logo.png` | Theme PNG rendered from the authoritative SVG so the initramfs hook copies it |
| `docs/DESKTOP_CONFIGURATION.md`, `docs/VERIFICATION.md`, `PROJECT_STATE.md`, `CHANGELOG.md` | Updated architecture, validation results, state, and changelog |
| `tests/static-checks.sh`, `tests/validate-dconf.py` (new), `tests/validate-release-config.py` (new) | Repeatable schema, extension-compatibility, Plymouth-asset, and GRUB-package validation |
| `build.sh` | Logging falls back to stdout when `logs/` is not writable (rootless dry-run) |

## 3. Files Removed

| File | Reason |
|---|---|
| `config/includes.chroot/etc/dconf/db/local.d/01-window-buttons` | Duplicate `button-layout` setting already in `01-aureon-defaults` |
| `config/includes.chroot/usr/share/glib-2.0/schemas/org.gnome.shell.extensions.dash-in-panel.gschema.xml` | Orphan schema; no `dash-in-panel@fthx` extension or dconf setting shipped |

Earlier in this branch (first phase): Security Center `.deb` and dconf refs,
`python3-pip`/`pipx` Security-Center-only deps, dead `install-extensions.sh`,
duplicate spinner Plymouth theme, duplicate Calamares branding, stale dconf
fragments, duplicate hooks, and machine-specific skel bookmarks.

## 4. GNOME Restoration

Source: `ff0b48f^:extensions/dconf-db/aureon.d/` (only `00-extensions` and
`10-*` extension fragments; reports/exports/user data excluded).

Recovered and reimplemented:

- Enabled UUID list (17 shipped UUIDs out of 18 in backup; `ding@rastersoft.com`
  excluded because it is not shipped and is superseded by `gtk4-ding@smedius.gitlab.com`).
- AppIndicator icon settings, ArcMenu layout/hotkey/pinned-apps/menu-button
  branding (migrated to current ArcMenu v73 schema), Date Menu Formatter pattern,
  Just Perfection and Quick Settings Tweaks flags, Dash to Panel settings
  (fixed invalid keys), Caffeine, Blur My Shell, Burn My Windows, GSConnect,
  GTK4-Ding, Lock Screen Extension, Tiling Assistant, User Theme.

Reproducibility architecture:

- `config/includes.chroot/etc/dconf/profile/user` uses
  `user-db:user` then `system-db:local`: system defaults apply to the live user,
  every newly created user, and fresh installs; user customizations always win
  and are never overwritten at login.
- All identity values are hardcoded in configuration files; no template substitution is used.
- `9999-aureon-compile-dconf.hook.chroot` compiles GSettings schemas and runs
  `dconf update` last in the live hook stage.
- Extension installation (vendored under `/usr/share/gnome-shell/extensions/`)
  is separate from extension configuration (`10-*` fragments) and enablement
  (`00-aureon-extensions`).

## 5. GRUB Fix

- `grub-pc-bin` added to the chroot package list, providing
  `/usr/lib/grub/i386-pc/{boot.img,modinfo.sh,...}` in the live filesystem and
  therefore in the Calamares target via `unpackfs`. No `grub-pc` (conflicts with
  `grub-efi-amd64`).
- Calamares continues to select the target disk through `bootLoader.installPath`
  and `--target=i386-pc`/`x86_64-efi` based on detected firmware; no hardcoded
  `/dev/sda`.
- Diagnostics wrapper `calamares-grub-install` records the exact command,
  stdout/stderr, detected target/device, exit status, GRUB module inventory,
  package versions and `lsblk` layout on failure, without adding `--force` or
  retrying.

Supported modes (source-level support; runtime tests not performed):

1. Legacy BIOS + MBR (`grub-install --target=i386-pc`).
2. Legacy BIOS + GPT (requires a BIOS Boot Partition created by the partitioner).
3. UEFI + GPT (`--target=x86_64-efi`, shim + signed GRUB, `installEFIFallback: true`).

## 6. Plymouth Fix

- Theme assets are self-contained in `/usr/share/plymouth/themes/aureon/`
  (`background.png`, `logo.png`, `text-logo.png`, `progress_box.png`,
  `progress_bar.png`), matching Debian's initramfs hook `ImageDir` copy behavior.
- `aureon.script` scales background/logo/wordmark to the active resolution,
  uses `Window.SetBackground*Color(0.063, 0.094, 0.125)` (`#101820`),
  `Font("Sans", 16)` for initramfs-safe font resolution, and pulses the progress
  bar only until real `SetProgressFunction`/`SetBootProgressFunction` progress
  arrives (no competing refresh animation).
- Theme selection: `/etc/plymouth/plymouthd.conf` `Theme=aureon`;
  `0011-set-plymouth-theme.hook.chroot` runs `plymouth-set-default-theme -R aureon`
  (rebuilds initramfs with theme assets); Calamares `plymouthcfg.conf` sets
  `aureon` on the installed system; `quiet splash` in `auto/config` and live GRUB
  menu entry.

## 7. Reproducibility

- All changes are source-controlled under `config/`, `auto/`, `tests/`, `docs/`.
- No generated `chroot/`, `binary/`, `cache/`, `.build/` files were edited.
- No developer-specific paths or usernames; `tests/static-checks.sh` checks for
  `/home/siam`.
- `tests/validate-dconf.py` compiles all shipped GSettings XMLs with
  `glib-compile-schemas --strict` and validates every dconf section path, key,
  GVariant type, enum/choice range and cross-fragment conflicts (216 keys against 329 schemas).
- `tests/validate-release-config.py` verifies enabled extension UUIDs against
  shipped `metadata.json` and GNOME Shell 48 compatibility, branding SVG
  XML/permissions and GNOME/GDM/ArcMenu/Calamares/installer integration,
  Plymouth theme self-containment and PNG assets, `quiet splash`, and
  BIOS+UEFI GRUB package/wrapper presence.

## 8. Testing Results

### Passed (executed in this environment)

- `bash tests/static-checks.sh` — all checks passed (216 dconf keys against 329
  schemas, 17 enabled extensions, 5 self-contained Plymouth images, 105 apt
  package names, shell syntax, desktop entries, branding colors, no `/home/siam`
  paths).
- `python3 tests/validate-dconf.py` — passes with an empirical control: short
  path `[desktop/interface]` was confirmed to be ignored by `gsettings` while
  `[org/gnome/desktop/interface]` applies `'Fluent-red'`.
- `python3 tests/validate-release-config.py` — passed.
- `bash -n` / direct invocation of `calamares-grub-install --version` (exit 0)
  and a safe failure invocation against `/dev/aureon-nonexistent` (exit 1,
  stderr and diagnostic line forwarded).
- `apt-cache depends grub-pc-bin` / `grub-efi-amd64` — confirmed no conflict,
  and `grub-pc-bin` contains `/usr/lib/grub/i386-pc/boot.img` and `modinfo.sh`.
- `dpkg --root=chroot -L calamares` — verified Calamares bootloader module
  invokes `grub-install --target=i386-pc --recheck --force <installPath>` and
  logs `e.stdout`/`e.stderr` on failure.

### Failed

- None of the executed checks failed after remediation. The pre-fix audit
  intentionally reproduced the dconf short-path failure and the missing
  `i386-pc` modules in `live-image-amd64.files`.

### Not performed

- Clean `lb build` / ISO generation.
- QEMU or VMware boot in Legacy BIOS and UEFI modes.
- Calamares installation (MBR, GPT, BIOS, UEFI) and post-install boot.
- Plymouth animation rendering and transition to GNOME.
- Live GNOME session, extension activation, and new-user default verification.

### Limitations

- Session user is UID 1000 with no passwordless `sudo`; `debootstrap`,
  `qemu-system-x86_64`, and VMware are unavailable. `chroot/`, `binary/`, and
  `cache/` are root-owned generated artifacts from a pre-fix build and were not
  modified. At the time of this phase `shellcheck`, PyYAML, and a Qt QML linter
  were not host-installed; they were later extracted under `/tmp/opencode` for
  the 2026-12-27 fix-all validation (section 11).
- `grub-pc-bin` and `grub-efi-amd64` are amd64 packages; `build.sh` and
  `auto/config` now reject architectures other than `amd64` so the package list,
  GRUB EFI/shim packages, and installer configuration remain consistent.

## 9. Remaining Issues

- [ ] Rebuild ISO on a root host with `debootstrap` and verify
      `grub-pc-bin` in `live-image-amd64.packages` and
      `/usr/lib/grub/i386-pc/{boot.img,modinfo.sh}` in `live-image-amd64.files`.
- [ ] Run full Calamares install matrix: VMware BIOS/MBR, VMware BIOS/GPT
      (BIOS Boot Partition), VMware UEFI/GPT, and boot each installed system.
- [ ] Verify Plymouth animation, font rendering, and GNOME handoff in live ISO.
- [ ] Verify `gsettings` values and enabled extensions in a live session and
      for a freshly created user, and confirm user overrides persist.
- [ ] Validate Calamares partition module defaults for BIOS+GPT behavior.

---

## 10. Branding and Plymouth repair (2026-12-27)

Additional defects found in the working tree after the SVG/hardcoded-identity
migration:

- All 11 custom branding SVGs were mode `0600`, so non-root desktop consumers
  (ArcMenu, GNOME Settings About, GDM, installer icon, pixmaps) could not read
  them while root-run Calamares could.
- `aureon.script` loaded `logo.svg`/`text-logo.svg`; Plymouth's image loader
  does not decode SVG, and the theme PNG logos had been removed.
- Debian's `gnome-control-center` is compiled with
  `DISTRIBUTOR_LOGO=/usr/share/icons/vendor/scalable/emblems/emblem-vendor.svg`
  (and the same path for dark mode), so `os-release` `LOGO=` alone cannot
  affect Settings > About; the alternatives-managed vendor emblem had to be
  overridden. `os-release` also lacked `LOGO=`.
- The installer launcher hook copied an SVG into `hicolor/256x256/apps`
  instead of `hicolor/scalable/apps`.
- `/etc/gdm3/greeter.dconf-defaults` still pointed at Debian's removed
  `/usr/share/images/vendor-logos/...` path, leaving a dangling `vendor-logos`
  symlink after cleanup.

Fixes:

- All branding SVGs are mode `0644`; `0500-calamares-launcher.chroot` uses
  `install -m 0644` into `hicolor/scalable/apps/install-aureon.svg` and
  `remove-installer-launcher.sh` removes both scalable and legacy paths.
- `9800-aureon-theme.hook.chroot` replaces the vendor emblem symlink with the
  AUREON logo, overrides Fluent-red `distributor-logo.svg`, installs
  `aureon-logo.svg` into hicolor/Fluent icon themes, and patches both GDM
  greeter-default files (`/etc/gdm3/greeter.dconf-defaults` is also shipped
  with the AUREON logo path). `os-release` declares `LOGO=aureon-logo`.
- `aureon.script` loads `logo.png`/`text-logo.png`; the PNGs are rendered from
  the authoritative SVGs by `scripts/generate-plymouth-pngs.py` (Inter font),
  and unused SVG duplicates were removed from the theme directory.
- `tests/validate-release-config.py` and `tests/static-checks.sh` were updated
  for current filenames and branding/Plymouth safeguards; docs were reconciled;
  stray empty `Checking`/`Configuring` files were removed.

Static verification (2026-12-27): `bash tests/static-checks.sh`,
`python3 tests/validate-dconf.py`, and `python3 tests/validate-release-config.py`
all passed. No ISO rebuild, VM boot, or runtime GNOME/Plymouth/Calamares test
was possible in this environment.

---

## 11. Fix-all follow-up (2026-12-27)

Changes addressing the remaining source-addressable issues:

- **Fluent theme pins:** `9800-aureon-theme.hook.chroot` pins Fluent GTK to
  `2026-12-26` (`781a4b267faf55935141bdbd86af6a726c24ffaf`) and Fluent
  icon/cursor to `2026-07-27` (`c70c2441bcf2ab8bbc267e55635c76d69f659a8b`).
  The hook fetches each tag ref shallowly, checks out `FETCH_HEAD`, and fails
  unless `git rev-parse HEAD` equals the pinned commit. Cursor themes
  (`Fluent-cursors`, `Fluent-dark-cursors`) are preserved during icon-theme
  pruning.
- **Calamares display manager:** `displaymanager.conf` narrowed from seven
  candidates to `displaymanagers: [gdm]`, matching `DMgdm` and the installed
  `gdm3` package.
- **amd64-only build scope:** `build.sh` and `auto/config` reject `i386`,
  `armhf`, `arm64`, and unknown architectures; help text, docs, and tests state
  `amd64` as the only supported target. `auto/config` continues to forward
  `PROJECT_NAME`, `ISO_VOLUME`, `DISTRIBUTION`, and `ARCH` overrides.
- **Shell/QML lint:** fixed shellcheck findings in hooks `8030`, `8090`,
  `8100`, `8110`, and `5000`, `aureon-tor` nft chain brace quoting, and
  `release-clean.sh` declarations/printf formatting/protected paths. Fixed
  `show.qml` qmllint warnings by removing the unused `QtQuick.Controls` import
  and qualifying `root.currentSlide`, `root.totalSlides`, and `root.getSource`.
- **Tests:** added `tests/validate-calamares.py` (PyYAML optional) and
  `tests/validate-docs.py`; extended `tests/validate-release-config.py` with
  Fluent pin and cursor-preservation checks; extended
  `tests/static-checks.sh` with shellcheck (when available), architecture
  rejection/forwarding checks, and Calamares/docs validation; removed dead
  substitution code from `tests/validate-dconf.py`.
- **Docs:** reconciled stale counts, duplicate section numbering, removed
  `install-extensions.sh`, architecture/display-manager/pin descriptions, and
  tool availability across README, BUILD, CHANGELOG, PROJECT_STATE, and docs.

Validation (executed 2026-12-27 with validation tools extracted under
`/tmp/opencode`, not host-installed):

- `bash tests/static-checks.sh` passed (shell syntax, dconf/216 keys against
  329 schemas, grep/XML/permission/branding/Plymouth/desktop/package/color/
  architecture checks).
- `python3 tests/validate-dconf.py`, `validate-release-config.py`,
  `validate-calamares.py` (16 YAML files parsed; 25 sequence modules present),
  and `validate-docs.py` (38 local links across 17 docs) passed.
- `shellcheck -x -S info` passed on 54 shell files; Qt6 `qmllint` on
  `calamares/branding/aureon/show.qml` exited 0; `git ls-remote --tags` verified
  the pinned tag commits.
- Not run: clean ISO build, initramfs regeneration, QEMU/VMware BIOS/UEFI boot,
  live GNOME/Plymouth/Calamares runtime checks (same environment blockers).
