# WeChat Channels Downloader

[简体中文](README.md) · [Download the latest version](https://github.com/muzijin701/wechat-channels-downloader/releases/latest)

**Download videos and image posts from WeChat Channels.**

Scan with WeChat when prompted, paste a Channels share link, and click Download. The app's interface is in Chinese.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/muzijin701/wechat-channels-downloader/main/docs/images/深色模式使用截图.png">
  <img src="https://raw.githubusercontent.com/muzijin701/wechat-channels-downloader/main/docs/images/浅色模式使用截图.png" alt="WeChat Channels Downloader: paste a share link to download, with light and dark appearances" width="960">
</picture>

## What you can download

- Download videos, post images, and available attachments such as covers and background music.
- Keep the text, author, and publication time, with an offline viewing page for each post.

## 1. Install and open

### Package Managers (Recommended, Installed Mode)

- **Windows (Scoop)**:
  ```powershell
  scoop bucket add muzijin701 https://github.com/muzijin701/scoop-bucket
  scoop install muzijin701/wechat-channels-downloader
  ```
- **macOS / Linux (Homebrew)**:
  ```sh
  brew tap muzijin701/tap
  brew install wechat-channels-downloader
  ```

### One-Line Install Scripts (Installed Mode)

- **Windows (PowerShell)**:
  ```powershell
  irm https://raw.githubusercontent.com/muzijin701/wechat-channels-downloader/main/install.ps1 | iex
  ```
- **macOS / Linux**:
  ```sh
  curl -fsSL https://raw.githubusercontent.com/muzijin701/wechat-channels-downloader/main/install.sh | sh
  ```

After installation, launch from your terminal using `wechat-channels-downloader` or the short command alias **`wcd`**. Installed mode separates the program directory from `~/.wechat-channels-downloader`, keeping your configuration, sign-in session, logs, and default downloads intact across upgrades.

### Manual Portable Download (Portable Mode)

Visit the [Releases page](https://github.com/muzijin701/wechat-channels-downloader/releases/latest) and choose the archive for your computer (flat archive layout with an empty `data/` folder):

| Computer | Filename ending | Open after extraction |
| --- | --- | --- |
| Windows 11, 64-bit | `windows-x86_64.zip` | `wechat-channels-downloader.exe` |
| Mac, Apple Silicon | `macos-arm64.tar.gz` | `wechat-channels-downloader.app` |
| Mac, Intel | `macos-x86_64.tar.gz` | `wechat-channels-downloader.app` |
| Ubuntu 24.04, 64-bit | `linux-x86_64.tar.gz` | `wechat-channels-downloader.desktop` |

Mac requires macOS 14 or later. Check About This Mac to identify your chip. See the [development guide](docs/development.md#验证范围与平台边界) (Chinese) for supported targets and verification scope.

**Extract into a dedicated empty folder before opening the app.** Keep all extracted files and the `data/` folder together; do not move just the EXE or `.app`. On Windows, avoid semicolons (`;`) in the extraction path. When `data/` exists next to the program, Portable Mode is locked and requires a writable directory.

The app opens a clickable terminal interface. On macOS, first launch may show an app-source or Terminal-control permission prompt. The app is currently unsigned and not notarized, so confirm the download source first. Ubuntu may require allowing the desktop launcher to run. For missing system libraries, see the [development and troubleshooting guide](docs/development.md).

## 2. Scan, paste, and download

1. Open the app and wait for the environment check (“环境检测中”) to finish.
2. If a QR code appears, scan it with WeChat and confirm on your phone. This signs you in to Tencent Yuanbao; follow the on-screen prompts. A valid saved session skips this step.
3. Copy one WeChat Channels share link beginning with `https://weixin.qq.com/sph/` and paste it into the input field.
4. Click **下载** (Download), or press **Enter** in the input field. Wait for the result.

Enlarge the window if the QR code is cut off. The top-right **外观** (Appearance) selector offers system, light, and dark modes and saves your choice to `config.json`.

## 3. View your downloads and configuration

Click **下载目录** (or press **Ctrl+O**) to open the active downloads folder. By default, downloads are stored under `<Data Directory>/downloads/`:
- **Portable Mode**: `<extracted-folder>/data/downloads/`
- **Installed Mode**: `~/.wechat-channels-downloader/downloads/`

Each post has its own folder. Downloading again creates a new folder without replacing previous files. Open the videos and images directly, or open **`index.html`** in the same folder to view them alongside the text, author, and publication time.

To customize the download directory or log level, close the app and edit `<Data Directory>/config.json` (auto-created on first run):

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

- Leaving `download.dir` empty uses `<Data Directory>/downloads/`. Both `~` paths and relative paths (resolved relative to `<Data Directory>`) are supported.
- Rotating diagnostic logs are written to `<Data Directory>/logs/app.log` (single `.prev` backup at 1 MiB) and never record cookies, page bodies, or raw URLs.

If the result is **部分完成** (Partially complete), expand the failure details. Successful files have been kept, and you can retry later. If a video will not play on the viewing page, try opening the file in a video player on your computer.

## Common questions

**Where are my v0.2.0 session and downloads after upgrading?** The new layout separates program files from user data without automatic migration. Installed-mode users can manually move `data/session.json` and `downloads/` from their old install folder into `~/.wechat-channels-downloader/`; portable users can move `downloads/` into `data/downloads/` (or set `download.dir` in `config.json`). Existing Scoop data remains in `$env:SCOOP\persist\wechat-channels-downloader\data` and `$env:SCOOP\persist\wechat-channels-downloader\downloads`; existing Homebrew data remains in `$(brew --prefix)/var/wechat-channels-downloader/data` and `$(brew --prefix)/var/wechat-channels-downloader/downloads`. Copy it manually if needed; it is not automatically deleted or migrated.

**Can I download an entire account?** The app downloads one share link at a time. The results show which content was available to download.

**What if sign-in or downloading fails?** Check your connection and click **重试** (Retry). If it still fails, [open an issue](https://github.com/muzijin701/wechat-channels-downloader/issues) with your system version and an error description that does not contain private information.

**Why is there no logo image in my terminal?** Image support varies between terminals. A compact text header appears when images are unavailable; downloading still works. Restart the app after changing the terminal font size or display scaling while it is running.

**Why do light colors or the gradient divider look degraded over SSH?** The SSH session may not advertise truecolor support, causing colors to fall back to 256-color palettes with visible banding. If your local terminal supports truecolor, such as Windows Terminal, quit with **Ctrl+Q**, then launch with truecolor enabled:

```sh
COLORTERM=truecolor wechat-channels-downloader
```

This applies only to this launch. See [SSH color troubleshooting](docs/development.md#ssh-颜色失真) (Chinese) for details.

**Where is my sign-in information?** `session.json` inside your Data Directory (`data/` beside the program in Portable Mode, or `~/.wechat-channels-downloader` in Installed Mode) stores your session, while `config.json` stores appearance and download settings. On Mac portable bundles, `data/` sits outside `.app`. Do not publish your Data Directory; original archive metadata in downloads may also contain temporary links. To sign in again, close the app and delete `session.json`.

## Keyboard shortcuts

| Action | Shortcut |
| --- | --- |
| Download | Enter in the input field |
| Retry | Ctrl+R |
| Open downloads | Ctrl+O |
| Quit | Ctrl+Q |

## More information

[Run from source and develop](docs/development.md) (Chinese) · [Glossary](GLOSSARY.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)
