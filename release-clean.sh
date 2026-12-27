#!/usr/bin/env bash
#
# release-clean.sh
#
# AUREON OS - Release Cleanup Script
# ---------------------------------------------------------------------------
# Purpose:
#   This script prepares the AureonOS repository for a GitHub push AFTER a
#   successful build. It removes generated build artifacts, ISO images,
#   caches, logs, and temporary files so that only source-controlled,
#   reviewable content is committed.
#
#   This script is NOT the build script and NOT the automatic live-build
#   cleanup hook. It is a deliberate, interactive (or CI-gated) maintenance
#   tool that a maintainer runs by hand before publishing a release.
#
# Author:
#   AureonOS Release Engineering
#
# Usage:
#   ./release-clean.sh [--dry-run] [--force] [--help]
#
# ---------------------------------------------------------------------------

# Strict mode
set -Eeuo pipefail
IFS=$'\n\t'

# Global constants
SCRIPT_NAME="$(basename "${BASH_SOURCE[0]}")"
readonly SCRIPT_NAME
readonly SCRIPT_VERSION="2.0.0"
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly PROJECT_ROOT
START_TIME="$(date +%s)"
readonly START_TIME

# ANSI colour codes
readonly C_RESET='\033[0m'
readonly C_BOLD='\033[1m'
readonly C_RED='\033[1;31m'
readonly C_GREEN='\033[1;32m'
readonly C_YELLOW='\033[1;33m'
readonly C_BLUE='\033[1;34m'
readonly C_MAGENTA='\033[1;35m'
readonly C_CYAN='\033[1;36m'
readonly C_WHITE='\033[1;37m'
readonly C_BG_RED='\033[41m'

# File-name patterns considered "generated" and safe to remove
readonly ISO_PATTERNS=("*.iso" "*.img" "*.hybrid.iso")
readonly LOG_PATTERNS=("*.log")
readonly TMP_PATTERNS=("*.tmp" "*.temp" "*.bak" "*.swp" "*~")

# live-build bookkeeping/manifest files written to the project root
readonly LIVEBUILD_ARTIFACT_PATTERNS=(
    "live-image-*.contents"
    "live-image-*.files"
    "live-image-*.packages"
    "binary.modified_timestamps"
    "chroot.files"
    "chroot.packages.install"
    "chroot.packages.live"
)

# Build directories that live-build regenerates on every run
readonly BUILD_DIRS=("binary" "cache" "chroot" ".build")

# Paths that must NEVER be touched by this script
readonly PROTECTED_PATHS=(
    ".git"
    ".github"
    "auto"
    "config"
    "docs"
    "local"
    "scripts"
    "tests"
    "build.sh"
    "release-clean.sh"
    "PROJECT_STATE.md"
    "FIX_SUMMARY.md"
    "README.md"
    "LICENSE.md"
    "SECURITY.md"
    "CHANGELOG.md"
    "CONTRIBUTING.md"
    "SUPPORTED.md"
    "BUILD.md"
    "applications.png"
    "desktop.png"
    "lockscreen.png"
)

# Runtime state
DRY_RUN=false
FORCE=false

# Statistics counters
STAT_ISO_COUNT=0
STAT_LOG_COUNT=0
STAT_TMP_COUNT=0
STAT_LIVEBUILD_COUNT=0
STAT_DIR_COUNT=0
STAT_TOTAL_BYTES=0

# Logging helpers
timestamp() {
    date '+%H:%M:%S'
}

log_info() {
    printf '%b[%s]%b %b%s%b\n' "$C_CYAN" "$(timestamp)" "$C_RESET" "$C_WHITE" "$*" "$C_RESET"
}

log_ok() {
    printf '%b[%s]%b %b✓ %s%b\n' "$C_CYAN" "$(timestamp)" "$C_RESET" "$C_GREEN" "$*" "$C_RESET"
}

log_warn() {
    printf '%b[%s]%b %b⚠ %s%b\n' "$C_CYAN" "$(timestamp)" "$C_RESET" "$C_YELLOW" "$*" "$C_RESET"
}

