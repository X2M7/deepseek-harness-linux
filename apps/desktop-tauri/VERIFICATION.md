# Experimental verification, 2026-12-27

Baseline: linux-v0.3.0-rc.4-1 (SHA256SUMS verified), source base a3014300. The Lite artifacts retain the original release's physical dsh and runtime payloads, with the new Tauri carrier only.

| Architecture | Original DEB bytes | Lite DEB bytes | Download reduction |
| --- | ---: | ---: | ---: |
| arm64 | 323000556 | 203660900 | 36.95% |
| amd64 | 347093480 | 222944136 | 35.77% |

The arm64 stripped native carrier is about 11 MiB; the amd64 carrier is about 12 MB. These are not the full application sizes. Dependencies such as system WebKitGTK are separate and must be included when evaluating a clean installation.

## Verified

- Mac Apple Silicon: Tauri build, native WKWebView displayed the actual Harness workspace, authenticated local HTTP returned 401/303/200; latest four Rust tests and format check passed.
- Linux arm64 on the Mac's native ARM Docker VM: four Rust tests and release build passed; both packages co-installed in a disposable Debian test system; the installed CLI reported 0.3.0-rc.4. Runtime smoke verified 401/303/200 twice, fresh credentials, old cookie rejection, no default ~/.dsh and exit 0. The actual private WebKitGTK workspace rendered with nine accessible buttons and an editor; normal window close reaped the owned Node Host.
- Linux amd64: cross-compiled with native ARM rustc and an amd64 Debian sysroot after x86 rustc under QEMU crashed. Verified ELF architecture, installation, dynamic dependencies, CLI version and the same HTTP/restart/exit smoke. Default emulated graphics failed in LLVM; the disposable QEMU test succeeded with Mesa softpipe, without disabling the WebKit sandbox/private context. The actual workspace displayed nine accessible buttons and an editor, and normal window close reaped Node.
- File lists are disjoint from the respective released Electron packages (30,151 arm64 and 30,152 amd64 non-directory files); no bundled Electron shell files. Package IDs and launch commands are separate. Package hashes were checked.

A first-launch, no-credential ARM64 Xvfb test reported 1.48 s to the Lite window and 1012.6 MiB median aggregate PSS. The original Electron GUI could not start in that container (namespace and zygote errors); this is not a matched CPU, startup or RAM comparison, and no RAM reduction is established.

## Remaining release gates

Native amd64 physical or native runner testing (not QEMU); real Wayland and X11 desktop features; full desktop credential model parity (currently the normal Web token exchange and a private context are used); sign-in, external documents and native dialogs, tray, file drag, permissions, plugin and real model flows, secure runtime staging, recovery when forced termination or active work occurs, vulnerability audit, matched process-tree benchmarks and tested data migration. The native CI workflow is local and has not run. No GitHub push, PR, release, formal package replacement, or modification of the existing user data occurred.

SHA-256 of the local packages:

- arm64: b3f8c00c1f1d400f9f8b393f23f0cfaaada2682fc0221720503ef058f4a9a4e7
- amd64: a36946681c9ff4239572903bf718f39e745a0e2a0ad9e9472c9e4a82bb7451ce
