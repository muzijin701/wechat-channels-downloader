# Windows 单 Console EXE 与控制台分配策略

[English](0002-windows-single-console-exe.en.md)

Status: accepted

Windows 仅分发单一 Console 子系统可执行文件 `wechat-channels-downloader.exe`，嵌入 `consoleAllocationPolicy=detached` 清单并优先移交独立 Windows Terminal（`pwsh.exe` → `powershell.exe` → `ComSpec`），缺失或移交失败时回退 `AllocConsole` 并恢复 Python 与 Textual 所需的标准流。这样既让已有命令行中的运行原地阻塞等待退出，又兼顾图形界面双击体验，并将 Windows 11 24H2+ 的免闪窗能力作为兼容增强而非最低系统门槛。

## Considered Options

- **GUI 子系统单 EXE + `AttachConsole`**：在 CMD/PowerShell 中会立即返回提示符，无法自然阻塞等待 TUI 结束。
- **双 EXE（独立 GUI 启动器 + CLI 入口）**：增加分发入口与文档复杂度，破坏单一入口的简洁体验。

## Consequences

- 较早版本 Windows 11 忽略 `detached` 清单时，双击仍允许初始控制台短暂出现后再转交 Windows Terminal。
- 必须在导入 TUI 前显式修复无效标准流（含 `sys.__stdin__`/`sys.__stdout__`/`sys.__stderr__`）。
