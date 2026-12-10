#!/usr/bin/env bash
# Create the local-only Fedora RPM from the completed, pinned desktop build.
set -euo pipefail
[[ $# == 2 ]] || { echo "usage: $0 UPSTREAM_CHECKOUT OUTPUT_DIR" >&2; exit 2; }
[[ $(uname -m) == x86_64 && -f /etc/fedora-release ]] ||
    { echo "Build this RPM on x86_64 Fedora" >&2; exit 1; }
repo=$(realpath -- "$1")
mkdir -p -- "$2"
out=$(realpath -- "$2")
recipe=$(cd -- "$(dirname -- "$0")/../packaging/fedora" && pwd)
rev=c44f296857d19a8a19a6a36eae98db9a45fe3f9d
[[ $(git -C "$repo" rev-parse HEAD) == "$rev" ]] ||
    { echo "Expected upstream commit $rev" >&2; exit 1; }
for tool in patchelf rpmbuild readelf desktop-file-validate; do
    command -v "$tool" >/dev/null || { echo "Missing $tool" >&2; exit 1; }
done
build="$repo/out/build/linux-release/LibertyRecomp"
sdk="$repo/glue/rexglue-sdk-main/out/linux-amd64"
exe="$build/LibertyRecomp"
[[ -x "$exe" ]] || { echo "Complete the Linux release build first: $exe" >&2; exit 1; }
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
stage="$tmp/stage"
lib="$stage/usr/lib64/liberty-at-arms"
licenses="$stage/usr/share/licenses/liberty-at-arms"
desktop=io.github.NotADeveloper4665.LibertyAtArms.desktop
install -d "$lib" "$licenses" "$stage/usr/bin" "$stage/usr/share/applications"
install -m 755 "$exe" "$lib/LibertyRecomp"
install -m 755 "$recipe/launcher.sh" "$stage/usr/bin/liberty-at-arms"
desktop-file-validate "$recipe/$desktop"
install -m 644 "$recipe/$desktop" "$stage/usr/share/applications/$desktop"
install -m 644 "$repo/COPYING" "$licenses/LibertyRecomp-COPYING"
install -m 644 "$repo/glue/rexglue-sdk-main/LICENSE" "$licenses/ReXGlue-LICENSE"

# Include only same-build RexGlue DSOs linked by the desktop executable.
# Dependencies supplied by Fedora remain RPM dependencies.
queue=("$lib/LibertyRecomp")
for ((i=0;i<${#queue[@]};++i)); do
    file_path=${queue[i]}
    readelf -h "$file_path" | grep -q 'Advanced Micro Devices X86-64' ||
        { echo "Not an x86-64 ELF: $file_path" >&2; exit 1; }
    needed=$(patchelf --print-needed "$file_path")
    while IFS= read -r soname; do
        case "$soname" in
            librex*.so|librex*.so.*)
                [[ "$soname" =~ ^[a-zA-Z0-9._+-]+$ ]] || exit 1
                [[ ! -e "$lib/$soname" ]] || continue
                if [[ -f "$build/$soname" ]]; then
                    src="$build/$soname"
                else
                    src="$sdk/$soname"
                fi
                install -m 755 "$src" "$lib/$soname"
                queue+=("$lib/$soname")
                ;;
            */*) echo "Unexpected absolute or relative DT_NEEDED: $soname" >&2; exit 1 ;;
        esac
    done <<< "$needed"
    patchelf --set-rpath '$ORIGIN' "$file_path"
done

rpmbuild -bb --define "_topdir $tmp/rpmbuild" --define "liberty_stage $stage" "$recipe/liberty-at-arms.spec"
shopt -s nullglob
pkgs=("$tmp"/rpmbuild/RPMS/x86_64/liberty-at-arms-*.rpm)
[[ ${#pkgs[@]} == 1 ]] || { echo "Expected exactly one binary x86-64 RPM" >&2; exit 1; }
if rpm -qpl "${pkgs[0]}" | grep -Eiq '\.(iso|xex|xexp|rpf|apk|astc)$'; then
    echo "Unexpected game-asset path in RPM" >&2; exit 1
fi
dest="$out/$(basename -- "${pkgs[0]}")"
[[ ! -e "$dest" ]] || { echo "RPM already exists: $dest" >&2; exit 1; }
install -m 644 "${pkgs[0]}" "$dest"
printf 'Built local RPM: %s\n' "$dest"
