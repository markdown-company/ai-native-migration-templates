#!/usr/bin/env bash
#
# setup-symlinks.sh — idempotent, safe symlink installer for an AI vault.
#
# Reads a config file that declares a target vault directory and a list of
# source -> link mappings, then creates the symlinks. Designed so you can run
# it over and over (idempotent): correct existing links are skipped, anything
# unexpected at a link path is refused, and missing sources are skipped with a
# warning.
#
# Why: when you symlink your live code/website repos into a Markdown vault, the
# AI reads the actual product instead of stale docs about it. See the companion
# article "Wire It All In: Symlinking Your Code and Website into the Vault".
#
# ---------------------------------------------------------------------------
# CONFIG FILE FORMAT
# ---------------------------------------------------------------------------
#
# Plain text, one statement per line. Blank lines and `#` comments are ignored.
#
#   # Target vault root. Link paths below are resolved relative to this.
#   VAULT_DIR=/home/you/MyVault
#
#   # Mappings:  <source-path>  <link-path-relative-to-VAULT_DIR>
#   # Whitespace separates the two fields. Source may be absolute or relative
#   # (resolved against the dir the config lives in). Link is always relative
#   # to VAULT_DIR. Parent dirs of the link are created as needed.
#   #
#   /srv/repos/horse_website_astro    01-Products/PACE IQ/website
#   /srv/repos/pace_iq_apps           01-Products/PACE IQ/app
#   ../docs-site                       02-Marketing/Website/docs
#
# ---------------------------------------------------------------------------
# USAGE
# ---------------------------------------------------------------------------
#
#   ./setup-symlinks.sh [options] <config-file>
#
#   Options:
#     --dry-run       Show what would happen; change nothing.
#     --log FILE      Append a line-based log to FILE (in addition to stdout).
#     -h, --help      Show this help and exit.
#
#   Examples:
#     ./setup-symlinks.sh symlinks.conf
#     ./setup-symlinks.sh --dry-run symlinks.conf
#     ./setup-symlinks.sh --log ./symlinks.log symlinks.conf
#
# ---------------------------------------------------------------------------
# SAFETY
# ---------------------------------------------------------------------------
#   * Refuses to overwrite an existing link/file/dir at a target path. It only
#     touches a target if no entry exists, or the entry is already a symlink
#     pointing at the intended source (in which case it's a no-op).
#   * Skips (and logs) any source that does not exist.
#   * Never deletes, moves, or writes file contents. Links only.
#   * Exit codes: 0 = ok (or all-skipped); 1 = bad usage / config error;
#     2 = one or more links could not be created (see log).
# ---------------------------------------------------------------------------

set -euo pipefail

readonly PROG_NAME="$(basename "$0")"

DRY_RUN=0
LOG_FILE=""

usage() {
    sed -n '2,80p' "$0" | sed 's/^# \{0,1\}//'
    exit "${1:-1}"
}

log() {
    # log <level> <message>
    local level="$1"; shift
    local msg="$*"
    local ts
    ts="$(date '+%Y-%m-%dT%H:%M:%S%z')"
    local line="[$ts] $level $msg"
    echo "$line"
    if [[ -n "$LOG_FILE" ]]; then
        echo "$line" >> "$LOG_FILE"
    fi
}

die() {
    log "ERROR" "$*"
    exit 1
}

