#!/usr/bin/env python3
"""Validate Calamares YAML configuration and module wiring.

Requires PyYAML (python3-yaml). When PyYAML is not installed, the check is
reported as skipped so the static test suite can still run on a minimal host.
"""
import glob
import os
import sys

try:
    import yaml
except ImportError:
    print("[SKIP] PyYAML unavailable; Calamares YAML parsing skipped")
    sys.exit(0)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
INCLUDES = os.path.join(ROOT, "config/includes.chroot")
CALAMARES = os.path.join(INCLUDES, "etc/calamares")
MODULES = os.path.join(CALAMARES, "modules")
branding_dir = os.path.join(CALAMARES, "branding/aureon")

errors = []
ok = []


def fail(msg):
    errors.append(msg)


def load_yaml(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return yaml.safe_load(handle)
    except yaml.YAMLError as exc:
        fail(f"invalid YAML in {os.path.relpath(path, ROOT)}: {exc}")
        return None


# 1. Every Calamares config/branding descriptor must be valid YAML.
yaml_files = sorted(
    glob.glob(os.path.join(CALAMARES, "*.conf"))
    + glob.glob(os.path.join(MODULES, "*.conf"))
    + glob.glob(os.path.join(CALAMARES, "branding/*/branding.desc"))
)
if not yaml_files:
    fail("no Calamares YAML files found")
for path in yaml_files:
    try:
        with open(path, encoding="utf-8") as handle:
            list(yaml.safe_load_all(handle))
    except yaml.YAMLError as exc:
        fail(f"invalid YAML in {os.path.relpath(path, ROOT)}: {exc}")
ok.append(f"{len(yaml_files)} Calamares YAML files parse")

# 2. settings.conf wiring.
settings = load_yaml(os.path.join(CALAMARES, "settings.conf"))
if not isinstance(settings, dict):
    fail("settings.conf does not define a YAML mapping")
    settings = {}
branding = settings.get("branding")
if branding != "aureon":
    fail(f"settings.conf branding must be 'aureon' (got {branding!r})")
if not os.path.isdir(branding_dir):
    fail("configured branding directory is missing: branding/aureon")
if not settings.get("modules-search"):
    fail("settings.conf has no modules-search paths")

sequence_modules = set()
sequence = settings.get("sequence")
if not isinstance(sequence, list) or not sequence:
    fail("settings.conf sequence is missing or empty")
else:
    for index, stage in enumerate(sequence):
        if not isinstance(stage, dict) or len(stage) != 1:
            fail(f"settings.conf sequence entry {index} must contain one phase key")
            continue
        (phase, modules) = next(iter(stage.items()))
        if phase not in ("show", "exec"):
            fail(f"settings.conf sequence entry {index} has unknown phase {phase!r}")
        if not isinstance(modules, list) or not modules:
            fail(f"settings.conf phase {phase!r} has no modules")
            continue
        sequence_modules.update(str(module) for module in modules)

required_modules = {
    "partition",
    "mount",
    "unpackfs",
    "users",
    "displaymanager",
    "bootloader",
    "plymouthcfg",
    "shellprocess",
    "umount",
}
missing_required = sorted(required_modules - sequence_modules)
if missing_required:
    fail("settings.conf sequence is missing modules: " + ", ".join(missing_required))

chroot_modules = os.path.join(
    ROOT, "chroot/usr/lib/x86_64-linux-gnu/calamares/modules"
)
if os.path.isdir(chroot_modules):
    installed = set(os.listdir(chroot_modules))
    missing = sorted(sequence_modules - installed)
    if missing:
        fail("sequence modules not installed in generated chroot: " + ", ".join(missing))
    else:
        ok.append(
            f"{len(sequence_modules)} sequence modules exist in installed Calamares modules"
        )

# 3. Module-specific assertions (avoid silent fallback to upstream defaults).
displaymanager = load_yaml(os.path.join(MODULES, "displaymanager.conf")) or {}
if displaymanager.get("displaymanagers") != ["gdm"]:
    fail(
        "displaymanager.conf must configure only gdm "
        f"(got {displaymanager.get('displaymanagers')!r})"
    )

plymouth = load_yaml(os.path.join(MODULES, "plymouthcfg.conf")) or {}
if plymouth.get("plymouth_theme") != "aureon":
    fail("plymouthcfg.conf plymouth_theme must be 'aureon'")

unpackfs = load_yaml(os.path.join(MODULES, "unpackfs.conf")) or {}
unpack = unpackfs.get("unpack")
if not isinstance(unpack, list) or len(unpack) != 1:
    fail("unpackfs.conf must define exactly one unpack entry")
else:
    entry = unpack[0] if isinstance(unpack[0], dict) else {}
    if entry.get("source") != "/run/live/medium/live/filesystem.squashfs":
        fail("unpackfs.conf source must be /run/live/medium/live/filesystem.squashfs")
    if entry.get("sourcefs") != "squashfs":
        fail("unpackfs.conf sourcefs must be 'squashfs'")
    if entry.get("destination") != "":
        fail("unpackfs.conf destination must be empty (target root)")

shellprocess = load_yaml(os.path.join(MODULES, "shellprocess.conf")) or {}
scripts = shellprocess.get("script")
if shellprocess.get("dontChroot") is not True:
    fail("shellprocess.conf must set dontChroot: true")
if not isinstance(scripts, list) or not scripts:
    fail("shellprocess.conf must list the cleanup script")
else:
    for script in scripts:
        if not isinstance(script, str) or not script.startswith("/"):
            fail(f"shellprocess.conf script must be an absolute path: {script!r}")
            continue
        source = os.path.join(INCLUDES, script.lstrip("/"))
        if not os.path.isfile(source):
            fail(f"shellprocess.conf script missing in includes.chroot: {script}")
        elif not os.access(source, os.X_OK):
            fail(f"shellprocess.conf script is not executable: {script}")

packages = load_yaml(os.path.join(MODULES, "packages.conf")) or {}
if packages.get("backend") != "apt":
    fail("packages.conf backend must be 'apt'")
remove_ops = [
    op.get("remove", [])
    for op in packages.get("operations", [])
    if isinstance(op, dict) and "remove" in op
]
removed_packages = {
    pkg for group in remove_ops if isinstance(group, list) for pkg in group
}
for pkg in (
    "live-boot",
    "live-config",
    "live-config-systemd",
    "calamares-settings-debian",
):
    if pkg not in removed_packages:
        fail(f"packages.conf does not remove live-only package: {pkg}")

users = load_yaml(os.path.join(MODULES, "users.conf")) or {}
if users.get("defaultShell") != "/bin/zsh":
    fail("users.conf defaultShell must be /bin/zsh")
if users.get("setRootPassword") is not False:
    fail("users.conf must not set a root password")

branding_desc = load_yaml(os.path.join(branding_dir, "branding.desc")) or {}
if branding_desc.get("componentName") != "aureon":
    fail("branding.desc componentName must be 'aureon'")
slideshow = branding_desc.get("slideshow")
if not isinstance(slideshow, str) or not os.path.isfile(
    os.path.join(branding_dir, slideshow)
):
    fail(f"branding.desc slideshow file missing: {slideshow!r}")
images = branding_desc.get("images", {})
if not isinstance(images, dict):
    fail("branding.desc images must be a mapping")
else:
    for key in ("productLogo", "productIcon", "productWelcome", "productBottom"):
        value = images.get(key)
        if not isinstance(value, str) or not value.startswith("/"):
            fail(f"branding.desc {key} must be an absolute installed path")
            continue
        if not os.path.isfile(os.path.join(INCLUDES, value.lstrip("/"))):
            fail(f"branding.desc {key} target missing in includes.chroot: {value}")

ok.append(
    "Calamares module configuration checks passed "
    "(gdm-only displaymanager, Plymouth, unpackfs, shellprocess, packages, users, branding)"
)

for line in ok:
    print(f"[ OK ] {line}")
if errors:
    print("\n".join("[FAIL] " + e for e in errors), file=sys.stderr)
    sys.exit(1)
