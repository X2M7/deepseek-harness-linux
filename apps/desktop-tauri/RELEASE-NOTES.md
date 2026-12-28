# DeepSeek Harness Linux Lite 0.3.0-rc.4-2

This is the community Linux developer-preview distribution moving forward. The desktop carrier is Tauri 2 with system WebKitGTK, not Electron/Chromium. The underlying dsh CLI and runtime remain pinned to 0.3.0-rc.4. Prior Electron releases remain available for rollback; future Linux release jobs build Lite only.

- Compact Node Host memory policy (reversible with `DSH_LITE_MEMORY_PROFILE=default deepseek-harness-lite`). In the previous ARM64 Docker VM A/B test, whole-desktop idle PSS decreased from 975 to 793 MiB, and sixteen-turn synthetic SDK Host peak PSS from 304 to 187 MiB. These are Lite-to-Lite comparisons, not Electron-to-Lite RAM measurements.
- Native AMD64 and ARM64 Debian build, installed CLI authentication and restart, private WebKitGTK window, normal-close Node cleanup and offline synthetic workload tests are required by the release workflow. The attached logs are the actual native execution receipts.
- The Web profile is not a feature-identical Electron desktop replacement. It uses an independent data directory and does not import or delete the existing Electron profile. Real model/account, tray, drag-and-drop, native dialogs, microphone, heavy plugin workflows and full desktop security parity still need acceptance. It remains a developer preview.
- Bundled runtime comes from the checksum-verified historical 0.3.0-rc.4-1 packages (not Electron executable files). As disclosed in that release, Pillow's optional ImageMath operations have an [open denial-of-service advisory](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9). Avoid processing untrusted images with ImageMath. Keep your distribution's WebKitGTK security updates installed.

Download the two-architecture package appropriate to your CPU and SHA256SUMS, then:

```sh
sha256sum --check --ignore-missing SHA256SUMS
sudo apt install ./deepseek-harness-linux-lite-0.3.0-rc.4-2-$(dpkg --print-architecture).deb
deepseek-harness-lite
```

The bundled CLI is `dsh-lite`. The existing Lite exp2 package identity/aliases are retained for upgrade; Electron is not automatically uninstalled. Back up existing data before removing any old package.

---

中文版：本版开始，Linux 社区发行版使用 Lite（Tauri 2 + 系统 WebKitGTK），不再发布新的 Electron 外壳。原 Electron 版本作为历史回退选项保留。默认启用已实测的紧凑 Node 内存策略，可使用 `DSH_LITE_MEMORY_PROFILE=default` 恢复。提供原生 AMD64 与 ARM64 安装包和 SHA-256 校验文件，实际原生测试日志随发布附上。该版本仍为开发者预览：采用 Web 模式、独立数据目录，不删除或迁移旧版数据，不声称与原生 Electron 的全部功能和认证模型等价。请按上方命令安装；新启动命令为 `deepseek-harness-lite`。
