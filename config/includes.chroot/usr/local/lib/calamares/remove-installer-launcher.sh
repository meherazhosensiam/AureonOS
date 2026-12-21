#!/bin/sh
# Remove AUREON OS installer-launcher artifacts from the installed system.
#
# Called by Calamares' shellprocess module with dontChroot: true, so this
# runs in the live environment while /target is still mounted. It must not
# rely on anything from the live root except POSIX coreutils.
set -eu

TARGET_ROOT="${AUREON_TARGET_ROOT:-/target}"

if [ ! -d "$TARGET_ROOT" ]; then
    echo "[ERROR] Target root $TARGET_ROOT is not mounted" >&2
    exit 1
fi

# Read the installed system's identity without sourcing arbitrary shell.
PROJECT_ID="aureonos"
if [ -f "$TARGET_ROOT/etc/aureon/project.conf" ]; then
    PROJECT_ID="$(sed -n 's/^PROJECT_ID="\([^"]*\)".*/\1/p' \
        "$TARGET_ROOT/etc/aureon/project.conf" | head -n 1)"
    PROJECT_ID="${PROJECT_ID:-aureonos}"
fi

removed=0
for artifact in \
    "$TARGET_ROOT/usr/share/applications/install-${PROJECT_ID}.desktop" \
    "$TARGET_ROOT/etc/skel/Desktop/install-${PROJECT_ID}.desktop" \
    "$TARGET_ROOT/usr/share/icons/hicolor/256x256/apps/install-aureon.png"
do
    if [ -e "$artifact" ] || [ -L "$artifact" ]; then
        rm -f -- "$artifact"
        echo "[ OK ] Removed ${artifact#"$TARGET_ROOT"}"
        removed=$((removed + 1))
    fi
done

if [ "$removed" -eq 0 ]; then
    echo "[INFO] No installer-launcher artifacts found in the target system."
fi
