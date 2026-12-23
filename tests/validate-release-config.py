#!/usr/bin/env python3
"""Validate GNOME extensions, Plymouth theme and bootloader configuration."""
import glob
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
INCLUDES = os.path.join(ROOT, "config/includes.chroot")
EXT_DIR = os.path.join(INCLUDES, "usr/share/gnome-shell/extensions")
PLYMOUTH_DIR = os.path.join(INCLUDES, "usr/share/plymouth/themes/aureon")
SHELL_VERSION = "48"

errors = []
ok = []


def fail(msg):
    errors.append(msg)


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

# 2. Plymouth theme must be self-contained inside ImageDir so the initramfs hook copies it.
plymouth_conf = os.path.join(INCLUDES, "etc/plymouth/plymouthd.conf")
if 'Theme=aureon' not in open(plymouth_conf, encoding="utf-8").read():
    fail("plymouthd.conf does not select the aureon theme")
for suffix in (".plymouth.in", ".script.in"):
    if not os.path.isfile(os.path.join(PLYMOUTH_DIR, "aureon" + suffix)):
        fail(f"missing Plymouth theme file: aureon{suffix}")
script_path = os.path.join(PLYMOUTH_DIR, "aureon.script.in")
if os.path.isfile(script_path):
    script = open(script_path, encoding="utf-8").read()
    plymouth_file = os.path.join(PLYMOUTH_DIR, "aureon.plymouth.in")
    image_dir = ""
    if os.path.isfile(plymouth_file):
        m = re.search(r"ImageDir\s*=\s*(\S+)", open(plymouth_file, encoding="utf-8").read())
        image_dir = m.group(1) if m else ""
        if image_dir != "/" + os.path.relpath(PLYMOUTH_DIR, INCLUDES):
            fail(f"aureon.plymouth.in ImageDir mismatch: {image_dir}")
    images = re.findall(r'Image\s*\(\s*"([^"]+)"\s*\)', script)
    if not images:
        fail("Plymouth script loads no images")
    for image in images:
        if os.path.isabs(image):
            fail(f"Plymouth script uses absolute image path (not in initramfs): {image}")
        elif not os.path.isfile(os.path.join(PLYMOUTH_DIR, image)):
            fail(f"Plymouth script references missing image: {image}")
    ok.append(f"Plymouth theme self-contained ({len(images)} images in ImageDir)")

boot_append = open(os.path.join(ROOT, "auto/config"), encoding="utf-8").read()
if "quiet splash" not in boot_append:
    fail("auto/config --bootappend-live lacks 'quiet splash'")
grub_cfg = os.path.join(ROOT, "config/includes.binary/boot/grub/grub.cfg")
if "quiet splash" not in open(grub_cfg, encoding="utf-8").read():
    fail("live GRUB menu entry lacks 'quiet splash'")
ok.append("quiet splash present in live boot parameters")

# 3. Both BIOS and UEFI GRUB packages must be present, with no conflicting grub-pc.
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

bootloader_conf = os.path.join(INCLUDES, "etc/calamares/modules/bootloader.conf.in")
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
