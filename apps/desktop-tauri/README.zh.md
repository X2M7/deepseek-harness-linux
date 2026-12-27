# DeepSeek Harness Lite（实验版）

基于 Tauri 2 和系统 WebView，复用原版 dsh Web 与 Node.js Host，不修改 Electron 正式版，也不读取现有 ~/.dsh。启动方式、安全约束、验证要求见 [英文说明](README.md)。

本版本仅验证轻量外壳与 Web Host 链路；桌面登录/安全模型、文件与插件工作流、退出、原生运行时以及双架构 Linux 发布仍需逐项验证，不能直接覆盖正式版。

Linux 实验包使用原版 0.3.0~rc.4-1 中通过 SHA-256 校验的 Node/插件资源，不打包 Chromium。新包、命令、桌面入口及数据目录均独立；不在原版上覆盖安装。用 Dockerfile 构建 ARM64，Dockerfile.cross-amd64 可在 Apple Silicon 的 ARM64 Linux 容器交叉编译 AMD64。检查与打包命令见英文说明。

## 内存策略（exp2）

桌面版默认启用 Node Host 紧凑策略：`--optimize-for-size --max-semi-space-size=4`。仅用于 Host 的 Node 启动参数，不向插件传递全局 NODE_OPTIONS、不限制老生代堆上限、不关闭安全隔离，也不删减 WebKit 功能。垃圾回收频率可能增加。运行 `DSH_LITE_MEMORY_PROFILE=default deepseek-harness-lite-experiment` 即可恢复原策略；独立 CLI 与 Electron 正式版不受影响。

真实桌面窗口空闲内存和独立 SDK 的离线流式负载基准、测试方法及限制见 [内存验收报告](MEMORY-VERIFICATION.md)。
