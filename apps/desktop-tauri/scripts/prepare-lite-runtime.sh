#!/bin/sh
# Run only in a disposable native Linux build environment.
set -eu
[ "$#" -eq 2 ] || { echo 'Usage: prepare-lite-runtime.sh UPSTREAM_RUNTIME_SOURCE OUTPUT_RESOURCES' >&2; exit 2; }
source=$(realpath "$1")
output=$(realpath -m "$2")
[ ! -e "$output" ] || { echo 'Output must not exist' >&2; exit 2; }
case "$(uname -m)" in
  x86_64) target=linux-x64; archive=linux-x64.tar.gz; hash=061ec3e3062115705b56b51fa9cc330ab50d34b6969387d4e4b1a50c6809acc2 ;;
  aarch64) target=linux-arm64; archive=linux-arm64.tar.gz; hash=261af2af250dfd7e9f25cf151d1b2713a0adf8f10a9ad116c4947f68627affe8 ;;
  *) exit 2 ;;
esac
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT HUP INT TERM
cd "$work"
curl --fail --location --retry 2 -o node.tgz "https://nodejs.org/dist/v24.22.3/node-v24.22.3-$archive"
printf '%s  node.tgz\n' "$hash" | sha256sum -c -
mkdir bootstrap assembly
tar -xzf node.tgz -C bootstrap --strip-components=1
export PATH="$work/bootstrap/bin:$PATH" HOME="$work/home"
mkdir "$HOME"
export npm_config_registry=https://registry.npmjs.org npm_config_ignore_scripts=true
cp -a "$source/package.json" "$source/package-lock.json" "$source/scripts" assembly/
cd assembly
npm ci --ignore-scripts --no-audit --no-fund
npm audit --omit=dev --audit-level=high --package-lock-only
node -e 'const fs=require("node:fs"),p=JSON.parse(fs.readFileSync("node_modules/@deepseek-ai/dsh/package.json"));if(p.version!=="0.4.0-rc.1")process.exit(1)'
# The unmodified, pinned upstream builder validates assets and executes native
# Python, package-manager, and interpreter checks before creating a payload.
node scripts/primary-runtime/prepare.ts --target "$target" --output "$work/runtime" --cache "$work/downloads"
# Materialize only production CLI modules; the build tools are not bundled.
npm ci --omit=dev --ignore-scripts --no-audit --no-fund
mkdir "$work/resources" "$work/resources/dsh"
mv node_modules "$work/resources/dsh/"
mv "$work/runtime" "$work/resources/runtime"
export DSH_HOME="$work/probe-home" DSH_PRIMARY_RUNTIME="$work/resources/runtime/primary-runtime" DSH_TELEMETRY_DISABLED=1
node="$DSH_PRIMARY_RUNTIME/dependencies/node/bin/node"
cli="$work/resources/dsh/node_modules/@deepseek-ai/dsh/lib/bin.js"
[ "$("$node" "$cli" --version)" = 0.4.0-rc.1 ]
mkdir -p "$(dirname "$output")"
mv "$work/resources" "$output"
echo 'PASS: native standalone 0.4.0-rc.1 CLI and upstream primary-runtime'
