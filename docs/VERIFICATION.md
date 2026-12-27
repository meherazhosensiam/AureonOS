# AUREON OS — Verification Report

Date: 2026-12-21 (initial); updated 2026-12-27

Workspace: `/home/siyam/AureonOS-refactor`, branch `refactor/audit`  
Baseline: `845b9258e19970786849285d555ee10743b3dfb8`, preserved by tag `pre-refactor`  
Original repository: `/home/siyam/AureonOS` untouched (root-owned, not writable by the session user)

This report distinguishes static validation from build/boot/install testing. No ISO was generated in this environment.

## 1. Environment / preflight

Command (initial run): `bash /home/siyam/.config/opencode/skills/cyber-os-livebuild/scripts/preflight.sh`

Observed:

- Host: Debian GNU/Linux 13 (`trixie`).
- `live-build`: `1:20250505+deb13u1` — present.
- `xorriso`: present; `mksquashfs`: present.
- `debootstrap`: **not found**.
- `qemu-system-x86_64`: **not found**.
- Host-wide `shellcheck`, PyYAML, and Qt QML tools: not installed; on 2026-12-27 `shellcheck` 0.10.0, PyYAML 6.0.2, and Qt6 `qmllint` 6.8.2 (with Qt libraries/deps) were extracted under `/tmp/opencode` and used for the validation in section 5d.
- Session user is not root; no passwordless sudo. Host disk has ~17 GB free and memory is limited (~2.3 GiB total), far below the recommended build requirements.
- The skill preflight's disk check printed `df: options -P and --output are mutually exclusive`, so its free-space value was unavailable (`?G`). This is a limitation of that external script, not of AUREON OS.
- `PROJECT_STATE.md` was reported missing during the initial run; it has since been added.

**Consequence:** full `lb build`, QEMU boot, and Calamares install tests are blocked. They are reported as *not tested*, not as passed.

## 2. Static checks (executed and passed; current counts)

Command: `./tests/static-checks.sh`

| Check | Result |
|---|---|
| Shell syntax: `build.sh`, `release-clean.sh`, `auto/config`, `auto/clean` | Passed (`bash -n`) |
| Hook syntax | Passed — 12 Bash hooks via `bash -n`, 34 POSIX hooks via `sh -n` |
| Calamares cleanup script and helper scripts | Passed (`sh -n` / `bash -n`) |
| Python syntax of validation scripts | Passed (`ast.parse`) |
| dconf local and GDM databases | `dconf compile` passed |
| dconf key/schema/type validation | Passed — 216 keys against 329 compiled schemas (`tests/validate-dconf.py`) |
| Branding/release configuration | Passed (`tests/validate-release-config.py`) |
| Calamares YAML and module checks | Passed with extracted PyYAML (`tests/validate-calamares.py`); host-wide run prints `[SKIP]` when PyYAML is absent |
| Documentation links | Passed — 38 local links across 17 Markdown files (`tests/validate-docs.py`) |
| Desktop entries | `desktop-file-validate` passed on 4 entries |
| Package names in both `config/package-lists/*.chroot` | 105 unique names; all found by `apt-cache show` on the trixie host |
| Machine-specific `/home/siam` paths under `config/` | None |
| AUREON identity colors in Calamares/GRUB branding | `#D90429`, `#16A34A`, `#101820`, `#F8FAFC` all present |
| Architecture handling | `build.sh --dry-run` accepts default `amd64`; `i386`, `armhf`, and `arm64` are rejected by both `build.sh` and `auto/config` |
| `auto/config` overrides | With a stubbed `lb`, `ARCH=amd64`, `DISTRIBUTION=trixie`, `ISO_VOLUME=TESTVOL`, and `PROJECT_NAME="Test OS"` are forwarded as `--architectures`, `--distribution`, `--iso-volume`, and `--iso-application` |

Additional checks from the remediation phases:

- `./build.sh --dry-run` completed without root and printed resolved overrides. Earlier historical runs forwarded `bookworm`/`TESTVOL`/`Test OS`; the current static check likewise verifies option forwarding.
- A fake `/target` tree containing the launcher artifacts was cleaned by `remove-installer-launcher.sh`; no unexpected files remained.
- `release-clean.sh --dry-run --force` with `AUREON_ACTIVE_LOG` set skipped the active log and listed only the old log for removal; both files remained after the dry run.
- `git status --short` was clean after each commit at the time of those runs; no commits were pushed. The current working tree contains uncommitted 2026-12-27 changes.

