#!/usr/bin/bash
set -euo pipefail
bin_dir=$(dirname -- "$(readlink -f -- "$0")")
binary="$bin_dir/../lib64/liberty-at-arms/LibertyRecomp"
[[ -x "$binary" ]] || { echo "Liberty-At-Arms executable is missing" >&2; exit 1; }
profile=${LIBERTY_LINUX_PROFILE:-"${XDG_DATA_HOME:-$HOME/.local/share}/liberty-at-arms-linux"}
[[ "$profile" == /* ]] || { echo "LIBERTY_LINUX_PROFILE must be absolute" >&2; exit 1; }
umask 077
mkdir -p -- "$profile/data" "$profile/config" "$profile/cache" "$profile/state"
export XDG_DATA_HOME="$profile/data" XDG_CONFIG_HOME="$profile/config"
export XDG_CACHE_HOME="$profile/cache" XDG_STATE_HOME="$profile/state"
# The desktop app uses HOME/.config instead of XDG for its game and saves.
if [[ -z ${XAUTHORITY:-} && -r "$HOME/.Xauthority" ]]; then
    export XAUTHORITY="$HOME/.Xauthority"
fi
export HOME="$profile/home"
mkdir -p -- "$HOME/.config"
exec "$binary" "$@"