log_err() {
    printf '%b[%s]%b %b✗ %s%b\n' "$C_CYAN" "$(timestamp)" "$C_RESET" "$C_RED" "$*" "$C_RESET" >&2
}

log_step() {
    printf '\n%b[%s]%b %b%b==> %s%b\n' "$C_BLUE" "$(timestamp)" "$C_RESET" "$C_BOLD" "$C_MAGENTA" "$*" "$C_RESET"
}

# Signal handling
on_interrupt() {
    printf "\n"
    log_err "Interrupted by user (Ctrl+C). No further changes will be made."
    log_warn "Some files may have already been removed before the interrupt."
    exit 130
}

on_error() {
    local line="$1"
    local code="$2"
    log_err "Unexpected failure at line ${line} (exit code ${code})."
    log_err "Aborting cleanup to avoid leaving the repository in an inconsistent state."
    exit "${code}"
}

trap 'on_interrupt' SIGINT SIGTERM
trap 'on_error ${LINENO} $?' ERR

# UI helpers
print_banner() {
    printf '%b' "$C_CYAN"
    cat <<'EOF'
   ___                            ____  ____
  / _ | __ _____  ___  ___  ___  / __ \/ __/
 / __ |/ // / _ \/ _ \/ _ \/ _ \/ /_/ /\ \
/_/ |_|\_,_/_//_/\___/\___/_//_/\____/___/

EOF
    printf '%b' "$C_RESET"
    printf '%b%b          AUREON OS - Release Cleanup Utility%b\n' "$C_BOLD" "$C_WHITE" "$C_RESET"
    printf '%b          Version %s%b\n\n' "$C_WHITE" "${SCRIPT_VERSION}" "$C_RESET"
}

print_warning_box() {
    local width=78
    local border
    border=$(printf '%*s' "${width}" '' | tr ' ' '#')

    printf '%b%b%b\n' "$C_BG_RED" "$C_WHITE" "$C_BOLD"
    printf "%s\n" "${border}"
    printf "#%*s#\n" $((width - 2)) ""
    printf "#%*s%s%*s#\n" 20 "" "!!!  DESTRUCTIVE OPERATION WARNING  !!!" 19 ""
    printf "#%*s#\n" $((width - 2)) ""
    printf "%s\n" "${border}"
    printf '%b%b%b\n' "$C_RESET" "$C_RED" "$C_BOLD"
    cat <<EOF

  This script will PERMANENTLY DELETE the following from:

      ${PROJECT_ROOT}

    - live-build output directories   (binary/ cache/ chroot/ .build/)
    - Final disk images                (*.iso, *.img, *.hybrid.iso)
    - live-build manifest files        (live-image-*.contents / .files / .packages,
                                          binary.modified_timestamps,
                                          chroot.files, chroot.packages.install,
                                          chroot.packages.live)
    - Log files                        (*.log)
    - Temporary and backup files       (*.tmp, *.temp, *.bak, *.swp, *~)
    - Any resulting empty directories left behind by the cleanup

  THIS ACTION CANNOT BE UNDONE.

  BACK UP any files you care about before continuing.
  Source code, .git/, .github/, auto/, config/, local/, docs/, scripts/,
  tests/, build.sh, release-clean.sh, project documents (README, LICENSE,
  SECURITY, CHANGELOG, CONTRIBUTING, SUPPORTED, BUILD, PROJECT_STATE,
  FIX_SUMMARY) and branding images (applications.png, desktop.png,
  lockscreen.png) are never touched by this script, but everything else
  listed above WILL be removed.

EOF
    printf '%b' "$C_RESET"
}

print_usage() {
    cat <<EOF
${SCRIPT_NAME} (AUREON OS Release Cleanup Utility) v${SCRIPT_VERSION}

USAGE:
    ./${SCRIPT_NAME} [OPTIONS]

DESCRIPTION:
    Cleans the AureonOS repository of generated build artifacts, ISO images,
    caches, logs, and temporary files before pushing to GitHub. Run this
    ONLY after a successful build, and only from the project root.

OPTIONS:
    --dry-run     Show exactly what would be removed without deleting
                  anything. Safe to run at any time.

    --force       Skip the interactive "YES" confirmation prompt.
                  Intended for use in CI/CD pipelines.

    --help        Display this usage information and exit.

EXAMPLES:
    ./${SCRIPT_NAME}               # Interactive cleanup with confirmation
    ./${SCRIPT_NAME} --dry-run     # Preview what would be deleted
    ./${SCRIPT_NAME} --force       # Non-interactive cleanup for CI/CD

EOF
}

