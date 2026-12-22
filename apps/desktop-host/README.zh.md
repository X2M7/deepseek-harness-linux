# Desktop Host

[English](README.md) | 中文

## 概述

私有 Desktop Host 在 Linux 上使用内置标准 Node.js，在 macOS 和 Windows 上使用 Electron Node 模式，运行桌面 profile 和内置 CLI。桌面壳负责 Host 启动、经过认证的 Web 访问、账户会话 IPC、任务检查及关闭。请使用[桌面开发与打包命令](../desktop/README.zh.md)；此包不提供独立的应用启动器。

## 打包后的原生依赖

Linux 使用 `resources/runtime/primary-runtime/dependencies/node/bin/node` 启动 Host 和 CLI。[桌面打包配置](../desktop/scripts/electron-builder-config.mjs)将完整生产依赖树放在物理目录 `resources/dsh`。Sharp 与其他原生 addon 使用标准 Node.js；Office 引擎与 Landlock 启动器保留可执行的文件系统路径。现有沙箱提供方仍保留其隔离检查与失败行为。

打包时，[成品检查](../desktop/scripts/smoke-packaged-runtime.ts)会在启动应用前比对 Linux 运行时复制前后的描述符，并核验运行时文件。[Host 冒烟测试](../desktop/scripts/smoke-runtime.ts)使用内置 Python 和 LibreOffice 检查 Office 提供方。

[桌面认证接收器](src/authentication.ts)通过私有 IPC 接收一次性传递的凭据，拒绝格式错误或重复的消息。桌面壳使用该凭据向本地 Host 发送经过认证的请求。

## 验证

[认证测试](tests/authentication.spec.ts)覆盖凭据传递、关闭和断开连接。[CLI 启动器测试](../desktop/tests/cli-launcher.spec.ts)检查参数转发与退出码。Linux [运行时冒烟测试](../desktop/tests/fixtures/runtime-payload-smoke.mjs)检查独立 Node.js、Sharp PNG 编解码、Landlock 能力探测和原生 flock 加锁。打包命令见[桌面指南](../desktop/README.zh.md#linux-desktop)。
