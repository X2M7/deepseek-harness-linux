# Memory optimization verification — exp2 (2026-12-28)

The experimental desktop uses the same pinned standalone Node/DSH payload and private WebKitGTK view as exp1. Only the owned Node Host invocation is changed: compact adds `--optimize-for-size --max-semi-space-size=4`, without setting a maximum old-space size, global NODE_OPTIONS, a WebKit memory limit or renderer/sandbox changes. `DSH_LITE_MEMORY_PROFILE=default` restores the original V8 policy. The original Electron package and experimental standalone CLI are not changed.

## Controlled measurements

Apple Silicon Mac, Docker Linux VM (12 virtual CPUs, about 8 GB allocated RAM), Debian Bookworm, Xvfb/Openbox, ordinary non-root tester, network disabled. ARM64 is native to the Linux VM; AMD64 is QEMU emulation with the same softpipe renderer for both profiles. The AMD64 results include emulation and software-rendering overhead: they are not estimates of native x86-64 memory.

For the GUI, benchmark-memory.py measures PSS (proportional set size) of the complete program's observed process tree, not summed RSS. It mounts the real private workspace, dismisses only the nonbinding preview/optional sign-in notices, waits five seconds, samples once per second five times, closes normally, and repeats in six interleaved fresh profiles (three per strategy). Each reported number is the median of per-launch medians. The SDK script is a separate Host-only test with a loopback mocked model, not a real model or full desktop session. Each profile runs twice, with eight 3136-byte prompts and 7936-byte streamed responses. The additional sixteen-turn run uses 31744-byte streamed responses; it ran against the same pinned runtime from exp1 with the identical explicit flags. Peak means peak sampled PSS, not a theoretical worst-case peak.

| Metric (MiB) | Original V8 | Compact V8 | Reduction |
| --- | ---: | ---: | ---: |
| ARM64 whole desktop idle PSS | 974.92 | 793.32 | 18.63% |
| ARM64 Node Host idle PSS | 384.21 | 198.67 | 48.29% |
| ARM64 SDK 8-turn peak observed PSS | 299.49 | 182.94 | 38.92% |
| ARM64 SDK 8-turn retained PSS | 299.49 | 181.43 | 39.42% |
| ARM64 SDK 16-turn peak observed PSS | 303.74 | 187.37 | 38.31% |
| ARM64 SDK 16-turn retained PSS | 201.01 | 185.46 | 7.74% |
| AMD64 QEMU whole desktop idle PSS | 1713.04 | 1556.94 | 9.11% |
| AMD64 QEMU SDK 8-turn peak observed PSS | 474.14 | 357.59 | 24.58% |

ARM64 native VM startup to mounted workspace: median 2.644 s default, 2.939 s compact. The longer Host-only synthetic workload median turn time was about 1.175 s versus 1.217 s. Benchmarks share the VM with the builds/emulation and are not a rigorous CPU/latency experiment; do not claim improved startup or universal speed. Compact can increase GC work. PSS of the ARM64 WebKit renderer remains roughly 456 MiB and is the next investigation target. Preliminary allocator arena/renderer thread tweaks reduced only about 1–2% individually; neither is enabled. No artificial memory cap, forced GC timer, plugin removal, disabled sandbox or disabled rendering feature was used.

## Regression results

- Mac native: six Rust unit tests passed, fmt and release build passed. No new launch in the user's running Mac application; the existing test bundle/window was not overwritten.
- ARM64 native container: six Rust unit tests and release build passed. Final exp2 Debian package installed. 30,151 files disjoint from released Electron package. CLI reports 0.3.0-rc.4. Loopback 401/303/200, fresh token and old cookie rejected on restart, both hosts exited 0; private GUI mounted (10 accessible buttons, editor) and normal close reaped Node. Six GUI benchmark runs and four SDK runs completed. Separate longer SDK workload: four runs, 16 completed turns each.
- AMD64: native ARM Rust cross-compile produced the x86-64 executable. Installed final package in disposable QEMU environment, 30,152 files disjoint from Electron. Same CLI/auth/restart/private WebKit GUI/normal close checks passed (10 accessible buttons plus editor). Six GUI benchmark runs and four SDK runs completed; native AMD64 runner remains unverified.
- Both packages retain the exact-version original runtime resources. The package version is 0.3.0~rc.4-1+lite.exp2, with the same separate Lite package identity. No change to existing Electron data. Replacing the current Lite experiment remains reversible via default V8 profile or prior exp1 artifact.
- Native CI includes both benchmarks but has not been run or pushed.

## Deliverables

```text
ec36916c0b7c4186f06a02beb48dba4b7a572aab4612d335ea925534f4e5a9e0  deepseek-harness-lite-experiment-0.3.0-rc.4-1-exp2-amd64.deb
13114cff43a7d12f99a2fe05f2fbc7da7f25ec22138a71fe876058cd16ed71d5  deepseek-harness-lite-experiment-0.3.0-rc.4-1-exp2-arm64.deb
```

Install the matching Debian package on a compatible Linux system. Use `DSH_LITE_MEMORY_PROFILE=default deepseek-harness-lite-experiment` if a workload regresses. Raw local receipts are copied alongside the packages: verify-arm64.log, verify-amd64.log, workload-arm64-long.log, probe-arm64.log and workload-arm64.log. Full production desktop feature/security parity, real account/model flows, native AMD64 and long-running heavy plugin behavior are still release gates. This is an experimental change, not a verified production replacement.
