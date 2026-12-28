# DeepSeek Harness Linux Lite（开发者预览）

[English](README.md) | 中文

本社区 Linux 发行版使用独立的 Tauri 2 外壳、现有 dsh Web 模式与系统 WebView（Linux 上为 WebKitGTK，macOS 上为 WKWebView）。今后 Linux 发行版采用 Lite，此前的 Electron 发行版作为历史回退选项保留。Lite 使用独立安装包和数据目录，不读取 Electron 保留的桌面配置或现有 Harness 主目录。Web 界面由相同版本的独立 Node.js CLI 提供，不重新实现。

<a id="local-development"></a>

## 本地开发

安装官方 Rust 和 Tauri 系统依赖。Linux 需要 WebKitGTK 4.1 与 GTK 3 开发库；macOS 需要 Xcode 命令行工具。在独立运行时目录安装对应版本的 dsh 与受支持的独立 Node.js。将以下变量设置为 Node 可执行文件和已安装的 @deepseek-ai/dsh/lib/bin.js 的绝对路径：

```sh
export DSH_TAURI_NODE=/absolute/path/to/node
export DSH_TAURI_CLI=/absolute/path/to/node_modules/@deepseek-ai/dsh/lib/bin.js
cargo test --manifest-path apps/desktop-tauri/Cargo.toml
cargo run --release --manifest-path apps/desktop-tauri/Cargo.toml
```

拥有子进程的外壳从其标准输出中获取新登录 URL，不记录该 URL，并打开只能导航至已认证 Host 的精确回环来源的隔离 WebView。不暴露自定义 Tauri 高权限 IPC 命令或远程能力，禁止弹窗。子进程使用独立应用数据目录及 Web 模式的正常认证，默认不会加载现有 ~/.dsh。正常退出或启动失败时应用停止其拥有的子进程。SIGTERM 后等待五秒，再终止子进程；强制退出与崩溃恢复仍需完善。

<a id="memory-profile"></a>

## 内存策略

桌面启动器默认使用 exp2 引入的 Node Host 紧凑策略：`--optimize-for-size --max-semi-space-size=4`。第二个参数缩小新生代容量目标，不限制老生代堆上限。参数只传给外壳拥有的 Host 的 Node 启动命令；不设置继承式 `NODE_OPTIONS`、应用内存终止阈值，不改变渲染策略或移除插件。密集分配内存的任务可能增加垃圾回收频率。

如需 A/B 对照或恢复原 V8 策略，使用 `DSH_LITE_MEMORY_PROFILE=default deepseek-harness-lite` 启动。显式设置 `compact` 与不设变量等效。不支持的值会报告启动错误。独立 CLI、Electron 应用和已有用户数据不变。

