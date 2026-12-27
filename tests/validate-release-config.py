#!/usr/bin/env python3
"""Validate GNOME extensions, branding assets, Plymouth theme and bootloader configuration."""
import glob
import json
import os
import re
import stat
import sys
import xml.etree.ElementTree as ET

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
INCLUDES = os.path.join(ROOT, "config/includes.chroot")
EXT_DIR = os.path.join(INCLUDES, "usr/share/gnome-shell/extensions")
PLYMOUTH_DIR = os.path.join(INCLUDES, "usr/share/plymouth/themes/aureon")
BRAND_DIR = os.path.join(INCLUDES, "etc/calamares/branding/aureon")
ASSETS_DIR = os.path.join(INCLUDES, "usr/share/aureonos/assets")
SHELL_VERSION = "48"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"

errors = []
ok = []


def fail(msg):
    errors.append(msg)


def world_readable(path):
    return bool(os.stat(path).st_mode & stat.S_IROTH)


def check_svg(path, label):
    if not os.path.isfile(path):
        fail(f"missing branding SVG: {label}")
        return
    if not world_readable(path):
        fail(f"branding SVG is not world-readable: {label}")
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as exc:
        fail(f"invalid SVG XML in {label}: {exc}")
        return
    if not root.tag.endswith("svg"):
        fail(f"unexpected root element in {label}: {root.tag}")


def check_includes_target(value, label):
    if not value.startswith("/"):
        fail(f"{label} is not an absolute path: {value!r}")
        return
    path = os.path.join(INCLUDES, value.lstrip("/"))
    if not os.path.isfile(path):
        fail(f"{label} target missing in includes.chroot: {value}")
    elif not world_readable(path):
        fail(f"{label} target is not world-readable: {value}")


# 1. Enabled extensions must be shipped and compatible with the target GNOME Shell.
enabled_file = os.path.join(INCLUDES, "etc/dconf/db/local.d/00-aureon-extensions")
text = open(enabled_file, encoding="utf-8").read()
match = re.search(r"enabled-extensions=\[(.*?)\]", text, re.S)
if not match:
    fail("00-aureon-extensions: no enabled-extensions list found")
    enabled = []
else:
    enabled = re.findall(r"'([^']+)'", match.group(1))
    if not enabled:
        fail("00-aureon-extensions: enabled-extensions is empty")
    for uuid in enabled:
        meta_path = os.path.join(EXT_DIR, uuid, "metadata.json")
        if not os.path.isfile(meta_path):
            fail(f"enabled extension is not shipped: {uuid}")
            continue
        meta = json.load(open(meta_path, encoding="utf-8"))
        if meta.get("uuid") != uuid:
            fail(f"{uuid}: metadata.json uuid is {meta.get('uuid')!r}")
        versions = [str(v) for v in meta.get("shell-version", [])]
        if SHELL_VERSION not in versions:
            fail(f"{uuid}: does not declare GNOME Shell {SHELL_VERSION} support ({versions})")
    ok.append(f"{len(enabled)} enabled extensions shipped and Shell {SHELL_VERSION} compatible")

# 2. Branding assets and desktop/login integration.
for name in ("logo.svg", "text-logo.svg", "dark-text-logo.svg"):
    check_svg(os.path.join(ASSETS_DIR, name), f"/usr/share/aureonos/assets/{name}")
for rel in (
    "usr/share/pixmaps/aureon-logo.svg",
    "usr/share/pixmaps/distributor-logo.svg",
    "usr/share/gnome/about-logo.svg",
):
    check_svg(os.path.join(INCLUDES, rel), f"/{rel}")

for svg in sorted(glob.glob(os.path.join(BRAND_DIR, "*.svg"))):
    check_svg(svg, f"/etc/calamares/branding/aureon/{os.path.basename(svg)}")
if not glob.glob(os.path.join(BRAND_DIR, "*.svg")):
    fail("no Calamares branding SVG assets found")
