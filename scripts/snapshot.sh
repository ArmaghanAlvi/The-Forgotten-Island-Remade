#!/usr/bin/env bash
# Create a numbered, secret-free zip of the project: snapshots/snapshot-NN.zip
#
# Works from the current state of the files on disk, committed or not:
#   - In a git repo: every tracked file plus every untracked file that
#     .gitignore doesn't ignore (so uncommitted edits and new files are in).
#   - Outside git: every file under the project root.
# Either way, a denylist of secret / junk paths is applied on top, and any
# file whose contents look like a private key or API token is left out.
#
# Set DRY_RUN=1 to print what would be included without writing a zip.

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

OUT_DIR="snapshots"

# Directories never included (matched anywhere in the path).
is_excluded_dir() {
    case "/$1" in
        */.git/* | */"$OUT_DIR"/* | */node_modules/* | */.venv/* | */venv/* | \
        */__pycache__/* | */.mypy_cache/* | */.pytest_cache/* | */.ruff_cache/* | \
        */.ssh/* | */.aws/* | */.gnupg/* | */.azure/* | */.kube/* | */.docker/* | \
        */.terraform/*)
            return 0 ;;
    esac
    return 1
}

# File names never included.
is_excluded_name() {
    local base="${1##*/}"
    case "$base" in
        # Example env files are safe and useful.
        .env.example | .env.sample | .env.template | .env.dist)
            return 1 ;;
        .env | .env.* | *.env | .envrc | \
        *.pem | *.key | *.p12 | *.pfx | *.jks | *.keystore | *.kdbx | *.ppk | \
        id_rsa* | id_dsa* | id_ecdsa* | id_ed25519* | \
        .netrc | .npmrc | .pypirc | .pgpass | .htpasswd | .git-credentials | \
        secrets.* | *.secret | *.secrets | credentials | credentials.* | *-credentials.json | \
        service-account*.json | *.tfstate | *.tfstate.* | *.tfvars | \
        settings.local.json | \
        .DS_Store | Thumbs.db | *.pyc | *.pyo | *.log | *.swp | *.zip)
            return 0 ;;
    esac
    return 1
}

# Contents that look like credentials.
SECRET_PATTERN='-----BEGIN ([A-Z]+ )?PRIVATE KEY-----|AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{20,}|sk-ant-[A-Za-z0-9_-]{20,}|sk-[A-Za-z0-9]{32,}|xox[abprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{35}'

has_secret_content() {
    grep -IqE -- "$SECRET_PATTERN" "$1" 2>/dev/null
}

list_candidates() {
    if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
        git ls-files -z --cached --others --exclude-standard
    else
        find . -type f -print0
    fi
}

included=()
skipped=()
flagged=()

while IFS= read -r -d '' path; do
    path="${path#./}"
    # Tracked-but-deleted files, submodule dirs, symlinks to nowhere, etc.
    [ -f "$path" ] || continue
    case "$path" in *$'\n'*) skipped+=("$path (newline in name)"); continue ;; esac

    if is_excluded_dir "$path" || is_excluded_name "$path"; then
        skipped+=("$path")
    elif has_secret_content "$path"; then
        flagged+=("$path")
    else
        included+=("$path")
    fi
done < <(list_candidates)

if [ "${#included[@]}" -eq 0 ]; then
    echo "snapshot: no files to include" >&2
    exit 1
fi

# Next free number: one past the highest existing snapshot-NN.zip.
max=0
for f in "$OUT_DIR"/snapshot-*.zip; do
    [ -e "$f" ] || continue
    n="${f##*/snapshot-}"
    n="${n%.zip}"
    case "$n" in '' | *[!0-9]*) continue ;; esac
    n=$((10#$n))
    if [ "$n" -gt "$max" ]; then max=$n; fi
done
name="$(printf 'snapshot-%02d.zip' $((max + 1)))"

if [ "${DRY_RUN:-0}" = "1" ]; then
    echo "Would create $OUT_DIR/$name with ${#included[@]} file(s):"
    printf '  + %s\n' "${included[@]}"
else
    mkdir -p "$OUT_DIR"
    # Keep snapshots out of git without touching the project's .gitignore.
    [ -e "$OUT_DIR/.gitignore" ] || printf '*\n' > "$OUT_DIR/.gitignore"

    # Build in a temp dir so a failed run never leaves a half-written zip
    # or uses up a number.
    tmpdir="$(mktemp -d)"
    trap 'rm -rf "$tmpdir"' EXIT
    printf '%s\n' "${included[@]}" | zip -q -X "$tmpdir/$name" -@
    mv "$tmpdir/$name" "$OUT_DIR/$name"

    size="$(du -h "$OUT_DIR/$name" | cut -f1 | tr -d ' ')"
    echo "Created $OUT_DIR/$name (${#included[@]} files, $size)"
fi

if [ "${#skipped[@]}" -gt 0 ]; then
    echo "Excluded ${#skipped[@]} file(s) by name/path:"
    printf '  - %s\n' "${skipped[@]}"
fi
if [ "${#flagged[@]}" -gt 0 ]; then
    echo "WARNING: excluded ${#flagged[@]} file(s) whose contents look like secrets:"
    printf '  ! %s\n' "${flagged[@]}"
fi
