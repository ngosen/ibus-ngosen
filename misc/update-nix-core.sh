#!/bin/bash
# Points the Nix flake at the ngosen submodule's commit. GitHub's archives leave submodules out, so
# flake.nix names that commit itself. Uses nix, or docker where nix is not installed.
#
#   misc/update-nix-core.sh           update flake.nix and flake.lock
#   misc/update-nix-core.sh --check   fail if they name another commit
set -euo pipefail
cd "$(dirname "$0")/.."

# The index, so a submodule update that is staged but not committed counts too.
commit=$(git rev-parse :ngosen)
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
lock='nix --extra-experimental-features "nix-command flakes" flake lock path:.'
if command -v nix > /dev/null; then
    sh -c "$lock"
else
    # Only the two files are needed, and root in the container must not own the result.
    docker run --rm -v "$PWD/flake.nix:/in/flake.nix:ro" -v "$PWD/flake.lock:/in/flake.lock:ro" nixos/nix \
        sh -c "mkdir /tmp/flake && cp /in/flake.nix /in/flake.lock /tmp/flake/ && cd /tmp/flake && $lock >&2 && cat flake.lock" \
        > flake.lock.new
    mv flake.lock.new flake.lock
fi
exec "$0" --check