ok.append("branding SVG assets present, valid XML and world-readable")

# No shipped include file may be unreadable by the live desktop user.
unreadable = []
for dirpath, _, filenames in os.walk(INCLUDES):
    for filename in filenames:
        path = os.path.join(dirpath, filename)
        if not os.path.islink(path) and not world_readable(path):
            unreadable.append("/" + os.path.relpath(path, INCLUDES))
if unreadable:
    fail("world-unreadable files under includes.chroot: " + ", ".join(unreadable[:10]))
else:
    ok.append("all files under includes.chroot are world-readable")

for os_release in ("etc/os-release", "usr/lib/os-release"):
    path = os.path.join(INCLUDES, os_release)
    if not os.path.isfile(path):
        fail(f"missing os-release file: /{os_release}")
    elif not re.search(r"^LOGO=aureon-logo$", open(path, encoding="utf-8").read(), re.M):
        fail(f"/{os_release} does not declare LOGO=aureon-logo")

arcmenu = open(
    os.path.join(INCLUDES, "etc/dconf/db/local.d/10-arcmenu"), encoding="utf-8"
).read()
m = re.search(r"^menu-button-icon='([^']+)'$", arcmenu, re.M)
if not m:
    fail("10-arcmenu: menu-button-icon not found")
else:
    arc_value = m.group(1)
    if arc_value.startswith("/"):
        check_includes_target(arc_value, "ArcMenu menu-button-icon")
    elif arc_value not in ("aureon-logo", "distributor-logo"):
        fail(f"ArcMenu menu-button-icon has unsupported value: {arc_value!r}")

gdm_defaults = open(
    os.path.join(INCLUDES, "etc/dconf/db/gdm.d/00-aureon-login"), encoding="utf-8"
).read()
m = re.search(r"^logo='([^']+)'$", gdm_defaults, re.M)
if not m:
    fail("00-aureon-login: GDM logo not found")
else:
    check_includes_target(m.group(1), "GDM logo")

greeter_defaults = os.path.join(INCLUDES, "etc/gdm3/greeter.dconf-defaults")
if not os.path.isfile(greeter_defaults):
    fail("missing /etc/gdm3/greeter.dconf-defaults AUREON override")
elif "logo='/usr/share/aureonos/assets/logo.svg'" not in open(
    greeter_defaults, encoding="utf-8"
).read():
    fail("greeter.dconf-defaults does not point at the AUREON logo")

theme_hook = open(
    os.path.join(ROOT, "config/hooks/live/9800-aureon-theme.hook.chroot"),
    encoding="utf-8",
).read()
for needle in (
    "emblem-vendor.svg",
    "aureon-logo.svg",
    "distributor-logo.svg",
    "greeter.dconf-defaults",
):
    if needle not in theme_hook:
        fail(f"9800-aureon-theme hook missing AUREON override for {needle}")

for variable, value in (
    ("FLUENT_GTK_URL", "https://github.com/vinceliuice/Fluent-gtk-theme.git"),
    ("FLUENT_GTK_TAG", "2026-12-26"),
    ("FLUENT_GTK_COMMIT", "781a4b267faf55935141bdbd86af6a726c24ffaf"),
    ("FLUENT_ICON_URL", "https://github.com/vinceliuice/Fluent-icon-theme.git"),
    ("FLUENT_ICON_TAG", "2026-07-27"),
    ("FLUENT_ICON_COMMIT", "c70c2441bcf2ab8bbc267e55635c76d69f659a8b"),
):
    if f'{variable}="{value}"' not in theme_hook:
        fail(f"9800-aureon-theme hook pin mismatch for {variable}: expected {value}")
if "rev-parse HEAD" not in theme_hook:
    fail("9800-aureon-theme hook does not verify cloned HEAD against pinned commits")
for needle in ("fetch --quiet --depth 1", "refs/tags/", "checkout", "FETCH_HEAD"):
    if needle not in theme_hook:
        fail(f"9800-aureon-theme hook pin checkout missing {needle!r}")
