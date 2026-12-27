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
bash -n config/includes.chroot/usr/local/bin/aureon-tor \
        config/includes.chroot/usr/local/bin/aureon-cleanup.sh
python3 -c 'import ast,sys; [ast.parse(open(f).read(),f) for f in sys.argv[1:]]' \
    tests/validate-dconf.py tests/validate-release-config.py \
    tests/validate-calamares.py tests/validate-docs.py \
    scripts/generate-plymouth-pngs.py
ok "shell syntax (bash hooks: $bash_hooks, sh hooks: $sh_hooks) and Python syntax"

if command -v shellcheck >/dev/null 2>&1; then
    mapfile -t shell_files < <(
        find config/hooks config/includes.chroot/usr/local config/includes.chroot/usr/lib/aureon -type f -print
        printf '%s\n' build.sh release-clean.sh auto/config auto/clean
    )
    shellcheck -x -S info "${shell_files[@]}"
    ok "shellcheck clean (${#shell_files[@]} shell files)"
else
    warn "shellcheck unavailable; shell lint skipped"
fi

# 2. dconf keyfiles (compile + full GSettings path/schema/key/value validation).
dconf compile "$TMP/local.db" config/includes.chroot/etc/dconf/db/local.d
dconf compile "$TMP/gdm.db" config/includes.chroot/etc/dconf/db/gdm.d
python3 tests/validate-dconf.py
python3 tests/validate-release-config.py
python3 tests/validate-calamares.py
python3 tests/validate-docs.py
ok "dconf keyfiles, branding/release config, Calamares config and docs links validate"

# 3. Supported architecture and auto/config option forwarding.
if ! ./build.sh --dry-run >/dev/null; then
    printf '[FAIL] build.sh --dry-run failed for default amd64\n' >&2
    exit 1
fi
for arch in i386 armhf arm64; do
    if ./build.sh --dry-run --arch "$arch" >/dev/null 2>&1; then
        printf '[FAIL] build.sh accepted unsupported architecture: %s\n' "$arch" >&2
        exit 1
    fi
done
mkdir -p "$TMP/bin"
cat > "$TMP/bin/lb" <<'STUB'
#!/bin/sh
printf '%s\n' "$@" > "${LB_ARGS_CAPTURE:?}"
STUB
chmod +x "$TMP/bin/lb"
LB_ARGS_CAPTURE="$TMP/lb-args" PATH="$TMP/bin:$PATH" \
    ARCH=amd64 PROJECT_NAME="Test OS" ISO_VOLUME=TESTVOL DISTRIBUTION=trixie \
    ./auto/config >/dev/null
if ! python3 - "$TMP/lb-args" <<'PY'
import sys

args = open(sys.argv[1], encoding="utf-8").read().splitlines()


def value(flag):
    return args[args.index(flag) + 1]


assert args[:2] == ["config", "noauto"], args[:2]
assert value("--architectures") == "amd64"
assert value("--distribution") == "trixie"
assert value("--iso-application") == "Test OS"
assert value("--iso-volume") == "TESTVOL"
PY
then
    printf '[FAIL] auto/config did not forward ARCH/PROJECT_NAME/ISO_VOLUME/DISTRIBUTION\n' >&2
    exit 1
fi
for arch in i386 armhf arm64; do
    if PATH="$TMP/bin:$PATH" ARCH="$arch" ./auto/config >/dev/null 2>&1; then
        printf '[FAIL] auto/config accepted unsupported architecture: %s\n' "$arch" >&2
        exit 1
    fi
done
ok "architecture restricted to amd64; auto/config forwards caller overrides"

# 4. Desktop entries shipped in includes.chroot.
if command -v desktop-file-validate >/dev/null 2>&1; then
    mapfile -t desktop_files < <(find config/includes.chroot -type f -name '*.desktop' | sort)
    [ "${#desktop_files[@]}" -gt 0 ] || { printf '[FAIL] no .desktop entries found\n' >&2; exit 1; }
    for f in "${desktop_files[@]}"; do
        desktop-file-validate "$f"
    done
    ok "${#desktop_files[@]} desktop entries validate"
else
    warn "desktop-file-validate unavailable; entry validation skipped"
fi

# 5. Package names resolve in the host apt index (host suite must match target).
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

# 6. No builder-specific home paths in shipped configuration.
if git grep -n '/home/siam' -- config >/dev/null 2>&1; then
    git grep -n '/home/siam' -- config >&2
    exit 1
fi
ok "no machine-specific /home/siam paths in config"

# 7. Identity palette is present in Calamares and GRUB branding.
for color in D90429 16A34A 101820 F8FAFC; do
    if ! grep -Rqi "$color" config/includes.chroot/etc/calamares/branding/aureon \
                        config/bootloaders/grub-pc/live-theme/theme.txt; then
        printf '[FAIL] identity color #%s missing from branding\n' "$color" >&2
        exit 1
    fi
done
ok "AUREON identity colors present in branding"

printf '\nStatic checks passed. No ISO build, boot, or install test was performed.\n'
