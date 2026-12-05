# 微信视频号下载

[English](README.en.md) · [下载最新版](https://github.com/muzijin701/wechat-channels-downloader/releases/latest)

下载微信视频号的视频与图文，同时保存正文、作者和发布时间。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/muzijin701/wechat-channels-downloader/main/docs/images/深色模式使用截图.png">
  <img src="https://raw.githubusercontent.com/muzijin701/wechat-channels-downloader/main/docs/images/浅色模式使用截图.png" alt="微信视频号下载界面" width="960">
</picture>

## 支持的平台

Windows 11 x64、macOS 14+（Apple 芯片与 Intel，未签名）、Ubuntu 24.04 x64。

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

### 手动下载便携包

在 [Releases](https://github.com/muzijin701/wechat-channels-downloader/releases/latest) 下载对应平台的包，**完整解压到空的可写文件夹**，保留所有文件和 `data/`。Windows 解压路径不要含分号（;）。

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

1. 用包管理器或脚本安装后，在终端运行 `wcd`（或 `wechat-channels-downloader`）。便携包直接打开上表中的程序。
2. 若出现二维码，用微信扫码并在手机上确认腾讯元宝登录。二维码被截断时，放大窗口。
3. 粘贴一条以 `https://weixin.qq.com/sph/` 开头的视频号分享链接，点击「下载」或按 Enter。
4. 点「下载目录」（Ctrl+O），打开结果文件夹中的 `index.html` 查看内容。

## 数据与升级

- **安装模式**：配置、登录态、日志和默认下载保存在 `~/.wechat-channels-downloader/`。
- **便携模式**：相同数据保存在程序旁的 `data/` 中；该目录必须可写。不要公开分享数据目录。

安装版升级不覆盖用户数据。便携版升级先备份 `data/`，再解压新版。恢复备份或查找旧数据，见[升级与迁移指南](docs/upgrade.md)。卸载方式见[配置与排查](docs/user-guide.md#卸载与清理)。

## 常见问题

- **扫码或下载失败？** 检查网络后点「重试」。结果显示「部分完成」时，成功的文件已保留。
- **能下载整个账号吗？** 不能，目前一次处理一条分享链接。
- **打不开程序或想改下载位置？** 见[配置与排查](docs/user-guide.md)。仍有问题可[反馈](https://github.com/muzijin701/wechat-channels-downloader/issues)，请勿附登录态、原始链接或私人数据。

[配置与排查](docs/user-guide.md) · [升级与迁移](docs/upgrade.md) · [开发与打包](docs/development.md) · [第三方声明](THIRD_PARTY_NOTICES.md)