离线基准脚本在真实工作区挂载后测量整个桌面进程树的 PSS，并通过本地合成流式响应测量独立 SDK Host 负载。两者均在带 `--network none` 的一次性 Linux 环境运行。GUI 基准对每种内存策略交错进行三次全新启动。SDK 默认测试每次八轮会话；规模更大时设置 `DSH_LITE_BENCH_TURNS=16 DSH_LITE_BENCH_RESPONSE_REPEATS=512`。上一版发布基线见 [0.3.0-rc.4-2 原生测试报告](https://github.com/X2M7/deepseek-harness-linux/releases/tag/linux-lite-v0.3.0-rc.4-2)，早期 Mac 虚拟机实验见 [exp2 内存验收报告](MEMORY-VERIFICATION.md)。新版发行附有本版原生数据。

<a id="developer-preview-limitations"></a>

## 开发者预览版的限制

此预览为当前社区 Linux 发行版，而非 Electron 的无缝迁移方案。历史安装包及数据可用于手动回退。完整桌面功能等价需要实现并验证隔离凭据的原生账户和平台视图、安全桌面认证、对话框和文件拖放、剪贴板、托盘和单实例、麦克风、任务感知退出、崩溃与子进程清理、插件、原生运行时/CLI/沙箱打包、数据与配置迁移和更新策略。还需验证 WebKit 对流式响应、终端与文件工作流的兼容性，以及 Linux amd64/arm64 两种架构。在完成这些验收前，版本仍为开发者预览。

应分别对比 Debian 下载大小和全新安装依赖大小、安装后字节数、外壳及所有子进程（包括 Host 与 WebKit）的总私有内存/PSS、认证就绪启动时间、空闲 CPU 及相同离线负载的回放。对比测试不得修改用户数据或关闭正常沙箱及认证。

<a id="linux-installation-and-build"></a>

## Linux 安装与构建

使用原生 Linux 主机或提供的 Dockerfile 构建。在 Apple Silicon Mac 上，arm64 镜像在 Docker Linux 虚拟机中原生运行；Dockerfile.cross-amd64 使用原生 arm64 Rust 编译器与独立 amd64 sysroot，规避此前 QEMU 运行 rustc 时的崩溃。交叉编译不等同于原生 amd64 执行验证。

```sh
cd apps/desktop-tauri
docker buildx build --platform linux/arm64 --output type=local,dest=/tmp/dsh-lite-arm64 .
docker buildx build --platform linux/arm64 -f Dockerfile.cross-amd64 --output type=local,dest=/tmp/dsh-lite-amd64 .
```

0.4.0-rc.1 运行时直接使用精确版本的上游 npm CLI、锁定的原生依赖及上游提交 a27af8b2726eccfcbdbffc1c79b5100248bb81bc 的 primary-runtime 构建器。不使用 Electron 安装包作为构建输入，并校验解释器和 wheel 的 SHA-256、CLI 版本及 CPU 架构。详情见 [运行时来源](upstream-runtime/ORIGIN.txt)。在原生 Linux 架构环境执行：

```sh
docker buildx build --output type=local,dest=/tmp/dsh-lite-runtime -f Dockerfile.runtime .
scripts/pack-lite-deb.sh /tmp/dsh-lite-runtime/resources /absolute/dsh-desktop-tauri /absolute/lite.deb
python3 scripts/verify-coinstall.py /absolute/baseline.deb /absolute/lite.deb
```

安装时，从本仓库 Releases 下载对应 Debian 文件和 SHA256SUMS，校验后执行 `sudo apt install ./deepseek-harness-linux-lite-0.4.0-rc.1-1-$(dpkg --print-architecture).deb`。启动命令为 `deepseek-harness-lite`，内置 CLI 命令为 `dsh-lite`。保留旧 Lite 实验包标识和命令别名，使已有 Lite 用户不需移动 Lite 配置即可升级。备份数据后可手动卸载历史 Electron 包，Lite 安装不会删除它或导入其配置。在一次性 Linux 测试系统中进行安装验证。使用 scripts/smoke-runtime.py 验证认证隔离和独立 CLI，并在带 D-Bus 会话、辅助功能服务及 Openbox 的虚拟 X11 显示环境中使用 scripts/smoke-webview.py 验证真实隔离 WebKitGTK 界面。后者只关闭已知非约束性的预览提示及可选登录提示，不使用 API 密钥或账户。WebDriver 无法驱动当前临时 Wry 环境，不应只为使测试通过而关闭隐私浏览或 WebKit 沙箱。

Linux 发布流程在原生运行机上构建并验证两种 Debian 架构后才进行发布。流程验证上一版 Lite 的覆盖升级与 Electron 路径互不冲突。后续版本必须明确更新上游 CLI、运行时源码及依赖锁，重新测试并发布新标签。历史 Electron 包仅用于并存验证。本预览保留 Web 模式，不声称原生桌面凭据或功能等价。

测量的安装包大小、测试范围及剩余完整功能验收见 [历史 exp1 验证](VERIFICATION.md) 和 [exp2 内存测量](MEMORY-VERIFICATION.md)。AMD64 仿真测试使用 Mesa softpipe 规避 LLVM 渲染器崩溃；这是测试环境的适配，不是应用设置或原生 amd64 功能等价的证据。