## 3. Checks unavailable at initial run (later addressed in 5d)

| Intended check | Initial status | Current status |
|---|---|---|
| `shellcheck` on hooks/scripts | Not run — binary unavailable | Passed in 5d using shellcheck 0.10.0 extracted under `/tmp/opencode` |
| YAML parse of Calamares configs | Not run — PyYAML unavailable | Passed in 5d using PyYAML 6.0.2 extracted under `/tmp/opencode` |
| QSS/QML validation | Not run — no headless Qt/QML validator available | Static `qmllint` passed on `show.qml` in 5d; no runtime QML/GNOME rendering test |
| Package availability against a freshly updated trixie mirror | Partially verified — host `apt-cache` index only | Unchanged; no `apt-get update` run |
| `dconf` runtime values in a GNOME session | Not run — no booted session | Unchanged; static schema/type validation only |

## 4. Explicitly not tested

- ISO generation (`lb build`).
- BIOS and UEFI boot.
- Live GNOME desktop startup and visual appearance.
- GNOME Shell extension loading.
- Calamares launch, partitioning, user creation, and bootloader installation.
- Post-install removal of the installer launcher on a real installed system.
- Network/audio/graphics behavior in a VM or on physical hardware.

Do not interpret the static results as evidence that any of these work at runtime.

## 5. Remediation safety

- Work was performed only in the writable copy.
- The pre-existing uncommitted state (1,315 deletions + 6 modifications) was preserved as commit `ff0b48f`.
- Rollback point: `git reset --hard pre-refactor` in the copy would restore the original copied state; the original repository remains a second recovery source.
- No destructive Git commands were used on user work, and no refactor commits were pushed.

## 5b. Bootloader / GNOME / Plymouth verification (2026-12-22 second phase)

Additional checks executed and passed:

| Check | Result |
|---|---|
| `tests/validate-dconf.py` | Passed — all 216 keys across `local.d` and `gdm.d` have full `/org/gnome/...` paths, exist in compiled GSettings schemas, parse as the declared GVariant type, pass `range_check`, and do not conflict within a database; 329 schemas compiled with `glib-compile-schemas --strict` |
| `tests/validate-release-config.py` | Passed — 17 enabled extensions shipped and GNOME Shell 48 compatible; 5 Plymouth images inside `ImageDir`; `quiet splash` in live parameters; `grub-pc-bin` + UEFI GRUB packages without `grub-pc` conflict; diagnostics wrapper present and executable |
| Empirical dconf control | Short `[desktop/interface]` written to `/desktop/interface/` and ignored by `gsettings`; full `[org/gnome/desktop/interface]` returned `'Fluent-red'` |
| `calamares-grub-install --version` | Passed (exit 0, forwarded output) |
| `calamares-grub-install --target=i386-pc --recheck --force /dev/aureon-nonexistent` | Failed as expected (exit 1); stderr and diagnostic error line forwarded; no disk modified |
| `apt-cache depends grub-pc-bin` / `grub-efi-amd64` | No conflict; `grub-pc-bin` ships `/usr/lib/grub/i386-pc/boot.img` and `modinfo.sh` |
| Built ISO evidence (pre-fix artifacts, inspected) | `live-image-amd64.packages` had EFI GRUB only and `live-image-amd64.files` had 0 `i386-pc` entries — root cause confirmed; generated artifacts were not modified |

Still not run (same blockers as section 1): clean `lb build`, QEMU/VMware
Legacy BIOS and UEFI boot, Calamares installation (MBR/GPT), Plymouth visual
animation, GNOME live-session extension activation, and new-user defaults.
Detailed root causes and file-level changes: `docs/IMPLEMENTATION_REPORT.md`.

## 5c. Branding/Plymouth repair verification (2026-12-27)

Static checks executed and passed:

| Check | Result |
|---|---|
| `bash tests/static-checks.sh` | Passed — shell syntax (12 bash/34 sh hooks), dconf compile and 216 keys against 329 schemas, 17 enabled Shell-48 extensions, branding SVG XML/permissions and GNOME About/GDM/ArcMenu/Calamares/installer integration, 5 Plymouth PNG images, 4 desktop entries, 105 package names, no `/home/siam`, branding colors |
| `python3 tests/validate-dconf.py` | Passed — 216 keys validated |
| `python3 tests/validate-release-config.py` | Passed — extensions, branding integration, Plymouth ImageDir/ScriptFile/PNG signature and no SVG theme assets, `quiet splash`, BIOS+UEFI GRUB wrapper |
| `FONTCONFIG_FILE=... python3 scripts/generate-plymouth-pngs.py` | Regenerated `logo.png` (1024x1024) and `text-logo.png` (1200x300) deterministically from authoritative SVGs using Inter from chroot fonts |

