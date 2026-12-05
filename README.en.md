# WeChat Channels Downloader

[简体中文](README.md) · [Download the latest version](https://github.com/muzijin701/wechat-channels-downloader/releases/latest)

Download WeChat Channels videos and image posts along with their text, author, and publish time.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/muzijin701/wechat-channels-downloader/main/docs/images/深色模式使用截图.png">
  <img src="https://raw.githubusercontent.com/muzijin701/wechat-channels-downloader/main/docs/images/浅色模式使用截图.png" alt="WeChat Channels Downloader interface" width="960">
</picture>

## Supported platforms

Windows 11 x64, macOS 14+ (Apple Silicon and Intel, unsigned), and Ubuntu 24.04 x64.

## Install

### Package managers (recommended)

Windows (Scoop):

```powershell
scoop bucket add muzijin701 https://github.com/muzijin701/scoop-bucket
scoop install muzijin701/wechat-channels-downloader
```

macOS / Linux (Homebrew):

```sh
brew tap muzijin701/tap
brew install wechat-channels-downloader
```

### Manual portable download

Download the right archive from [Releases](https://github.com/muzijin701/wechat-channels-downloader/releases/latest). **Extract everything into an empty, writable folder**, keeping all files and `data/` together. Avoid semicolons (;) in Windows extraction paths.

| Platform | Filename ending | Open after extraction |
| --- | --- | --- |
| Windows | `windows-x86_64.zip` | `wechat-channels-downloader.exe` |
| macOS Apple Silicon | `macos-arm64.tar.gz` | `wechat-channels-downloader.app` |
| macOS Intel | `macos-x86_64.tar.gz` | `wechat-channels-downloader.app` |
| Ubuntu | `linux-x86_64.tar.gz` | `wechat-channels-downloader.desktop` |

### One-line installers (alternative)

Windows (PowerShell):

```powershell
irm https://raw.githubusercontent.com/muzijin701/wechat-channels-downloader/main/install.ps1 | iex
```

macOS / Linux:

```sh
curl -fsSL https://raw.githubusercontent.com/muzijin701/wechat-channels-downloader/main/install.sh | sh
```

## First use

1. If you used a package manager or script, run `wcd` (or `wechat-channels-downloader`) in a terminal. For a portable package, open the program listed above.
2. If prompted, scan the QR code with WeChat and confirm the Tencent Yuanbao sign-in on your phone. Enlarge the terminal if the code is cut off.
3. Paste one WeChat Channels share link starting with `https://weixin.qq.com/sph/`, then click **下载** (Download) or press Enter.
4. Click **下载目录** (Downloads), or press Ctrl+O, and open `index.html` in the result folder.

## Data and upgrades

- **Installed mode**: Settings, sign-in, logs, and default downloads are stored in `~/.wechat-channels-downloader/`.
- **Portable mode**: The same data is stored in the writable `data/` folder beside the program. Do not share your data folder publicly.

Installed upgrades leave user data intact. For portable upgrades, back up `data/` before extracting the new version. See the [upgrade guide](docs/upgrade.en.md) to restore your backup or find older data, and [uninstall and cleanup](docs/user-guide.en.md#uninstall-and-cleanup) for removal steps.

## FAQ

- **Sign-in or download fails?** Check your connection and click **重试** (Retry). On a partial result, successful files are kept.
- **Can I download an entire account?** No. The app processes one share link at a time.
- **Can't start the app or want to change where downloads go?** See [configuration and troubleshooting](docs/user-guide.en.md). If you [report a problem](https://github.com/muzijin701/wechat-channels-downloader/issues), leave out session files, original links, and private data.

[User guide and troubleshooting](docs/user-guide.en.md) · [Upgrades and migration](docs/upgrade.en.md) · [Development and packaging](docs/development.md) (Chinese) · [Third-party notices](THIRD_PARTY_NOTICES.md)
