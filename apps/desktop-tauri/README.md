# DeepSeek Harness Lite (experimental)

This separate Tauri 2 carrier uses the existing dsh Web profile and the system WebView (WebKitGTK on Linux, WKWebView on macOS). It deliberately does not replace the Electron application or access its reserved desktop profile or existing Harness home. The Web interface is served by the exact-version standalone Node.js CLI rather than reimplemented.

## Local prototype

Install official Rust and the Tauri system prerequisites. Linux requires WebKitGTK 4.1 and GTK 3 development libraries; macOS requires the Xcode command line tools. Install the matching dsh version in an isolated runtime directory with a supported standalone Node.js version. Set the absolute paths to that Node executable and the installed @deepseek-ai/dsh/lib/bin.js:

```sh
export DSH_TAURI_NODE=/absolute/path/to/node
export DSH_TAURI_CLI=/absolute/path/to/node_modules/@deepseek-ai/dsh/lib/bin.js
cargo test --manifest-path apps/desktop-tauri/Cargo.toml
cargo run --release --manifest-path apps/desktop-tauri/Cargo.toml
```

The owner process captures the fresh login URL from the child stdout, never logs it, and opens an isolated WebView restricted to the authenticated Host's exact loopback origin. No custom Tauri privileged IPC commands or remote capabilities are exposed. Popups are denied. The child uses an experimental application-data directory and the Web profile's normal authentication; it never loads the existing ~/.dsh by default. The app stops the owned child on normal exit or startup failure. A five-second SIGTERM grace period is followed by termination; forced quit and crash recovery need further work.

## Memory profile

The desktop launcher defaults to the compact Node Host strategy in exp2: `--optimize-for-size --max-semi-space-size=4`. The latter reduces the young-generation sizing target, not the maximum old-generation heap. Flags are passed only to the owned Host's Node invocation; there is no inherited `NODE_OPTIONS`, application memory kill threshold, renderer policy change, or plugin removal. Garbage collection can become more frequent during allocation-heavy tasks.

For an A/B comparison or to recover the original V8 policy, launch `DSH_LITE_MEMORY_PROFILE=default deepseek-harness-lite-experiment`. The explicit `compact` value is equivalent to an unset variable. Unsupported values report a startup error. The standalone CLI, Electron application and existing user data are unchanged.

The offline benchmark scripts measure whole desktop process-tree PSS after the real workspace mounts, and a separate keyless SDK Host workload through local synthetic streamed responses. Run both in a disposable Linux environment with `--network none`. The GUI benchmark interleaves three fresh launches per memory profile. The SDK workload tests eight turns per run by default; for a larger workload set `DSH_LITE_BENCH_TURNS=16 DSH_LITE_BENCH_RESPONSE_REPEATS=512`. See [memory verification](MEMORY-VERIFICATION.md) for measured results and scope.

## Validation before replacement

This is a migration prototype, not a drop-in replacement or a release. Keep the existing Electron packages. Before production migration, implement and test native account/platform views with credential isolation, secure desktop authentication parity, dialogs/file drag, clipboard, tray and single instance, microphone, explicit task-aware shutdown, crash and child cleanup, plugins, native runtime/CLI/sandbox packaging, preserved data/profile migrations and update policy. WebKit compatibility, including streams, terminal, file workflows, and both amd64/arm64 Linux, must be demonstrated. Publish nothing until then.

Compare Debian download and fresh-install dependency sizes separately, installed bytes, combined private/PSS memory of the shell and all descendants (including Host and WebKit), startup to authenticated ready, idle CPU, and replay of the same offline workload. Preserve the normal sandbox and authentication and ensure data are not altered by comparison runs.

## Linux build and local Debian package

Build with a native Linux host or the supplied Dockerfile. On an Apple Silicon Mac the arm64 image is native to Docker's Linux VM; Dockerfile.cross-amd64 uses a native arm64 Rust compiler with a separate amd64 sysroot to avoid the observed QEMU rustc crash. Cross-compiling is not native amd64 execution testing.

```sh
cd apps/desktop-tauri
docker buildx build --platform linux/arm64 --output type=local,dest=/tmp/dsh-lite-arm64 .
docker buildx build --platform linux/arm64 -f Dockerfile.cross-amd64 --output type=local,dest=/tmp/dsh-lite-amd64 .
```

The local packaging script uses only the verified original 0.3.0~rc.4-1 Debian runtime payload from the project's release. It does not reuse Electron binaries, app.asar, installer hooks, or the reserved desktop profile. It checks the original SHA-256, architecture, and version before creating the separate experimental package. From a Linux environment:

```sh
scripts/pack-lite-deb.sh /absolute/baseline.deb /absolute/dsh-desktop-tauri /absolute/lite.deb
python3 scripts/verify-coinstall.py /absolute/baseline.deb /absolute/lite.deb
```

Installation and tests must occur in a disposable Linux test system. The package and executable names are distinct: deepseek-harness-lite-experiment and dsh-lite-experiment. The normal package remains installed and unaffected. Use scripts/smoke-runtime.py to validate persistent authentication isolation and standalone CLI, and scripts/smoke-webview.py in a virtual X11 display with a D-Bus session, accessibility services and Openbox to test the actual private WebKitGTK view. The latter dismisses only the known nonbinding preview notice and optional login prompt; it uses no API key or account. WebDriver cannot drive the current ephemeral Wry context; do not disable private browsing or the WebKit sandbox just to obtain a passing test.

The experimental package is a local comparison artifact. Its release payload stays pinned; a production implementation should build the shared runtime directly from the matching source commit and retain the desktop credential model and all native features.

See [verification](VERIFICATION.md) for measured package sizes, actual install checks and remaining release gates. The AMD64 emulation test needed Mesa softpipe to avoid an LLVM renderer crash; this is a test-environment accommodation, not an application setting or evidence of native amd64 parity.