# Safety checks
is_protected_path() {
    local candidate="$1"
    candidate="${candidate#./}"

    local protected
    for protected in "${PROTECTED_PATHS[@]}"; do
        if [[ "${candidate}" == "${protected}" || "${candidate}" == "${protected}/"* ]]; then
            return 0
        fi
    done
    return 1
}

build_find_prune_args() {
    local -a args=()
    local protected
    for protected in "${PROTECTED_PATHS[@]}"; do
        args+=( -not -path "./${protected}" -not -path "./${protected}/*" )
    done
    printf '%s\n' "${args[@]}"
}

check_git_installed() {
    if ! command -v git >/dev/null 2>&1; then
        log_err "git is not installed. Please install git and try again."
        exit 1
    fi
    log_ok "git is installed: $(git --version)"
}

check_project_root() {
    if [[ ! -d "${PROJECT_ROOT}/.git" ]]; then
        log_err "No .git directory found in '${PROJECT_ROOT}'."
        log_err "This script must be run from the root of the AureonOS git repository."
        exit 1
    fi

    if [[ ! -d "${PROJECT_ROOT}/config" ]] || [[ ! -d "${PROJECT_ROOT}/auto" ]]; then
        log_err "This does not look like the AureonOS project root."
        log_err "Expected to find both 'config/' and 'auto/' directories alongside '.git/'."
        exit 1
    fi

    log_ok "Confirmed AureonOS project root: ${PROJECT_ROOT}"
}

check_live_build_installed() {
    if command -v lb >/dev/null 2>&1; then
        log_ok "live-build detected: $(command -v lb)"
        return 0
    fi
    log_warn "live-build ('lb') not found on PATH — skipping 'lb clean --purge'."
    return 1
}

run_preflight_checks() {
    log_step "Running pre-flight safety checks"
    check_git_installed
    check_project_root
}

# Size/counting helpers
path_size_bytes() {
    local target="$1"
    # Disable pipefail temporarily because du may exit non-zero on permission errors
    ( set +o pipefail; du -sb -- "${target}" 2>/dev/null | awk '{print $1; exit}' )
}

human_readable_size() {
    local bytes="$1"
    numfmt --to=iec --suffix=B "${bytes}" 2>/dev/null || echo "${bytes}B"
}

# Cleanup: live-build
run_live_build_clean() {
    log_step "Live-build cleanup (primary purge via 'lb clean --purge')"

    if ! check_live_build_installed; then
        return 0
    fi

    if [[ "${DRY_RUN}" == true ]]; then
        log_info "[dry-run] Would run: lb clean --purge"
        return 0
    fi

    log_info "Running 'lb clean --purge' ..."
    if lb clean --purge; then
        log_ok "live-build cleaned successfully."
    else
        log_warn "'lb clean --purge' exited with a non-zero status; continuing cleanup."
    fi
}

