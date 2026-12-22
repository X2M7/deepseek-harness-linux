# Desktop Host

English | [中文](README.zh.md)

## Summary

The private Desktop Host runs the desktop profile and bundled CLI under bundled standard Node.js on Linux or Electron's Node mode on macOS and Windows. The desktop shell owns Host startup, authenticated Web access, account-session IPC, task inspection, and shutdown. Use the [desktop development and packaging commands](../desktop/README.md); this package does not provide an independent application launcher.

## Packaged native dependencies

Linux starts the Host and CLI with `resources/runtime/primary-runtime/dependencies/node/bin/node`. The [desktop packaging configuration](../desktop/scripts/electron-builder-config.mjs) places the complete production dependency tree in the physical `resources/dsh` directory. Sharp and other native addons run under standard Node.js; Office engines and the Landlock launcher retain executable filesystem paths. The existing sandbox providers retain their confinement checks and failure behavior.

Before launching the application, [packaging checks](../desktop/scripts/smoke-packaged-runtime.ts) compare the copied Linux runtime descriptor with the prepared one and verify the runtime files. The [Host smoke test](../desktop/scripts/smoke-runtime.ts) checks the Office provider using bundled Python and LibreOffice.

The [Desktop authentication receiver](src/authentication.ts) accepts a single credential over private IPC. It rejects malformed and duplicate messages. The shell uses this credential to authenticate requests to the local Host.

## Verification

The [authentication tests](tests/authentication.spec.ts) cover credential delivery, shutdown and disconnection. The [CLI launcher tests](../desktop/tests/cli-launcher.spec.ts) check argument forwarding and exit status. On Linux the [runtime smoke test](../desktop/tests/fixtures/runtime-payload-smoke.mjs) checks standalone Node.js, Sharp PNG encoding and decoding, the Landlock capability probe and native flock locking. See the [desktop guide](../desktop/README.md#linux-desktop) for the packaging commands.
