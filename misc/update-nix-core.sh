#!/bin/bash
# Points the Nix flake at the ngosen submodule's commit. GitHub's archives leave submodules out, so
# flake.nix names that commit itself. Uses nix, or docker where nix is not installed.
#
#   misc/update-nix-core.sh           update flake.nix and flake.lock
#   misc/update-nix-core.sh --check   fail if they name another commit
set -euo pipefail
cd "$(dirname "$0")/.."

# A checked-out submodule may be ahead of what is staged; CI does not check it out.
if [ -e ngosen/.git ]; then
    commit=$(git -C ngosen rev-parse HEAD)
else
    commit=$(git rev-parse :ngosen)
fi
in_flake=$(sed -nE 's#.*"github:ngosen/ngosen/([0-9a-f]{40})".*#\1#p' flake.nix)
in_lock=$(python3 -c 'import json; print(json.load(open("flake.lock"))["nodes"]["ngosen"]["locked"]["rev"])')

if [ "$in_flake" = "$commit" ] && [ "$in_lock" = "$commit" ]; then
    echo "The Nix flake builds the submodule's commit, $commit."
    exit 0
fi
if [ "${1:-}" = --check ]; then
    echo "The ngosen submodule is at $commit, but flake.nix names $in_flake and flake.lock $in_lock."
    echo "Run misc/update-nix-core.sh and commit both files."
    exit 1
fi

sed -i -E "s#github:ngosen/ngosen/[0-9a-f]{40}#github:ngosen/ngosen/$commit#" flake.nix
# Nix copies the whole flake folder into its store, which everyone can read, so it gets only these two files.
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp flake.nix flake.lock "$tmp"
if command -v nix > /dev/null; then
    nix --extra-experimental-features "nix-command flakes" flake lock "path:$tmp"
else
    # Through stdout, so that no file ends up owned by the container's root.
    docker run --rm -v "$tmp/flake.nix:/in/flake.nix:ro" -v "$tmp/flake.lock:/in/flake.lock:ro" \
        nixos/nix sh -c 'cp -r /in /tmp/flake &&
        nix --extra-experimental-features "nix-command flakes" flake lock path:/tmp/flake >&2 &&
        cat /tmp/flake/flake.lock' > "$tmp/new.lock"
    mv "$tmp/new.lock" "$tmp/flake.lock"
fi
# Renamed into place, so a failed copy cannot leave half a lock file.
cat "$tmp/flake.lock" > flake.lock.new
mv flake.lock.new flake.lock
"$0" --check
