# 微信视频号下载

[English](README.en.md) · [下载最新版](https://github.com/muzijin701/wechat-channels-downloader/releases/latest)

下载微信视频号的视频与图文，同时保存正文、作者和发布时间。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/screenshot-dark.png">
  <img src="docs/images/screenshot-light.png" alt="微信视频号下载界面" width="960">
</picture>

## 支持的平台

Windows 11 x64（Windows 11 ARM64 支持 x64 模拟）、macOS 14+（Apple 芯片与 Intel，未签名）、Ubuntu 24.04 x64。

## 安装

### 包管理器（推荐）

Windows（Scoop）：

```powershell
scoop bucket add muzijin701 https://github.com/muzijin701/scoop-bucket
scoop install muzijin701/wechat-channels-downloader
```

macOS / Linux（Homebrew）：

```sh
brew tap muzijin701/tap
brew install wechat-channels-downloader
```

### 手动下载免安装版

在 [Releases](https://github.com/muzijin701/wechat-channels-downloader/releases/latest) 下载对应平台的**发布包**，**完整解压到空文件夹**，保留全部文件。Windows 解压路径不要含分号（;）。

| 平台 | 文件名结尾 | 解压后打开 |
| --- | --- | --- |
| Windows | `windows-x86_64.zip` | `wechat-channels-downloader.exe` |
| macOS Apple 芯片 | `macos-arm64.tar.gz` | `wechat-channels-downloader.app` |
| macOS Intel | `macos-x86_64.tar.gz` | `wechat-channels-downloader.app` |
| Ubuntu | `linux-x86_64.tar.gz` | `wechat-channels-downloader.desktop` |

### 一键脚本（备选）

Windows（PowerShell）：

```powershell
irm https://raw.githubusercontent.com/muzijin701/wechat-channels-downloader/main/install.ps1 | iex
```

macOS / Linux：

```sh
curl -fsSL https://raw.githubusercontent.com/muzijin701/wechat-channels-downloader/main/install.sh | sh
```

## 第一次使用

1. 用包管理器或脚本安装后，在终端运行 `wcd`（或 `wechat-channels-downloader`）；免安装版直接打开上表中的程序。常用查询：`wcd --paths`、`wcd -v`、`wcd -h`；需要隔离数据时可传 `--data-dir <路径>`。
2. 若出现二维码，用微信扫码并在手机上确认腾讯元宝登录。二维码被截断时，放大窗口。
3. 粘贴一条以 `https://weixin.qq.com/sph/` 开头的视频号分享链接，点击「下载」或按 Enter。
4. 点「下载目录」（Ctrl+O），打开结果文件夹中的 `index.html` 查看内容。

## 数据、升级与卸载

- **统一数据目录**：无论通过包管理器、一键脚本、免安装版还是源码运行，配置（`config.json`）、登录态（`session.json`）、日志和默认下载统一保存在 `~/.wechat-channels-downloader/`（可用 `--data-dir <路径>` 为单次运行指定其他目录）。不要公开分享数据目录。
- **升级与旧数据迁移**：升级不覆盖用户数据，旧版 `version: 1` 配置会在首次正常启动时自动升级为 `version: 2`。如果你此前使用旧版便携 `data/` 或 v0.2.0 及更早版本，请按[升级与旧数据迁移](docs/upgrade.md)手动搬迁。
- **卸载软件与清理数据**：卸载默认保留 `~/.wechat-channels-downloader/`；分步卸载与彻底清理个人数据（注意先备份已下载的视频和图片）见[卸载与清理](docs/user-guide.md#卸载与清理)。

## 常见问题

- **扫码或下载失败？** 检查网络后点「重试」。结果显示「部分完成」时，成功的文件已保留。
- **能下载整个账号吗？** 不能，目前一次处理一条分享链接。
- **打不开程序或想改下载位置？** 见[配置与排查](docs/user-guide.md)。仍有问题可[反馈](https://github.com/muzijin701/wechat-channels-downloader/issues)，请勿附登录态、原始链接或私人数据。

[配置与排查](docs/user-guide.md) · [升级与迁移](docs/upgrade.md) · [开发与打包](docs/development.md) · [第三方声明](THIRD-PARTY-NOTICES.md) · [更新日志](CHANGELOG.md) · [许可证](LICENSE)
