#!/usr/bin/env bash
# Play the ORIGINAL game in this terminal and record the session (standard playthrough, D15).
#
#   make play-local ROUTE=A          -> docs/evidence/playthroughs/original-local-routeA.txt
#   make play-local ROUTE=B RUN=2    -> docs/evidence/playthroughs/original-local-routeB-run2.txt
#
# The game runs from a copy of original-version/main.py in a fresh temp dir, so nothing
# is ever written into original-version/. An existing transcript is never overwritten.
#
# For testing without playing: DRY_RUN=1 prints the recording command instead of running it;
# PLAY_LOCAL_OUT_DIR sends the transcript somewhere other than docs/; PLAY_LOCAL_UNAME
# pretends to be another OS (Darwin or Linux).

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ROUTE="${ROUTE:-}"
RUN="${RUN:-}"

usage() {
    echo "usage: make play-local ROUTE=A|B|C [RUN=N]" >&2
    echo "  Plays a temp copy of original-version/main.py and records it with 'script' to" >&2
    echo "  docs/evidence/playthroughs/original-local-route<ROUTE>[-run<N>].txt" >&2
    exit 2
}

case "$ROUTE" in
    A | B | C) ;;
    *) usage ;;
esac
case "$RUN" in
    "") suffix="" ;;
    *[!0-9]*) usage ;;
    *) suffix="-run$RUN" ;;
esac

out_dir="${PLAY_LOCAL_OUT_DIR:-$ROOT/docs/evidence/playthroughs}"
out="$out_dir/original-local-route$ROUTE$suffix.txt"
if [ -e "$out" ]; then
    echo "play-local: $out already exists; not overwriting it." >&2
    echo "  Use RUN=2 (or another number) for another run of route $ROUTE." >&2
    exit 1
fi
mkdir -p "$out_dir"

python3 --version

game_dir="$(mktemp -d)"
trap 'rm -rf "$game_dir"' EXIT
cp "$ROOT/original-version/main.py" "$game_dir/main.py"
cd "$game_dir"

os="${PLAY_LOCAL_UNAME:-$(uname -s)}"
case "$os" in
    Darwin) cmd=(script -q "$out" python3 main.py) ;;          # BSD script (macOS)
    Linux) cmd=(script -q -c "python3 main.py" "$out") ;;      # util-linux script
    *) echo "play-local: don't know how to call 'script' on $os" >&2; exit 1 ;;
esac

if [ "${DRY_RUN:-0}" = "1" ]; then
    printf 'would run (in %s):' "$game_dir"
    printf ' %q' "${cmd[@]}"
    printf '\n'
    exit 0
fi

echo "Route $ROUTE. Recording to $out"
echo "(game copy in $game_dir; removed when you finish)"
status=0
"${cmd[@]}" || status=$?
# A non-zero status is expected sometimes (Route B crashes the original), so don't fail here.
echo "Saved $out (exit status $status)"
