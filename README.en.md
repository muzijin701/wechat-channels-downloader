# WeChat Channels Downloader

[简体中文](README.md) · [Download the latest version](https://github.com/muzijin701/wechat-channels-downloader/releases/latest)

Download WeChat Channels videos and image posts along with their text, author, and publish time.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/screenshot-dark.png">
  <img src="docs/images/screenshot-light.png" alt="WeChat Channels Downloader interface" width="960">
</picture>

## Supported platforms

Windows 11 x64 (Windows 11 ARM64 via x64 emulation), macOS 14+ (Apple Silicon and Intel, unsigned), and Ubuntu 24.04 x64.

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

### Manual standalone download

Download the right **Release Archive** from [Releases](https://github.com/muzijin701/wechat-channels-downloader/releases/latest). **Extract everything into an empty folder**, keeping all files together. Avoid semicolons (;) in Windows extraction paths.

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

1. If you used a package manager or script, run `wcd` (or `wechat-channels-downloader`) in a terminal; for a standalone download, open the program listed above. Useful queries: `wcd --paths`, `wcd -v`, `wcd -h`; pass `--data-dir <path>` to use a separate data directory for one run.
2. If prompted, scan the QR code with WeChat and confirm the Tencent Yuanbao sign-in on your phone. Enlarge the terminal if the code is cut off.
3. Paste one WeChat Channels share link starting with `https://weixin.qq.com/sph/`, then click **下载** (Download) or press Enter.
4. Click **下载目录** (Downloads), or press Ctrl+O, and open `index.html` in the result folder.

## Data, upgrades, and uninstall

- **Single user Data Directory**: Package managers, one-line installers, standalone archives, and source runs all store config (`config.json`), sign-in state (`session.json`), logs, and default downloads in `~/.wechat-channels-downloader/` (override for one run with `--data-dir <path>`). Do not share your data folder publicly.
- **Upgrades and legacy migration**: Upgrades leave user data intact, and legacy `version: 1` configs upgrade automatically in place to `version: 2` on first normal launch. If you previously used a portable `data/` folder or v0.2.0 and earlier, follow the [upgrade guide](docs/upgrade.en.md).
- **Uninstall vs. data cleanup**: Uninstalling keeps `~/.wechat-channels-downloader/` by default. See [uninstall and cleanup](docs/user-guide.en.md#uninstall-and-cleanup) for both steps (back up downloaded videos and images before removing the data folder).

## FAQ

- **Sign-in or download fails?** Check your connection and click **重试** (Retry). On a partial result, successful files are kept.
- **Can I download an entire account?** No. The app processes one share link at a time.
- **Can't start the app or want to change where downloads go?** See [configuration and troubleshooting](docs/user-guide.en.md). If you [report a problem](https://github.com/muzijin701/wechat-channels-downloader/issues), leave out session files, original links, and private data.

[User guide and troubleshooting](docs/user-guide.en.md) · [Upgrades and migration](docs/upgrade.en.md) · [Development and packaging](docs/development.en.md) · [Third-party notices](THIRD-PARTY-NOTICES.en.md) · [Changelog](CHANGELOG.en.md) · [License](LICENSE)