if "git clone --depth=1 https://github.com/vinceliuice" in theme_hook or "git clone --depth 1" in theme_hook:
    fail("9800-aureon-theme hook still performs an unpinned upstream clone")
if "Fluent-red|Fluent-red-dark|Fluent-red-light|Fluent-cursors|Fluent-dark-cursors" not in theme_hook:
    fail("9800-aureon-theme hook cleanup does not preserve Fluent cursor themes")
ok.append("Fluent GTK/icon/cursor themes pinned to commits and cursor themes preserved")

installer_desktop = os.path.join(
    INCLUDES, "etc/skel/Desktop/install-aureonos.desktop"
)
if not os.path.isfile(installer_desktop):
    fail("missing live installer desktop shortcut")
elif "Icon=install-aureon" not in open(installer_desktop, encoding="utf-8").read():
    fail("installer desktop shortcut does not use Icon=install-aureon")

launcher_hook = open(
    os.path.join(ROOT, "config/hooks/normal/0500-calamares-launcher.chroot"),
    encoding="utf-8",
).read()
if "/usr/share/icons/hicolor/scalable/apps/install-aureon.svg" not in launcher_hook:
    fail("0500-calamares-launcher does not install icon into hicolor/scalable/apps")
if "install -m 0644" not in launcher_hook:
    fail("0500-calamares-launcher does not install icon with mode 0644")
cleanup_script = open(
    os.path.join(
        INCLUDES, "usr/local/lib/calamares/remove-installer-launcher.sh"
    ),
    encoding="utf-8",
).read()
if "/usr/share/icons/hicolor/scalable/apps/install-aureon.svg" not in cleanup_script:
    fail("remove-installer-launcher.sh does not remove scalable installer icon")

branding_desc = open(os.path.join(BRAND_DIR, "branding.desc"), encoding="utf-8").read()
for key in ("productLogo", "productIcon", "productWelcome", "productBottom"):
    m = re.search(rf'^\s*{key}:\s*"([^"]+)"', branding_desc, re.M)
    if not m:
        fail(f"branding.desc missing {key}")
    else:
        check_includes_target(m.group(1), f"Calamares {key}")
show_qml = open(os.path.join(BRAND_DIR, "show.qml"), encoding="utf-8").read()
for src in sorted(set(re.findall(r'["\']([^"\']+\.svg)["\']', show_qml))):
    if os.path.isabs(src):
        fail(f"Calamares show.qml uses absolute SVG path: {src}")
    elif not os.path.isfile(os.path.join(BRAND_DIR, src)):
        fail(f"Calamares show.qml references missing SVG: {src}")
ok.append("GNOME About/GDM/ArcMenu/Calamares/installer branding integration checks passed")

# 3. Plymouth theme must be self-contained inside ImageDir so the initramfs hook copies it.
plymouth_conf = os.path.join(INCLUDES, "etc/plymouth/plymouthd.conf")
if "Theme=aureon" not in open(plymouth_conf, encoding="utf-8").read():
    fail("plymouthd.conf does not select the aureon theme")
for suffix in (".plymouth", ".script"):
    if not os.path.isfile(os.path.join(PLYMOUTH_DIR, "aureon" + suffix)):
        fail(f"missing Plymouth theme file: aureon{suffix}")