# Cleanup: file patterns
remove_pattern_group() {
    local label="$1"
    local -n counter_ref="$2"
    shift 2
    local -a patterns=("$@")

    local -a name_args=()
    local pattern
    for pattern in "${patterns[@]}"; do
        if [[ ${#name_args[@]} -gt 0 ]]; then
            name_args+=( -o )
        fi
        name_args+=( -name "${pattern}" )
    done

    local -a prune_args
    mapfile -t prune_args < <(build_find_prune_args)

    local -a matches=()
    while IFS= read -r -d '' file; do
        matches+=("${file}")
    done < <(find . -type f "${prune_args[@]}" \( "${name_args[@]}" \) -print0 2>/dev/null || true)

    # Never delete the log that build.sh still has open via tee.
    local active_log="${AUREON_ACTIVE_LOG:-}"
    local active_log_real=""
    if [[ -n "$active_log" ]] && [[ -e "$active_log" ]]; then
        active_log_real="$(readlink -f -- "$active_log")"
    fi

    if [[ ${#matches[@]} -eq 0 ]]; then
        log_info "${label}: nothing to remove."
        return 0
    fi

    log_info "${label}: found ${#matches[@]} file(s)."

    local file size
    for file in "${matches[@]}"; do
        if [[ -n "$active_log_real" ]]; then
            local file_real
            file_real="$(readlink -f -- "$file")"
            if [[ "$file_real" == "$active_log_real" ]]; then
                log_info "Skipping active build log: ${file}"
                continue
            fi
        fi

        size=$(path_size_bytes "${file}")
        # Use awk for large numbers to avoid bash arithmetic overflow
        STAT_TOTAL_BYTES=$(awk -v a="${STAT_TOTAL_BYTES}" -v b="${size}" 'BEGIN {print a + b}')
        counter_ref=$(( counter_ref + 1 ))

        if [[ "${DRY_RUN}" == true ]]; then
            printf '  %b[dry-run] would remove:%b %s (%s)\n' \
                "$C_YELLOW" "$C_RESET" "${file}" "$(human_readable_size "${size}")"
        else
            rm -f -- "${file}"
            printf '  %bremoved:%b %s (%s)\n' \
                "$C_GREEN" "$C_RESET" "${file}" "$(human_readable_size "${size}")"
        fi
    done
}

# Cleanup: build directories
remove_build_directories() {
    log_step "Removing build directories"

    local dir size
    for dir in "${BUILD_DIRS[@]}"; do
        if is_protected_path "${dir}"; then
            log_warn "Skipping '${dir}/' — listed as protected."
            continue
        fi

        if [[ ! -d "${PROJECT_ROOT}/${dir}" ]]; then
            log_info "${dir}/: not present, skipping."
            continue
        fi

        size=$(path_size_bytes "${PROJECT_ROOT}/${dir}")
        # Use awk for large numbers to avoid bash arithmetic overflow
        STAT_TOTAL_BYTES=$(awk -v a="${STAT_TOTAL_BYTES}" -v b="${size}" 'BEGIN {print a + b}')
        STAT_DIR_COUNT=$(( STAT_DIR_COUNT + 1 ))

        if [[ "${DRY_RUN}" == true ]]; then
            log_info "[dry-run] would remove directory: ${dir}/ ($(human_readable_size "${size}"))"
        else
            rm -rf -- "${PROJECT_ROOT:?}/${dir}"
            log_ok "Removed directory: ${dir}/ ($(human_readable_size "${size}"))"
        fi
    done
}

# Cleanup: leftover empty directories
remove_empty_directories() {
    log_step "Removing empty directories left behind by cleanup"

    if [[ "${DRY_RUN}" == true ]]; then
        log_info "[dry-run] skipping empty-directory pass (nothing was actually deleted yet)."
        return 0
    fi

    local -a prune_args
    mapfile -t prune_args < <(build_find_prune_args)

    local pass_removed=1
    while [[ "${pass_removed}" -gt 0 ]]; do
        pass_removed=0
        local -a empties=()
        while IFS= read -r -d '' dir; do
            empties+=("${dir}")
        done < <(find . -mindepth 1 -type d -empty "${prune_args[@]}" -print0 2>/dev/null || true)

        local dir
        for dir in "${empties[@]}"; do
            if is_protected_path "${dir}"; then
                continue
            fi
            rmdir -- "${dir}" 2>/dev/null && {
                STAT_DIR_COUNT=$(( STAT_DIR_COUNT + 1 ))
                pass_removed=$(( pass_removed + 1 ))
                log_ok "Removed empty directory: ${dir}"
            }
        done
    done
}

# Summary
print_summary() {
    local end_time elapsed
    end_time="$(date +%s)"
    elapsed=$(( end_time - START_TIME ))

    log_step "Cleanup summary"

    printf '%b' "$C_WHITE"
    printf "  %-28s %s\n" "ISO / image files removed:" "${STAT_ISO_COUNT}"
    printf "  %-28s %s\n" "Log files removed:" "${STAT_LOG_COUNT}"
    printf "  %-28s %s\n" "Temporary files removed:" "${STAT_TMP_COUNT}"
    printf "  %-28s %s\n" "live-build manifests removed:" "${STAT_LIVEBUILD_COUNT}"
    printf "  %-28s %s\n" "Directories removed:" "${STAT_DIR_COUNT}"
    printf "  %-28s %s\n" "Total space reclaimed:" "$(human_readable_size "${STAT_TOTAL_BYTES}")"
    printf "  %-28s %ss\n" "Elapsed time:" "${elapsed}"
    printf '%b\n' "$C_RESET"

    if [[ "${DRY_RUN}" == true ]]; then
        printf '%b%bDry-run complete — no files were actually deleted.%b\n\n' \
            "$C_YELLOW" "$C_BOLD" "$C_RESET"
        return 0
    fi

    printf '%b%b✓ Cleanup completed successfully.%b\n' "$C_GREEN" "$C_BOLD" "$C_RESET"
    printf '%bRecommended next step before committing:%b\n' "$C_WHITE" "$C_RESET"
    printf '  %bgit status%b\n\n' "$C_CYAN" "$C_RESET"
}

# Argument parsing
parse_args() {
    while [[ $# -gt 0 ]]; do
        case "$1" in
            --dry-run)
                DRY_RUN=true
                shift
                ;;
            --force)
                FORCE=true
                shift
                ;;
            --help|-h)
                print_banner
                print_usage
                exit 0
                ;;
            *)
                log_err "Unknown option: '$1'"
                print_usage
                exit 1
                ;;
        esac
    done
}

# Confirmation
confirm_action() {
    if [[ "${FORCE}" == true ]]; then
        log_warn "Running with --force: confirmation prompt skipped (CI/CD mode)."
        return 0
    fi

    if [[ "${DRY_RUN}" == true ]]; then
        log_info "Dry-run mode: no confirmation required, nothing will be deleted."
        return 0
    fi

    local reply
    printf '%b%bType YES (or y/yes) to proceed with permanent deletion: %b' \
        "$C_BOLD" "$C_YELLOW" "$C_RESET"
    read -r reply
    # Normalize: trim whitespace and lowercase for case-insensitive comparison.
    reply="$(printf '%s' "$reply" | tr '[:upper:]' '[:lower:]' | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')"

    case "$reply" in
        y|yes)
            log_ok "Confirmation received. Proceeding with cleanup."
            ;;
        n|no|"")
            log_err "Confirmation not received. Aborting cleanup — no files were touched."
            exit 1
            ;;
        *)
            log_err "Unrecognized response '$reply'. Aborting cleanup — no files were touched."
            exit 1
            ;;
    esac
}

# Main
main() {
    parse_args "$@"

    # Always operate on the repository that contains this script, never on
    # the caller's current directory.
    cd "$PROJECT_ROOT"

    print_banner
    print_warning_box

    run_preflight_checks
    confirm_action

    log_step "Starting cleanup at $(date '+%Y-%m-%d %H:%M:%S')"
    if [[ "${DRY_RUN}" == true ]]; then
        log_warn "DRY-RUN MODE ENABLED — no files or directories will be deleted."
    fi

    run_live_build_clean

    log_step "Removing generated ISO / image files"
    remove_pattern_group "ISO/image files" STAT_ISO_COUNT "${ISO_PATTERNS[@]}"

    log_step "Removing log files"
    remove_pattern_group "Log files" STAT_LOG_COUNT "${LOG_PATTERNS[@]}"

    log_step "Removing temporary and backup files"
    remove_pattern_group "Temporary files" STAT_TMP_COUNT "${TMP_PATTERNS[@]}"

    log_step "Removing live-build manifest files"
    remove_pattern_group "live-build manifest files" STAT_LIVEBUILD_COUNT "${LIVEBUILD_ARTIFACT_PATTERNS[@]}"

    remove_build_directories
    remove_empty_directories

    print_summary
}

main "$@"