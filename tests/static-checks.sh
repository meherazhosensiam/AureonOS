#!/usr/bin/env bash
# Static validation for AUREON OS source configuration.
# This does not build an ISO, boot a VM, or run an installer.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

cd "$ROOT"

ok()   { printf '[ OK ] %s\n' "$*"; }
warn() { printf '[WARN] %s\n' "$*"; }

# 1. Shell syntax, using each hook's declared interpreter.
for f in build.sh release-clean.sh auto/config auto/clean; do
    bash -n "$f"
done
bash_hooks=0
sh_hooks=0
while IFS= read -r -d '' f; do
    case "$(head -n1 "$f")" in
        '#!/bin/bash'*) bash -n "$f"; bash_hooks=$((bash_hooks + 1)) ;;
        '#!/bin/sh'*)   sh -n "$f"; sh_hooks=$((sh_hooks + 1)) ;;
        *) printf '[FAIL] Unknown hook interpreter: %s\n' "$f" >&2; exit 1 ;;
    esac
done < <(find config/hooks -type f -print0)
find config/includes.chroot/usr/local/lib/calamares -name '*.sh' -exec sh -n {} \;
bash -n config/includes.chroot/usr/lib/aureon/calamares-grub-install
python3 -c 'import ast,sys; [ast.parse(open(f).read(),f) for f in sys.argv[1:]]' \
    tests/validate-dconf.py tests/validate-release-config.py
ok "shell syntax (bash hooks: $bash_hooks, sh hooks: $sh_hooks)"

# 2. dconf keyfiles (compile + full GSettings path/schema/key/value validation).
dconf compile "$TMP/local.db" config/includes.chroot/etc/dconf/db/local.d
dconf compile "$TMP/gdm.db" config/includes.chroot/etc/dconf/db/gdm.d
python3 tests/validate-dconf.py
python3 tests/validate-release-config.py
ok "dconf keyfiles compile and validate"

# 3. Desktop entries after placeholder substitution.
if command -v desktop-file-validate >/dev/null 2>&1; then
    for f in config/includes.chroot/etc/xdg/autostart/*.desktop.in \
             config/includes.chroot/etc/skel/.config/autostart/*.desktop; do
        [ -f "$f" ] || continue
        out="$TMP/$(basename "${f%.in}")"
        sed -e 's/@PROJECT_ID@/aureonos/g' -e 's/@PROJECT_NAME@/AUREON OS/g' "$f" > "$out"
        desktop-file-validate "$out"
    done
    ok "desktop entries validate"
else
    warn "desktop-file-validate unavailable; entry validation skipped"
fi

# 4. Package names resolve in the host apt index (host suite must match target).
if command -v apt-cache >/dev/null 2>&1; then
    missing=0
    count=0
    while IFS= read -r pkg; do
        count=$((count + 1))
        if ! apt-cache show "$pkg" >/dev/null 2>&1; then
            printf '[FAIL] package not in apt index: %s\n' "$pkg" >&2
            missing=$((missing + 1))
        fi
    done < <(sed -e 's/#.*//' config/package-lists/*.chroot \
             | tr '[:space:]' '\n' \
             | grep -E '^[a-z0-9][a-z0-9+.-]*$' | sort -u)
    [ "$missing" -eq 0 ] || exit 1
    ok "$count package names found in apt index"
else
    warn "apt-cache unavailable; package check skipped"
fi

# 5. No builder-specific home paths in shipped configuration.
if git grep -n '/home/siam' -- config >/dev/null 2>&1; then
    git grep -n '/home/siam' -- config >&2
    exit 1
fi
ok "no machine-specific /home/siam paths in config"

# 6. Identity palette is present in Calamares and GRUB branding.
for color in D90429 16A34A 101820 F8FAFC; do
    if ! grep -Rqi "$color" config/includes.chroot/etc/calamares/branding/aureon \
                        config/bootloaders/grub-pc/live-theme/theme.txt; then
        printf '[FAIL] identity color #%s missing from branding\n' "$color" >&2
        exit 1
    fi
done
ok "AUREON identity colors present in branding"

printf '\nStatic checks passed. No ISO build, boot, or install test was performed.\n'