plymouth_file = os.path.join(PLYMOUTH_DIR, "aureon.plymouth")
script_path = os.path.join(PLYMOUTH_DIR, "aureon.script")
if os.path.isfile(plymouth_file) and os.path.isfile(script_path):
    plymouth_text = open(plymouth_file, encoding="utf-8").read()
    m = re.search(r"ImageDir\s*=\s*(\S+)", plymouth_text)
    if not m or m.group(1) != "/" + os.path.relpath(PLYMOUTH_DIR, INCLUDES):
        fail(f"aureon.plymouth ImageDir mismatch: {m.group(1) if m else 'missing'}")
    m = re.search(r"ScriptFile\s*=\s*(\S+)", plymouth_text)
    if not m or m.group(1) != "/" + os.path.relpath(script_path, INCLUDES):
        fail(f"aureon.plymouth ScriptFile mismatch: {m.group(1) if m else 'missing'}")
    script = open(script_path, encoding="utf-8").read()
    images = re.findall(r'Image\s*\(\s*"([^"]+)"\s*\)', script)
    if not images:
        fail("Plymouth script loads no images")
    for image in images:
        if os.path.isabs(image):
            fail(f"Plymouth script uses absolute image path (not in initramfs): {image}")
            continue
        if image.lower().endswith(".svg"):
            fail(f"Plymouth script loads unsupported SVG image: {image}")
            continue
        image_path = os.path.join(PLYMOUTH_DIR, image)
        if not os.path.isfile(image_path):
            fail(f"Plymouth script references missing image: {image}")
            continue
        if image.lower().endswith(".png"):
            with open(image_path, "rb") as handle:
                if handle.read(8) != PNG_SIGNATURE:
                    fail(f"Plymouth image is not a valid PNG: {image}")
    stray_svgs = sorted(
        name for name in os.listdir(PLYMOUTH_DIR) if name.lower().endswith(".svg")
    )
    if stray_svgs:
        fail("Plymouth theme contains unused SVG assets: " + ", ".join(stray_svgs))
    ok.append(f"Plymouth theme self-contained ({len(images)} PNG images in ImageDir)")

boot_append = open(os.path.join(ROOT, "auto/config"), encoding="utf-8").read()
if "quiet splash" not in boot_append:
    fail("auto/config --bootappend-live lacks 'quiet splash'")
grub_cfg = os.path.join(ROOT, "config/includes.binary/boot/grub/grub.cfg")
if "quiet splash" not in open(grub_cfg, encoding="utf-8").read():
    fail("live GRUB menu entry lacks 'quiet splash'")
ok.append("quiet splash present in live boot parameters")

# 4. Both BIOS and UEFI GRUB packages must be present, with no conflicting grub-pc.
packages = set()
for path in glob.glob(os.path.join(ROOT, "config/package-lists/*.chroot")):
    for line in open(path, encoding="utf-8"):
        line = line.split("#", 1)[0].strip()
        if line:
            packages.add(line)
for pkg in ("grub-pc-bin", "grub-efi-amd64", "grub-efi-amd64-signed", "shim-signed", "efibootmgr"):
    if pkg not in packages:
        fail(f"missing GRUB package in config/package-lists: {pkg}")
if "grub-pc" in packages:
    fail("grub-pc conflicts with grub-efi-amd64; use grub-pc-bin instead")
ok.append("BIOS (grub-pc-bin) and UEFI GRUB packages present without conflict")

bootloader_conf = os.path.join(INCLUDES, "etc/calamares/modules/bootloader.conf")
conf_text = open(bootloader_conf, encoding="utf-8").read()
m = re.search(r'^\s*grubInstall:\s*"([^"]+)"', conf_text, re.M)
wrapper = m.group(1) if m else ""
wrapper_path = os.path.join(INCLUDES, wrapper.lstrip("/"))
if not wrapper or not os.path.isfile(wrapper_path):
    fail(f"Calamares grubInstall target missing: {wrapper}")
elif not os.access(wrapper_path, os.X_OK):
    fail(f"Calamares grubInstall wrapper is not executable: {wrapper}")
else:
    wrapper_body = open(wrapper_path, encoding="utf-8").read()
    if "/usr/sbin/grub-install" not in wrapper_body:
        fail("grub-install wrapper does not invoke /usr/sbin/grub-install")
    ok.append("Calamares bootloader diagnostics wrapper present and executable")

for line in ok:
    print(f"[ OK ] {line}")
if errors:
    print("\n".join("[FAIL] " + e for e in errors), file=sys.stderr)
    sys.exit(1)