Notes:

- Supersedes earlier notes about duplicate `/usr/share/calamares/branding/aureon`
  copies and template substitution: the current working tree uses a single
  branding copy under `/etc/calamares/branding/aureon` and concrete non-template
  files.
- Existing `chroot/`, `binary/`, `cache/` outputs were built 2026-12-23/24 from
  the pre-fix tree and were not modified; no ISO is present.
- Not run: clean ISO build, initramfs regeneration, QEMU/VMware BIOS/UEFI boot,
  live GNOME session (About/GDM/ArcMenu/installer icon), Calamares installation,
  Plymouth visual animation.

## 5d. Fix-all follow-up validation (2026-12-27)

Tools used from `/tmp/opencode` (not host-installed): `shellcheck` 0.10.0
extracted from Debian package, PyYAML 6.0.2 extracted from `python3-yaml`, Qt6
`qmllint` 6.8.2 and `libqt6qmlcompiler6` extracted with Qt libraries from the
pre-fix `chroot/` used only via `LD_LIBRARY_PATH`.

| Check | Result |
|---|---|
| `shellcheck -x -S info` on 54 shell files (hooks, `build.sh`, `release-clean.sh`, `auto/config`, `auto/clean`, `aureon-tor`, `aureon-cleanup.sh`, `calamares-grub-install`, Calamares helper) | Passed with no findings |
| `PYTHONPATH=... python3 tests/validate-calamares.py` | Passed — 16 Calamares YAML files parse; 25 sequence modules exist in installed Calamares modules; `displaymanager.conf` is `gdm`-only; Plymouth, unpackfs, shellprocess, packages, users, and branding checks pass |
| `qmllint` on `config/includes.chroot/etc/calamares/branding/aureon/show.qml` | Exited 0 with no warnings after removing unused `QtQuick.Controls` import and qualifying `root.currentSlide`, `root.totalSlides`, `root.getSource` |
| `bash tests/static-checks.sh` (with extracted `shellcheck` and PyYAML on `PATH`/`PYTHONPATH`) | Passed — shell syntax, shellcheck, dconf/216 keys, branding/Plymouth/GRUB checks, Fluent pins, Calamares/docs validation, amd64-only architecture, `auto/config` override forwarding, desktop entries, 105 package names, branding colors, no `/home/siam` |
| `python3 tests/validate-docs.py` | Passed — 38 local links across 17 documentation files resolve |
| `git ls-remote --tags` | Verified Fluent GTK `2026-12-26` = `781a4b267faf55935141bdbd86af6a726c24ffaf` and icon `2026-07-27` = `c70c2441bcf2ab8bbc267e55635c76d69f659a8b`; hook fetches each tag shallowly and fails unless `git rev-parse HEAD` matches |
| `release-clean.sh --dry-run --force` | Passed; active log protection and updated protected paths verified without deletion |
| `git diff --check` | Passed (no whitespace errors) |

Still not run: clean ISO build, initramfs regeneration, QEMU/VMware BIOS/UEFI
boot, live GNOME/Plymouth/Calamares runtime checks, and real Calamares installs.
The Fluent pin checkout logic was statically validated and tag commits were
verified remotely; a full build-time clone was not executed because no ISO build
was possible.

## 6. Reproducing the static checks

```bash
cd /home/siyam/AureonOS-refactor
./tests/static-checks.sh
python3 tests/validate-dconf.py
python3 tests/validate-release-config.py
python3 tests/validate-calamares.py
python3 tests/validate-docs.py
./build.sh --dry-run
```

If `python3-yaml` or `shellcheck` is not installed host-wide,
`validate-calamares.py` reports a skip and `static-checks.sh` warns and skips
shellcheck; install those tools or point `PYTHONPATH`/`PATH` at the extracted
copies used in section 5d.

For a full validation on a suitable root machine with `debootstrap` and QEMU available:

```bash
sudo ./build.sh --clean
./tests/static-checks.sh
# then boot the generated ISO in BIOS and UEFI modes and perform a full Calamares install
```
