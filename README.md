# 微信视频号下载

[English](README.en.md) · [下载最新版](https://github.com/muzijin701/wechat-channels-downloader/releases/latest)

**下载微信视频号的视频和图文。**

按提示扫码登录，粘贴视频号分享链接，点击下载。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/muzijin701/wechat-channels-downloader/main/docs/images/深色模式使用截图.png">
  <img src="https://raw.githubusercontent.com/muzijin701/wechat-channels-downloader/main/docs/images/浅色模式使用截图.png" alt="微信视频号下载：粘贴分享链接即可下载，支持浅色和深色外观" width="960">
</picture>

## 能做什么

- 下载视频、图文图片，以及可取得的封面、背景音乐等附件。
- 保留正文、作者和发布时间，并生成离线浏览页面。

## 1. 安装并打开

### 包管理器（推荐，安装模式）

- **Windows (Scoop)**：
  ```powershell
  scoop bucket add muzijin701 https://github.com/muzijin701/scoop-bucket
  scoop install muzijin701/wechat-channels-downloader
  ```
- **macOS / Linux (Homebrew)**：
  ```sh
  brew tap muzijin701/tap
  brew install wechat-channels-downloader
  ```

### 一键安装脚本（安装模式）

- **Windows (PowerShell)**：
  ```powershell
  irm https://raw.githubusercontent.com/muzijin701/wechat-channels-downloader/main/install.ps1 | iex
  ```
- **macOS / Linux**：
  ```sh
  curl -fsSL https://raw.githubusercontent.com/muzijin701/wechat-channels-downloader/main/install.sh | sh
  ```

安装后可在终端直接输入 `wechat-channels-downloader` 或短命令别名 **`wcd`** 启动；程序目录与数据目录分离，用户配置、登录态、日志与默认下载保存在 `~/.wechat-channels-downloader`，升级不会覆盖个人数据。

### 手动下载便携包（便携模式）

到 [Releases 下载页面](https://github.com/muzijin701/wechat-channels-downloader/releases/latest)，选择适合自己电脑的文件（压缩包根目录平铺，附带空 `data/` 目录）：

| 电脑 | 下载文件名的结尾 | 解压后打开 |
| --- | --- | --- |
| Windows 11，64 位 | `windows-x86_64.zip` | `wechat-channels-downloader.exe` |
| Mac，Apple 芯片 | `macos-arm64.tar.gz` | `wechat-channels-downloader.app` |
| Mac，Intel 芯片 | `macos-x86_64.tar.gz` | `wechat-channels-downloader.app` |
| Ubuntu 24.04，64 位 | `linux-x86_64.tar.gz` | `wechat-channels-downloader.desktop` |

Mac 需要 macOS 14 或更新版本；可在“关于本机”查看芯片类型。各平台的验证边界见[开发与排查指南](docs/development.md#验证范围与平台边界)。

**先新建空文件夹完整解压，再打开程序。** 保留解压后的所有文件和 `data/` 目录，不能只拿走一个 EXE 或 `.app`。Windows 解压路径请避开分号 `;`。便携包内存在 `data/` 即锁定便携模式，所在目录必须可写。

程序打开的是可点击的终端界面。macOS 首次打开可能出现来源或终端控制权限提示；目前应用未签名、公证，请先确认下载来源。Ubuntu 桌面可能需要先允许启动；缺少系统运行库时请查看[开发与排查指南](docs/development.md)。

## 2. 扫码、粘贴、下载

1. 打开程序，等待“环境检测中”结束。
2. 如果出现二维码，用微信扫码并在手机上确认。扫码用于腾讯元宝登录，请按界面提示操作；已有有效登录信息时会跳过这一步。
3. 复制一条以 `https://weixin.qq.com/sph/` 开头的视频号分享链接，粘贴到输入框。
4. 点击“下载”，或在输入框按 **Enter**。等待界面显示下载结果。

二维码显示不全时，把窗口放大。右上角“外观”可以选择跟随系统、浅色或深色，选择会自动保存到 `config.json`。

## 3. 查看下载结果与配置

点击“下载目录”（或按 **Ctrl+O**）打开当前下载目录。默认位置在**数据目录**下的 `downloads/`：
- **便携模式**：`<解压目录>/data/downloads/`
- **安装模式**：`~/.wechat-channels-downloader/downloads/`

每条内容单独放在一个文件夹中，重复下载会新建文件夹，不覆盖旧文件。视频和图片可以直接打开；打开同一文件夹中的 **`index.html`**，可一起查看正文、作者、发布时间和下载的内容。

如需自定义下载目录或日志级别，关闭程序后编辑数据目录内的 `config.json`（首次启动自动生成）：

```json
{
  "version": 1,
  "ui": {
    "appearance": "system"
  },
  "download": {
    "dir": ""
  },
  "logging": {
    "level": "info"
  }
}
```

- `download.dir` 留空使用默认 `downloads/`，支持 `~` 或自定义路径（相对路径基于当前数据目录解析）。
- 运行日志保存在 `<数据目录>/logs/app.log`（超过 1 MiB 自动轮转为单份 `app.log.prev`），不含登录态或原始链接。

显示“部分完成”时，请展开失败详情：成功的文件已经保留，可以稍后重试。视频在浏览页面中无法播放时，试试用电脑上的视频播放器打开视频文件。

## 常见问题

**从 v0.2.0 升级后旧登录态或下载在哪里？** 新版采用程序与数据分离布局，不自动迁移旧路径。安装模式用户可将旧安装目录中的 `data/session.json` 和 `downloads/` 手动移至 `~/.wechat-channels-downloader/`；便携模式用户可将旧 `downloads/` 移入 `data/downloads/`（或通过 `config.json` 的 `download.dir` 指向原目录）。旧版 Scoop 数据仍保留在 `$env:SCOOP\persist\wechat-channels-downloader\data` 和 `$env:SCOOP\persist\wechat-channels-downloader\downloads`；旧版 Homebrew 数据仍保留在 `$(brew --prefix)/var/wechat-channels-downloader/data` 和 `$(brew --prefix)/var/wechat-channels-downloader/downloads`。需要沿用时请手动复制，不会自动删除或迁移。

**能一次下载整个账号吗？** 目前一次下载一条分享链接，具体可下载的内容以结果为准。

**扫码或下载失败怎么办？** 先检查网络，再点击“重试”。如果仍然失败，到 [Issues 反馈](https://github.com/muzijin701/wechat-channels-downloader/issues)，附上系统版本和不含隐私的错误说明。

**为什么有些终端没有 Logo 图片？** 图片显示取决于终端能力；不支持时会显示简洁文字版，下载功能照常使用。运行中修改终端字号或屏幕缩放后，请重启程序。

**通过 SSH 运行时，为什么浅色或渐变颜色失真？** 可能是 SSH 会话没有声明支持真彩色，导致颜色被降级为 256 色并出现渐变分块。若本地使用 Windows Terminal 等支持真彩色的终端，先按 **Ctrl+Q** 退出，再以真彩色变量启动：

```sh
COLORTERM=truecolor wechat-channels-downloader
```

这只对本次启动生效，更多排查见[SSH 颜色说明](docs/development.md#ssh-颜色失真)。

**登录信息放在哪里？** 数据目录中的 `session.json` 保存登录态，`config.json` 保存外观与下载配置（便携模式位于程序旁 `data/`，安装模式位于 `~/.wechat-channels-downloader`）。请勿公开分享数据目录，下载目录中的原始信息也可能含临时访问链接。需要重新扫码时，先关闭程序，再删除 `session.json`。

## 常用快捷键

| 操作 | 快捷键 |
| --- | --- |
| 开始下载 | 输入框内 Enter |
| 重试 | Ctrl+R |
| 打开下载目录 | Ctrl+O |
| 退出 | Ctrl+Q |

## 更多信息

[源码运行与开发](docs/development.md) · [词汇表](GLOSSARY.md) · [第三方声明](THIRD_PARTY_NOTICES.md)
