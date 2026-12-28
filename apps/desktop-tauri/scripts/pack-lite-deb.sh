#!/bin/sh
# Build a co-installable package using the newly prepared standalone runtime.
set -eu
if [ "$#" -ne 3 ]; then
    echo "Usage: pack-lite-deb.sh PREPARED_RESOURCES_DIR TAURI_BINARY OUTPUT.deb" >&2
    exit 2
fi
resources=$(realpath "$1")
shell=$(realpath "$2")
output=$(realpath -m "$3")
arch=$(dpkg --print-architecture)
case "$arch" in
    arm64) expected='AArch64' ;;
    amd64) expected='Advanced Micro Devices X86-64' ;;
    *) exit 2 ;;
esac
readelf -h "$shell" | tr -s ' ' | grep -F "Machine: $expected" >/dev/null
node="$resources/runtime/primary-runtime/dependencies/node/bin/node"
cli="$resources/dsh/node_modules/@deepseek-ai/dsh/lib/bin.js"
readelf -h "$node" | tr -s ' ' | grep -F "Machine: $expected" >/dev/null
[ "$("$node" "$cli" --version)" = 0.4.0-rc.1 ]
"$node" -e 'const x=require(process.argv[1]);if(x.desktopVersion!=="0.4.0-rc.1"||x.platform!=="linux"||x.arch!==process.arch||x.node!==process.versions.node)process.exit(1)' "$resources/runtime/primary-runtime/runtime.json"
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT HUP INT TERM
root="$stage/lite"
prefix="$root/opt/deepseek-harness-lite-experiment"
mkdir -p "$root/DEBIAN" "$prefix/resources" "$root/usr/bin" "$root/usr/share/applications" "$root/usr/share/pixmaps" "$root/usr/share/doc/deepseek-harness-lite-experiment"
cp -a "$resources/dsh" "$resources/runtime" "$prefix/resources/"
# node-pty ships prebuilt binaries for every OS. Retain only this native target.
case "$arch" in amd64) node_arch=x64 ;; arm64) node_arch=arm64 ;; esac
pty="$prefix/resources/dsh/node_modules/node-pty/prebuilds"
test -f "$pty/linux-$node_arch/pty.node"
for foreign in "$pty"/*; do
    [ "$(basename "$foreign")" = "linux-$node_arch" ] || rm -rf "$foreign"
done
readelf -h "$pty/linux-$node_arch/pty.node" | tr -s ' ' | grep -F "Machine: $expected" >/dev/null
install -m 0755 "$shell" "$prefix/dsh-desktop-tauri"
cat > "$root/usr/bin/deepseek-harness-lite-experiment" <<'LAUNCHER'
#!/bin/sh
set -eu
root=/opt/deepseek-harness-lite-experiment
export DSH_TAURI_NODE="$root/resources/runtime/primary-runtime/dependencies/node/bin/node"
export DSH_TAURI_CLI="$root/resources/dsh/node_modules/@deepseek-ai/dsh/lib/bin.js"
export DSH_PRIMARY_RUNTIME="$root/resources/runtime/primary-runtime"
export PATH="$(dirname "$DSH_TAURI_NODE"):$PATH"
exec "$root/dsh-desktop-tauri" "$@"
LAUNCHER
chmod 0755 "$root/usr/bin/deepseek-harness-lite-experiment"
cat > "$root/usr/bin/dsh-lite-experiment" <<'CLI'
#!/bin/sh
set -eu
root=/opt/deepseek-harness-lite-experiment
# Never reuse the Electron installation's default home.
: "${XDG_DATA_HOME:=$HOME/.local/share}"
export DSH_HOME="$XDG_DATA_HOME/net.xumin.deepseek-harness-lite-experiment/harness"
export DSH_PRIMARY_RUNTIME="$root/resources/runtime/primary-runtime"
node="$root/resources/runtime/primary-runtime/dependencies/node/bin/node"
export PATH="$(dirname "$node"):$PATH"
exec "$node" "$root/resources/dsh/node_modules/@deepseek-ai/dsh/lib/bin.js" "$@"
CLI
chmod 0755 "$root/usr/bin/dsh-lite-experiment"
ln -s deepseek-harness-lite-experiment "$root/usr/bin/deepseek-harness-lite"
ln -s dsh-lite-experiment "$root/usr/bin/dsh-lite"
cp "$(dirname "$0")/../icons/icon.png" "$root/usr/share/pixmaps/deepseek-harness-lite-experiment.png"
cat > "$root/usr/share/applications/deepseek-harness-lite-experiment.desktop" <<'DESKTOP'
[Desktop Entry]
Name=DeepSeek Harness Linux Lite (Preview)
Comment=DeepSeek Harness Linux WebKitGTK carrier (developer preview)
Exec=/usr/bin/deepseek-harness-lite
Icon=deepseek-harness-lite-experiment
Type=Application
Terminal=false
Categories=Development;Utility;
DESKTOP
cp "$(dirname "$0")/../upstream-runtime/LICENSE" "$root/usr/share/doc/deepseek-harness-lite-experiment/copyright"
cp "$(dirname "$0")/../upstream-runtime/THIRD_PARTY_NOTICES.md" "$root/usr/share/doc/deepseek-harness-lite-experiment/"
size=$(du -sk "$root" | cut -f1)
cat > "$root/DEBIAN/control" <<CONTROL
Package: deepseek-harness-lite-experiment
Version: 0.4.0~rc.1-1+lite
Architecture: $arch
Maintainer: Xumin Liang
Installed-Size: $size
Depends: libwebkit2gtk-4.1-0, libgtk-3-0, libnotify4, libnss3, libxss1, libxtst6, xdg-utils, libatspi2.0-0, libuuid1, libsecret-1-0
Section: devel
Priority: optional
Description: DeepSeek Harness Linux Lite community developer preview
 Uses system WebKitGTK and the pinned 0.4.0-rc.1 standalone Node/plugin payload.
 Separate package identity and data directory; does not import Electron profiles.
 Uses the Web profile; native Electron feature parity is not claimed.
CONTROL
mkdir -p "$(dirname "$output")"
dpkg-deb --root-owner-group --threads-max=2 -Zxz -z6 --build "$root" "$output"
dpkg-deb -f "$output" Package Version Architecture Installed-Size
stat -c '%s bytes' "$output"
