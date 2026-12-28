# DeepSeek Harness Linux Lite 0.4.0-rc.1-1

Matches upstream DeepSeek Harness 0.4.0-rc.1 (source tag dsh-v0.4.0-rc.1,
commit a27af8b2726eccfcbdbffc1c79b5100248bb81bc). This is an independently
maintained Linux developer preview using Tauri 2 and system WebKitGTK, not
Electron. The npm CLI and pinned native interpreter/Office payload are
assembled directly for each architecture; no old Electron package is used
to assemble the runtime. See [runtime provenance](https://github.com/X2M7/deepseek-harness-linux/blob/linux-lite-v0.4.0-rc.1-1/apps/desktop-tauri/upstream-runtime/ORIGIN.txt).

- The compact Node Host memory policy remains reversible using
  `DSH_LITE_MEMORY_PROFILE=default deepseek-harness-lite`. Actual native
  benchmark results are attached to the release; they are Lite-to-Lite
  comparisons.
- Dependency security pins: MCP client/server/core 2.3.0, tar 8.2.3, fflate
  0.8.3 and pnpm 11.29.1. The production npm lockfile audit on 2026-12-28
  reported zero advisories. This is not a whole-system or Python CVE scan.
  The upstream Python payload retains the [Pillow ImageMath advisory](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9);
  avoid untrusted ImageMath input and keep system WebKitGTK updated.
- Both native Debian jobs must pass version, authentication, fresh private
  WebKitGTK workspace, process cleanup, PTY, MCP, archive round trips,
  older Lite package upgrade and offline workload checks before publication.
- The package and data directory remain distinct from Electron. The new
  release preserves the previous Lite package identity; back up existing
  data first, since upstream developer previews may change the data format.
  Real-account use and full native desktop feature/security parity have
  not been established.

Download the Debian package appropriate to your CPU and SHA256SUMS:

```sh
sha256sum --check --ignore-missing SHA256SUMS
sudo apt install ./deepseek-harness-linux-lite-0.4.0-rc.1-1-$(dpkg --print-architecture).deb
deepseek-harness-lite
```

The bundled CLI is `dsh-lite`. Prior releases remain available for rollback;
do not downgrade a migrated profile without restoring its backup.

---

中文版：本次同步上游 DeepSeek Harness 0.4.0-rc.1。继续采用 Tauri 2 +
系统 WebKitGTK、独立 Node Host，不再构建 Electron 外壳。直接构建官方固定版本
CLI 和原生运行时，修补 MCP、tar、fflate 以及 pnpm 依赖。生产 npm 锁的扫描截至
2026-12-28 无已知公告，但并不代表所有组件无漏洞；Python Pillow 中已知
ImageMath 公告仍需注意。AMD64 与 ARM64 的安装、启动、安全回归和旧 Lite 覆盖
升级通过后才发布，实际测试报告附在发行页。仍为开发者预览版，升级前应备份
数据；不导入或删除 Electron 配置。
