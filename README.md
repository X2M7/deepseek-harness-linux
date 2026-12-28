# DeepSeek Harness for Linux

English | [中文](README.zh.md)

DeepSeek Harness for Linux is an independently maintained community edition of [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness), the open-source agent harness (`dsh`) developed by [DeepSeek AI](https://deepseek.com).

The Linux distribution is now **DeepSeek Harness Linux Lite**, using Tauri and system WebKitGTK rather than Electron. Current build target: upstream dsh 0.4.0-rc.1, assembled from the exact published CLI and pinned primary-runtime sources; the older monorepo snapshot is retained for reference. Download the matching `amd64` or `arm64` Debian package and `SHA256SUMS` from [GitHub Releases](https://github.com/X2M7/deepseek-harness-linux/releases). The [Lite guide](apps/desktop-tauri/README.md) covers verification, installation, manual updates, and remaining developer-preview limitations. Electron releases remain historical rollback options; new Linux releases use Lite. Report Linux issues in [this repository](https://github.com/X2M7/deepseek-harness-linux/issues).

It is built on an **everything-is-a-plugin** architecture and powered by [Cordis](https://github.com/cordiverse/cordis), whose design is described in [_A Programming Paradigm for Spatiotemporal Composability_](https://arxiv.org/abs/2608.25512).

Upstream documentation: [https://deepseek-harness.github.io/deepseek-harness/](https://deepseek-harness.github.io/deepseek-harness/)

## Developer preview

DeepSeek Harness is in _developer preview_ and iterating rapidly. **THERE WILL BE COMPATIBILITY-BREAKING CHANGES.**

Review the [safety notice](SAFETY.md) before running the project.

## Run

### Run the upstream Web application from `npm`

Install `Node.js`, then run:

```sh
npx @deepseek-ai/dsh web
```

The command starts the Web UI at `http://127.0.0.1:3080` by default and opens it in the default browser for a local launch. An SSH launch only prints the host URL because the SSH client or editor owns the local forwarded address. Pass `--no-open` to run the server without opening a browser. See [Web UI guide](docs/user/guide/index.md).

### Run from source

To launch the Lite desktop from this repository, follow the prerequisites and runtime paths in the [Lite guide](apps/desktop-tauri/README.md):

```sh
git clone https://github.com/X2M7/deepseek-harness-linux.git
cd deepseek-harness-linux
cargo test --manifest-path apps/desktop-tauri/Cargo.toml
cargo run --release --manifest-path apps/desktop-tauri/Cargo.toml
```

The Lite guide also explains building and packaging the pinned runtime with Docker; the upstream desktop source remains for reference.

## Community and support

- Report Linux desktop issues in [this repository](https://github.com/X2M7/deepseek-harness-linux/issues); discuss the upstream harness through [GitHub Discussions](https://github.com/deepseek-ai/deepseek-harness/discussions).
- Add the [`dsh-plugin`](https://github.com/topics/dsh-plugin) topic to your plugin repository for discoverability.
- Join <a href="https://discord.gg/4MrtZUhpxg">DeepSeek Harness Discord community</a>.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## Development

Start with the [development guide](docs/development.md) and [architecture documentation](docs/architecture.md).

`pnpm run dev:web` builds, serves, and rebuilds client bundles on source edits in one terminal, and `make help` lists the matching Make targets for Web and Desktop; the guide's application commands section owns the full table.

For agents, follow [AGENTS.md](AGENTS.md).

## Citation

```bibtex
@misc{deepseek-harness2026,
  title={DeepSeek Harness: Everything is a Plugin},
  author={DeepSeek-AI},
  year={2026},
  publisher={GitHub},
  howpublished={\url{https://github.com/deepseek-ai/deepseek-harness}},
}
```

## License

[MIT](LICENSE)

Third-party dependencies and their licenses are disclosed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
