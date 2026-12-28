# DeepSeek Harness Linux Lite (developer preview)

English | [中文](README.zh.md)

This community Linux distribution uses a separate Tauri 2 carrier with the existing dsh Web profile and the system WebView (WebKitGTK on Linux, WKWebView on macOS). It is the Linux distribution going forward; the earlier Electron releases remain historical rollback options. It has an independent package and data directory and does not read the reserved Electron desktop profile or existing Harness home. The Web interface is served by the exact-version standalone Node.js CLI rather than reimplemented.

## Local development

Install official Rust and the Tauri system prerequisites. Linux requires WebKitGTK 4.1 and GTK 3 development libraries; macOS requires the Xcode command line tools. Install the matching dsh version in an isolated runtime directory with a supported standalone Node.js version. Set the absolute paths to that Node executable and the installed @deepseek-ai/dsh/lib/bin.js:

```sh
export DSH_TAURI_NODE=/absolute/path/to/node
export DSH_TAURI_CLI=/absolute/path/to/node_modules/@deepseek-ai/dsh/lib/bin.js
cargo test --manifest-path apps/desktop-tauri/Cargo.toml
cargo run --release --manifest-path apps/desktop-tauri/Cargo.toml
```

The owner process captures the fresh login URL from the child stdout, never logs it, and opens an isolated WebView restricted to the authenticated Host's exact loopback origin. No custom Tauri privileged IPC commands or remote capabilities are exposed. Popups are denied. The child uses an experimental application-data directory and the Web profile's normal authentication; it never loads the existing ~/.dsh by default. The app stops the owned child on normal exit or startup failure. A five-second SIGTERM grace period is followed by termination; forced quit and crash recovery need further work.

## Memory profile

The desktop launcher defaults to the compact Node Host strategy introduced in exp2: `--optimize-for-size --max-semi-space-size=4`. The latter reduces the young-generation sizing target, not the maximum old-generation heap. Flags are passed only to the owned Host's Node invocation; there is no inherited `NODE_OPTIONS`, application memory kill threshold, renderer policy change, or plugin removal. Garbage collection can become more frequent during allocation-heavy tasks.

For an A/B comparison or to recover the original V8 policy, launch `DSH_LITE_MEMORY_PROFILE=default deepseek-harness-lite`. The explicit `compact` value is equivalent to an unset variable. Unsupported values report a startup error. The standalone CLI, Electron application and existing user data are unchanged.

The offline benchmark scripts measure whole desktop process-tree PSS after the real workspace mounts, and a separate keyless SDK Host workload through local synthetic streamed responses. Run both in a disposable Linux environment with `--network none`. The GUI benchmark interleaves three fresh launches per memory profile. The SDK workload tests eight turns per run by default; for a larger workload set `DSH_LITE_BENCH_TURNS=16 DSH_LITE_BENCH_RESPONSE_REPEATS=512`. See the [previous native 0.3.0-rc.4-2 receipts](https://github.com/X2M7/deepseek-harness-linux/releases/tag/linux-lite-v0.3.0-rc.4-2) for the historical release baseline and [exp2 memory verification](MEMORY-VERIFICATION.md) for the earlier Mac VM experiment. The new release includes its own native receipts.

## Developer-preview limitations

This preview is the current community Linux release, not a drop-in migration of Electron. The old packages and data remain available for manual rollback. Before claiming full desktop parity, implement and test native account/platform views with credential isolation, secure desktop authentication parity, dialogs/file drag, clipboard, tray and single instance, microphone, explicit task-aware shutdown, crash and child cleanup, plugins, native runtime/CLI/sandbox packaging, preserved data/profile migrations and update policy. WebKit compatibility, including streams, terminal, file workflows, and both amd64/arm64 Linux, must be demonstrated. Treat the version as a developer preview until these checks are complete.

Compare Debian download and fresh-install dependency sizes separately, installed bytes, combined private/PSS memory of the shell and all descendants (including Host and WebKit), startup to authenticated ready, idle CPU, and replay of the same offline workload. Preserve the normal sandbox and authentication and ensure data are not altered by comparison runs.

## Linux installation and build

Build with a native Linux host or the supplied Dockerfile. On an Apple Silicon Mac the arm64 image is native to Docker's Linux VM; Dockerfile.cross-amd64 uses a native arm64 Rust compiler with a separate amd64 sysroot to avoid the observed QEMU rustc crash. Cross-compiling is not native amd64 execution testing.

```sh
cd apps/desktop-tauri
docker buildx build --platform linux/arm64 --output type=local,dest=/tmp/dsh-lite-arm64 .
docker buildx build --platform linux/arm64 -f Dockerfile.cross-amd64 --output type=local,dest=/tmp/dsh-lite-amd64 .
```

The 0.4.0-rc.1 runtime is assembled directly from the exact upstream npm CLI, locked native dependencies and upstream primary-runtime builder at commit a27af8b2726eccfcbdbffc1c79b5100248bb81bc. It uses no Electron package as a build input. The build verifies interpreter/wheel checksums, CLI version, and CPU architecture. See [runtime provenance](upstream-runtime/ORIGIN.txt). On the native Linux architecture:

```sh
docker buildx build --output type=local,dest=/tmp/dsh-lite-runtime -f Dockerfile.runtime .
scripts/pack-lite-deb.sh /tmp/dsh-lite-runtime/resources /absolute/dsh-desktop-tauri /absolute/lite.deb
python3 scripts/verify-coinstall.py /absolute/baseline.deb /absolute/lite.deb
```

For installation, download the matching Debian file and SHA256SUMS from the repository Releases, check its checksum and run `sudo apt install ./deepseek-harness-linux-lite-0.4.0-rc.1-1-$(dpkg --print-architecture).deb`. Launch with `deepseek-harness-lite`, or use `dsh-lite` for the bundled CLI. The package keeps its previous Lite experiment identifier and command aliases so prior Lite users can upgrade without moving their Lite profile. The historical Electron package may be manually uninstalled after backing up its data; the Lite installation never removes it or imports its profile. Installation tests must occur in a disposable Linux test system. Use scripts/smoke-runtime.py to validate persistent authentication isolation and standalone CLI, and scripts/smoke-webview.py in a virtual X11 display with a D-Bus session, accessibility services and Openbox to test the actual private WebKitGTK view. The latter dismisses only the known nonbinding preview notice and optional login prompt; it uses no API key or account. WebDriver cannot drive the current ephemeral Wry context; do not disable private browsing or the WebKit sandbox just to obtain a passing test.

The Linux release workflow builds and verifies both Debian architectures on native runners before publishing. The workflow verifies upgrade from the previous Lite package and checks the distinct Electron paths. A future version must explicitly update the upstream CLI, runtime sources and lockfile, retest and publish a fresh tag. The previous Electron package is only a co-installation test fixture. This preview retains the Web profile rather than claiming native desktop credential or feature parity.

See [historical exp1 verification](VERIFICATION.md) and [exp2 memory measurements](MEMORY-VERIFICATION.md) for measured sizes, test scope and remaining full-parity checks. The AMD64 emulation test needed Mesa softpipe to avoid an LLVM renderer crash; this is a test-environment accommodation, not an application setting or evidence of native amd64 parity.
