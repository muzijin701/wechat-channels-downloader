# 使用指南：配置与运行排查

[English](user-guide.en.md) · [返回首页](../README.md) · [升级与旧数据迁移](upgrade.md)

## 命令行选项

| 选项 | 作用 |
| --- | --- |
| `-h` / `--help` | 显示使用方法和可用选项后退出 |
| `-v` / `--version` | 显示软件名称和版本号后退出 |
| `--paths` | 显示**程序目录**、**数据目录**、配置文件、运行日志和**下载目录**后退出 |
| `--data-dir <路径>` | 本次运行使用指定的**数据目录**，可与正常启动或 `--paths` 组合 |

帮助、版本和 `--paths` 属于只读查询：不会启动界面或浏览器，不创建目录、配置、日志或锁文件，不升级配置，也不修改权限。

## 数据与配置

软件将只读的**程序目录**与可写的**数据目录**分离。所有安装方式与免安装版默认均使用 `~/.wechat-channels-downloader/`（程序旁手动创建 `data/` 不再生效）；可通过 `--data-dir <路径>` 临时切换目录（相对路径基于发出命令时的工作目录；拒绝符号链接与 Windows 重解析点，不可写或无效时直接退出不回退）。

数据目录包含：

- `config.json`：配置文件（`version: 2`，旧版 `version: 1` 会在首次正常启动时自动原地升级），保存外观模式（`ui.appearance`）、自定义下载目录（`download.dir`）和日志级别（`logging.level`）。
- `session.json`：元宝登录态（请勿公开分享）。
- `app.lock`：单实例锁文件（每个**数据目录**同时仅允许运行一个实例；不同 `--data-dir` 互不阻塞）。
- `logs/app.log`：运行日志（超过 1 MiB 自动轮换为 `app.log.prev`）。
- `downloads/`：默认**下载目录**。

权限说明：macOS / Linux 创建数据与日志目录使用 `0700`、敏感文件使用 `0600`，正常启动时会收紧已有敏感文件的过宽权限（不跟随链接、不递归修改 `downloads/`）。Windows 默认依靠用户主目录隔离；使用 `--data-dir` 指向主目录之外时，启动时会提醒你自查目录权限。

### 修改下载目录

先退出程序，用文本编辑器打开数据目录下的 `config.json`，修改 `download.dir`（留空则使用默认 `downloads/`，相对路径基于当前**数据目录**解析）：

```json
{
  "version": 2,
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
| 启动提示已有运行中的实例 | 同一**数据目录**仅允许运行一个实例，请切换到已打开的窗口，或用 `--data-dir <路径>` 指定其他目录 |
| 启动提示数据目录不可写或配置错误 | 检查目录权限（非符号链接/Windows 重解析点）或按错误中的路径、行列/键名修复 `config.json`；也可先改名备份 `config.json` 后重启生成默认配置，无需删除整个数据目录 |
| 配置文件版本过高 | 若 `config.json` 来自更新版本软件，请升级后再运行；程序不会覆盖原文件 |
| 磁盘未连接或下载目录不可写 | 程序仍可正常启动，下载或按 `Ctrl+O` 时会提示具体路径；恢复磁盘连接或权限后无需重启即可直接重试 |
| SSH 下浅色或渐变失真 | 检查真彩色声明，见下方 [SSH 颜色失真](#ssh-颜色失真) |
| 终端不显示 Logo 图片 | 不支持图片的终端自动显示文字版，不影响下载；修改字体或屏幕缩放后重启程序 |
| 二维码不完整 | 放大终端窗口，按状态区提示操作 |
| 网络失败但此前已登录 | 优先重试，不删除旧登录态；明确过期时程序会要求重新扫码 |
| 想重新扫码或恢复默认配置 | 关闭程序后，删除数据目录中对应的 `session.json` 或 `config.json` |
| Linux/macOS 强制结束后输入不显示 | 在同一终端输入 `stty sane` 并回车；必要时用 `reset`，回车无效时尝试 `Ctrl+J` |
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

（免安装版使用 `./wechat-channels-downloader`。）真正只支持 256 色的终端请保持自动降级。

## 卸载与清理

- **包管理器**：运行 `scoop uninstall muzijin701/wechat-channels-downloader` 或 `brew uninstall wechat-channels-downloader`。
- **一键脚本**：删除 `%LOCALAPPDATA%\Programs\wechat-channels-downloader`（Windows）或 `~/.local/share/wechat-channels-downloader` 与 `~/.local/bin/wcd`、`~/.local/bin/wechat-channels-downloader`（macOS / Linux）。
- **免安装版**：直接删除解压目录。
- **清理个人数据**（可选）：卸载默认保留 `~/.wechat-channels-downloader/`。如需删除配置、登录态、日志与默认下载，请先备份已下载的视频和图片，再删除该目录（以及曾通过 `--data-dir` 创建的目录）。