# ---- arg parsing ----------------------------------------------------------
CONFIG_FILE=""
while [[ $# -gt 0 ]]; do
    case "$1" in
        --dry-run)  DRY_RUN=1; shift ;;
        --log)      LOG_FILE="${2:-}"; [[ -z "$LOG_FILE" ]] && die "--log requires a path"; shift 2 ;;
        -h|--help)  usage 0 ;;
        --)         shift; break ;;
        -*)         die "Unknown option: $1 (try --help)" ;;
        *)          CONFIG_FILE="$1"; shift; [[ $# -gt 0 ]] && die "Unexpected extra argument: $1"; break ;;
    esac
done

[[ -z "$CONFIG_FILE" ]] && { echo "Usage: $PROG_NAME [--dry-run] [--log FILE] <config-file>" >&2; exit 1; }
[[ -f "$CONFIG_FILE" ]] || die "Config file not found: $CONFIG_FILE"

CONFIG_DIR="$(cd "$(dirname "$CONFIG_FILE")" && pwd)"

# ---- parse config ---------------------------------------------------------
VAULT_DIR=""
declare -a SRC_ARR=()
declare -a LINK_ARR=()

parse_config() {
    local lineno=0
    while IFS= read -r raw || [[ -n "$raw" ]]; do
        lineno=$((lineno + 1))
        # strip comments and trailing whitespace
        local line="${raw%%#*}"
        line="${line%"${line##*[![:space:]]}"}"   # rtrim
        line="${line#"${line%%[![:space:]]*}"}"   # ltrim
        [[ -z "$line" ]] && continue

        if [[ "$line" =~ ^VAULT_DIR=(.*)$ ]]; then
            VAULT_DIR="${BASH_REMATCH[1]}"
            # strip surrounding quotes if present
            VAULT_DIR="${VAULT_DIR%\"}"; VAULT_DIR="${VAULT_DIR#\"}"
            VAULT_DIR="${VAULT_DIR%\'}"; VAULT_DIR="${VAULT_DIR#\'}"
            continue
        fi

        # mapping: split on first run of whitespace/tab
        if [[ "$line" =~ ^([^[:space:]]+)[[:space:]]+(.+)$ ]]; then
            SRC_ARR+=("${BASH_REMATCH[1]}")
            LINK_ARR+=("${BASH_REMATCH[2]}")
        else
            die "Config line $lineno: expected '<source> <link>' or 'VAULT_DIR=...': $raw"
        fi
    done < "$CONFIG_FILE"
}

parse_config

[[ -z "$VAULT_DIR" ]] && die "Config must set VAULT_DIR=<vault root>"
# resolve VAULT_DIR relative to config dir if not absolute
if [[ "$VAULT_DIR" != /* ]]; then
    VAULT_DIR="$CONFIG_DIR/$VAULT_DIR"
fi
VAULT_DIR="$(cd "$VAULT_DIR" 2>/dev/null && pwd)" || die "VAULT_DIR does not exist: $VAULT_DIR"

log "INFO" "vault_dir=$VAULT_DIR config=$CONFIG_FILE dry_run=$DRY_RUN mappings=${#SRC_ARR[@]}"

if [[ ${#SRC_ARR[@]} -eq 0 ]]; then
    log "WARN" "No mappings found in config. Nothing to do."
    exit 0
fi

# ---- create links ---------------------------------------------------------
create_link() {
    # create_link <source_abs> <link_abs>
    local src="$1" link="$2"
    local link_parent
    link_parent="$(dirname "$link")"

    # source must exist
    if [[ ! -e "$src" && ! -L "$src" ]]; then
        log "SKIP" "source missing: $src -> $link"
        return 0
    fi

    # already a symlink pointing where we want? idempotent no-op.
    if [[ -L "$link" ]]; then
        local current
        current="$(readlink "$link")"
        # resolve to absolute for comparison
        local current_abs
        if [[ "$current" != /* ]]; then
            current_abs="$link_parent/$current"
        else
            current_abs="$current"
        fi
        if [[ "$(cd "$current_abs" 2>/dev/null && pwd)" == "$(cd "$src" 2>/dev/null && pwd)" ]]; then
            log "OK" "already linked: $link -> $src"
            return 0
        fi
        log "REFUSE" "exists but points elsewhere (use --dry-run to inspect; remove manually to change): $link -> $current (want $src)"
        return 1
    fi

    # anything else (file/dir) already at the link path: never clobber.
    if [[ -e "$link" ]]; then
        log "REFUSE" "target exists and is not a symlink (refusing to overwrite): $link"
        return 1
    fi

    # ensure parent dir exists
    if [[ ! -d "$link_parent" ]]; then
        if [[ "$DRY_RUN" -eq 1 ]]; then
            log "DRY" "would mkdir -p: $link_parent"
        else
            mkdir -p "$link_parent" || { log "ERROR" "mkdir failed: $link_parent"; return 1; }
        fi
    fi

    if [[ "$DRY_RUN" -eq 1 ]]; then
        log "DRY" "would link: $link -> $src"
        return 0
    fi

    if ln -s "$src" "$link"; then
        log "LINK" "created: $link -> $src"
        return 0
    else
        log "ERROR" "ln failed: $link -> $src"
        return 1
    fi
}

# ---- run ------------------------------------------------------------------
failures=0
for i in "${!SRC_ARR[@]}"; do
    src="${SRC_ARR[$i]}"
    rel="${LINK_ARR[$i]}"

    # resolve source (absolute or relative to config dir)
    if [[ "$src" != /* ]]; then
        src="$CONFIG_DIR/$src"
    fi
    # normalize without requiring existence yet (create_link checks)
    src="$(cd "$(dirname "$src")" 2>/dev/null && pwd)/$(basename "$src")"

    link="$VAULT_DIR/$rel"

    if ! create_link "$src" "$link"; then
        failures=$((failures + 1))
    fi
done

log "INFO" "done. failures=$failures"

if [[ "$failures" -gt 0 ]]; then
    exit 2
fi
exit 0
