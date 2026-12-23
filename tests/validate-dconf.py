#!/usr/bin/env python3
"""Validate AUREON OS dconf keyfiles against compiled GSettings schemas.

`dconf compile` only checks GVariant syntax; it accepts short section names
such as [desktop/interface] which dconf writes literally to /desktop/interface/
and GNOME silently ignores. This validator checks that every section resolves
to a real GSettings schema path and that every key/value is valid for it.
"""
import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile

import gi

gi.require_version("Gio", "2.0")
gi.require_version("GLib", "2.0")
from gi.repository import Gio, GLib  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCHEMA_DIRS = [
    os.path.join(ROOT, "config/includes.chroot/usr/share/glib-2.0/schemas"),
    os.path.join(ROOT, "chroot/usr/share/glib-2.0/schemas"),
    "/usr/share/glib-2.0/schemas",
]
DCONF_DB = os.path.join(ROOT, "config/includes.chroot/etc/dconf/db")
SUBSTITUTIONS = {
    "@PROJECT_ID@": "aureonos",
    "@PROJECT_NAME@": "AUREON OS",
}


def parse_keyfile(path):
    """Yield (lineno, kind, section, key, value) tuples from a dconf keyfile."""
    entries = []
    section = None
    for lineno, raw in enumerate(open(path, encoding="utf-8"), 1):
        line = raw.strip()
        if not line or line.startswith(("#", ";")):
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1]
            entries.append((lineno, "section", section, None, None))
            continue
        if "=" not in line:
            entries.append((lineno, "error", section, None, "missing '=' separator"))
            continue
        key, value = (x.strip() for x in line.split("=", 1))
        for placeholder, replacement in SUBSTITUTIONS.items():
            value = value.replace(placeholder, replacement)
        entries.append((lineno, "key", section, key, value))
    return entries


def load_schemas():
    with tempfile.TemporaryDirectory(prefix="aureon-schemas-") as tmp:
        dest = os.path.join(tmp, "schemas")
        os.makedirs(dest)
        for sdir in SCHEMA_DIRS:
            if not os.path.isdir(sdir):
                continue
            for xml in glob.glob(os.path.join(sdir, "*.xml")):
                shutil.copy2(xml, os.path.join(dest, os.path.basename(xml)))
        for override in glob.glob(os.path.join(dest, "*.gschema.override")):
            os.remove(override)
        subprocess.check_call(["glib-compile-schemas", "--strict", dest])
        source = Gio.SettingsSchemaSource.new_from_directory(
            dest, Gio.SettingsSchemaSource.get_default(), True
        )
        by_path = {}
        relocatable = []
        for xml in sorted(glob.glob(os.path.join(dest, "*.xml"))):
            content = open(xml, encoding="utf-8").read()
            for match in re.finditer(r"<schema\b([^>]*)>", content):
                attrs = dict(re.findall(r'(\w+)="([^"]+)"', match.group(1)))
                schema = source.lookup(attrs.get("id", ""), True)
                if schema is None:
                    continue
                if schema.get_path():
                    by_path[schema.get_path()] = schema
                else:
                    relocatable.append(schema)
        return by_path, relocatable


def resolve_schema(path, keys, by_path, relocatable):
    if path in by_path:
        return by_path[path]
    matches = [s for s in relocatable if keys and all(k in s.list_keys() for k in keys)]
    if len(matches) == 1:
        return matches[0]
    return None


def main():
    by_path, relocatable = load_schemas()
    errors = []
    checked = 0

    for db in sorted(glob.glob(os.path.join(DCONF_DB, "*d"))):
        db_seen = {}
        for path in sorted(glob.glob(os.path.join(db, "*"))):
            if not os.path.isfile(path):
                continue
            rel = os.path.relpath(path, DCONF_DB)
            entries = parse_keyfile(path)
            for lineno, kind, section, key, value in entries:
                if kind == "error":
                    errors.append(f"{rel}:{lineno}: {value}")
                    continue
                if kind == "section":
                    if not section.startswith("org/gnome/"):
                        errors.append(
                            f"{rel}:{lineno}: [{section}] must be a full "
                            "GSettings path section (org/gnome/...)"
                        )
                    continue
                full_path = "/" + section + "/"
                keys = [k for _, kind_, s, k, _ in entries if kind_ == "key" and s == section and k]
                schema = resolve_schema(full_path, keys, by_path, relocatable)
                if schema is None:
                    errors.append(f"{rel}:{lineno}: no GSettings schema for [{section}]")
                    continue
                if key not in schema.list_keys():
                    errors.append(f"{rel}:{lineno}: [{section}] has no key '{key}'")
                    continue
                gtype = schema.get_key(key).get_value_type()
                try:
                    variant = GLib.Variant.parse(gtype, value)
                except GLib.Error as exc:
                    errors.append(
                        f"{rel}:{lineno}: [{section}] {key}: invalid {gtype.dup_string()} "
                        f"value: {exc.message}"
                    )
                    continue
                try:
                    schema.get_key(key).range_check(variant)
                except GLib.Error as exc:
                    errors.append(
                        f"{rel}:{lineno}: [{section}] {key}: out-of-range value: {exc.message}"
                    )
                    continue
                ident = (full_path, key)
                if ident in db_seen and db_seen[ident][1] != value:
                    errors.append(
                        f"{rel}:{lineno}: conflicting value for {full_path}{key} "
                        f"(also in {db_seen[ident][0]})"
                    )
                db_seen[ident] = (rel, value)
                checked += 1

    if errors:
        print("\n".join(errors), file=sys.stderr)
        sys.exit(1)
    print(f"[ OK ] {checked} dconf keys validated against {len(by_path) + len(relocatable)} GSettings schemas")


if __name__ == "__main__":
    main()
