#!/bin/sh
# install-environment.sh <build dir> <bin dir> <legacy commands 0|1> <shell extension 0|1>: the install sets
# the session variables kitty needs on X11 and puts the commands and the GNOME extension in place.
set -eu
dest=$(mktemp -d)
trap 'rm -rf "$dest"' EXIT
DESTDIR="$dest" cmake --install "$1" --prefix /usr >/dev/null
fail() {
    echo "FAIL: $1" >&2
    exit 1
}
file="$dest/usr/lib/environment.d/60-ibus-ngosen.conf"
grep -qx 'GLFW_IM_MODULE=ibus' "$file" 2>/dev/null || fail "$file does not set GLFW_IM_MODULE=ibus"
# Sessions that do not take the systemd user environment (LightDM: Cinnamon, Xfce, MATE) read profile.d.
# Under /etc for a /usr prefix, under the prefix otherwise.
profile=$(find "$dest" -path '*/etc/profile.d/ibus-ngosen.sh')
[ -n "$profile" ] || fail "profile.d/ibus-ngosen.sh is not installed"
[ "$(env -i sh -c ". '$profile'; sh -c 'echo \$GLFW_IM_MODULE'")" = ibus ] || fail "$profile does not export GLFW_IM_MODULE=ibus"
[ "$(env -i GLFW_IM_MODULE=other sh -c ". '$profile'; echo \$GLFW_IM_MODULE")" = other ] || fail "$profile overrides a value the user set"
# The commands keep the edition's prefix; the fcitx5 edition's names are only links to them.
case $2 in
/*) bin="$dest$2" ;;
*) bin="$dest/usr/$2" ;;
esac
for command in toggle check save-log; do
    [ -x "$bin/ibus-ngosen-$command" ] || fail "ibus-ngosen-$command is not installed"
    link="$bin/ngosen-$command"
    if [ "$3" = 1 ]; then
        [ "$(readlink "$link")" = "ibus-ngosen-$command" ] || fail "ngosen-$command does not link to ibus-ngosen-$command"
    else
        [ ! -e "$link" ] && [ ! -L "$link" ] || fail "ngosen-$command is installed with NGOSEN_IBUS_LEGACY_COMMANDS off"
    fi
done
extension=$(find "$dest" -type d -name 'forward-keys@ngosen.github.io' -path '*/gnome-shell/extensions/*')
if [ "$4" = 1 ]; then
    [ -f "$extension/metadata.json" ] || fail "the GNOME extension is not installed"
else
    [ -z "$extension" ] || fail "the GNOME extension is installed with NGOSEN_IBUS_SHELL_EXTENSION off"
fi
