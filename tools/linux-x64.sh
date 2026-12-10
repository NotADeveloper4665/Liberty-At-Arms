#!/usr/bin/env bash
# Desktop-only developer entry point. Game data never enters this checkout.
set -euo pipefail

readonly revision=c44f296857d19a8a19a6a36eae98db9a45fe3f9d

die() { printf 'liberty-linux: %s\n' "$*" >&2; exit 1; }

[[ $(uname -s) == Linux && $(uname -m) == x86_64 ]] ||
    die "this entry point requires Linux x86_64"
mode=${1:-}
case "$mode" in
    probe)
        [[ $# == 1 ]] || die "usage: $0 probe"
        command -v vulkaninfo >/dev/null || die "vulkaninfo is missing (Fedora: vulkan-tools)"
        vulkaninfo --summary
        exit
        ;;
    build|run) ;;
    *) die "usage: $0 {probe|build UPSTREAM_CHECKOUT|run UPSTREAM_CHECKOUT [GAME_OPTIONS...]}" ;;
esac
[[ $# -ge 2 && -d $2 ]] || die "supply the separate upstream source checkout"
source_dir=$(realpath -- "$2")
shift 2
[[ -f "$source_dir/tools/setup_repo.py" && -f "$source_dir/CMakePresets.json" ]] ||
    die "not an upstream Liberty Recompiled source tree"
[[ $(git -C "$source_dir" rev-parse HEAD) == "$revision" ]] ||
    die "upstream checkout must be pinned to $revision"
cd "$source_dir"

if [[ $mode == build ]]; then
    [[ $# == 0 ]] || die "build does not take game options"
    jobs=${LIBERTY_LINUX_JOBS:-4}
    [[ $jobs =~ ^[1-9][0-9]*$ ]] || die "LIBERTY_LINUX_JOBS must be a positive integer"
    python3 tools/setup_repo.py --jobs "$jobs"
    cmake --preset linux-release -DREXGLUE_USE_VULKAN=ON
    cmake --build --preset linux-release --target LibertyRecomp --parallel "$jobs"
    exit
fi

binary="$source_dir/out/build/linux-release/LibertyRecomp/LibertyRecomp"
[[ -x $binary && -f $binary ]] || die "Linux executable not built: $binary"

profile=${LIBERTY_LINUX_PROFILE:-"${XDG_DATA_HOME:-$HOME/.local/share}/liberty-at-arms-linux"}
[[ $profile == /* ]] || die "LIBERTY_LINUX_PROFILE must be absolute"
umask 077
mkdir -p -- "$profile/data" "$profile/config" "$profile/cache" "$profile/state"
export XDG_DATA_HOME="$profile/data"
export XDG_CONFIG_HOME="$profile/config"
export XDG_CACHE_HOME="$profile/cache"
export XDG_STATE_HOME="$profile/state"
# The desktop app uses HOME/.config instead of XDG for its game and saves.
if [[ -z ${XAUTHORITY:-} && -r "$HOME/.Xauthority" ]]; then
    export XAUTHORITY="$HOME/.Xauthority"
fi
export HOME="$profile/home"
mkdir -p -- "$HOME/.config"
exec "$binary" "$@"
