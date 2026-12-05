# 使用指南：配置与运行排查

[English](user-guide.en.md) · [返回首页](../README.md) · [升级与旧数据迁移](upgrade.md)

## 数据与配置

软件将只读的**程序目录**与可写的**数据目录**分离：

- **安装模式**（Scoop、Homebrew、一键脚本）：数据保存在 `~/.wechat-channels-downloader/`。
- **便携模式**（手动解压）：数据保存在程序旁的 `data/`。只要程序旁存在 `data/` 就会锁定便携模式；若不可写或为无效链接，程序会报错并停止启动。

数据目录包含：

- `config.json`：配置文件（`version: 1`），保存外观模式（`ui.appearance`）、自定义下载目录（`download.dir`）和日志级别（`logging.level`）。
- `session.json`：元宝登录态（请勿公开分享）。
- `logs/app.log`：运行日志（超过 1 MiB 自动轮换为 `app.log.prev`）。
- `downloads/`：默认下载目录。

### 修改下载目录

先退出程序，用文本编辑器打开数据目录下的 `config.json`，修改 `download.dir`（留空则使用默认 `downloads/`，相对路径基于数据目录解析）：

```json
{
  "version": 1,
  "download": {
    "dir": "D:\\Videos\\Channels"
  }
}
```

## 运行问题排查

| 现象 | 排查方式 |
| --- | --- |
| Windows 报 DLL 加载失败 | 先确认已完整解压，路径不含分号 `;`，且 `_internal/` 未缺失 |
| macOS / Ubuntu 双击没有打开 | macOS 可能提示应用来源或终端控制权限，请先核实下载来源；Ubuntu 可在文件管理器中允许桌面快捷方式启动，或在终端直接运行 |
| 启动提示便携目录不可写或配置错误 | 检查程序旁 `data/` 权限（非符号链接/只读目录）或修复/删除损坏的 `config.json`；程序不会静默回退或覆盖损坏配置 |
| SSH 下浅色或渐变失真 | 检查真彩色声明，见下方 [SSH 颜色失真](#ssh-颜色失真) |
| 终端不显示 Logo 图片 | 不支持图片的终端自动显示文字版，不影响下载；修改字体或屏幕缩放后重启程序 |
| 二维码不完整 | 放大终端窗口，按状态区提示操作 |
| 网络失败但此前已登录 | 优先重试，不删除旧登录态；明确过期时程序会要求重新扫码 |
| 想重新扫码或恢复默认配置 | 关闭程序后，删除数据目录中对应的 `session.json` 或 `config.json` |
| Linux/macOS 强制结束后输入不显示 | 在同一终端输入 `stty sane` 并回车；必要时用 `reset`，回车无效时尝试 `Ctrl+J` |
| 文件保存失败 | 检查下载目录是否可写、磁盘空间是否足够；程序不会静默改存其他位置 |
| HTML 不能播放某种视频 | 使用页面中的文件链接或本地播放器打开视频文件 |

只保留最近一次结果；失败详情可展开查看。重复下载会新建目录，部分失败或正常中断会保留已成功的文件。

### SSH 颜色失真

在 Linux SSH 会话中，如果只有 `TERM=xterm-256color` 而没有 `COLORTERM`，界面会把真彩色降级为 256 色，导致浅色偏灰或渐变出现色块。

在运行程序的同一个 SSH 会话中检查：

```sh
printf 'TERM=%s\nCOLORTERM=%s\n' "$TERM" "$COLORTERM"
```

确认本地终端支持真彩色后（例如 Windows Terminal 直接 SSH），先退出程序，再以真彩色变量启动：

```sh
COLORTERM=truecolor wechat-channels-downloader
```

（便携版使用 `./wechat-channels-downloader`。）真正只支持 256 色的终端请保持自动降级。

## 卸载与清理

- **包管理器**：运行 `scoop uninstall muzijin701/wechat-channels-downloader` 或 `brew uninstall wechat-channels-downloader`。
- **一键脚本**：删除 `%LOCALAPPDATA%\Programs\wechat-channels-downloader`（Windows）或 `~/.local/share/wechat-channels-downloader` 与 `~/.local/bin/wcd`、`~/.local/bin/wechat-channels-downloader`（macOS / Linux）。
- **便携版**：直接删除解压目录。
- **清理个人数据**（可选）：如需删除登录态、配置和默认下载，一并删除 `~/.wechat-channels-downloader/`（注意先备份已下载的视频）。
