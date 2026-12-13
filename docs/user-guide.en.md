# User Guide: Configuration & Troubleshooting

[简体中文](user-guide.md) · [Back to home](../README.en.md) · [Upgrades and migration](upgrade.en.md)

## Command-line options

| Option | Purpose |
| --- | --- |
| `-h` / `--help` | Print usage and options, then exit |
| `-v` / `--version` | Print app name and version, then exit |
| `--paths` | Print **Program Directory**, **Data Directory**, config file, log file, and **Download Directory**, then exit |
| `--data-dir <path>` | Override the **Data Directory** for this run (combinable with normal launch or `--paths`) |

Help, version, and `--paths` are strictly read-only: they never start the UI or browser, never create directories, configs, logs, or lock files, never upgrade configs, and never change permissions.

## Data and configuration

The app separates the read-only **Program Directory** from the writable **Data Directory**. All installation channels and standalone archives default to `~/.wechat-channels-downloader/` (creating `data/` beside the executable no longer has any effect). Use `--data-dir <path>` to pick a different directory for a run (relative paths resolve from the invoking working directory; symlinks and Windows reparse points are rejected, and invalid/unwritable targets fail closed without falling back).

Inside the **Data Directory**:

- `config.json`: settings (`version: 2`; valid legacy `version: 1` files upgrade automatically in place on first normal launch) for theme (`ui.appearance`), custom download folder (`download.dir`), and log level (`logging.level`).
- `session.json`: Yuanbao sign-in state (do not share publicly).
- `app.lock`: per-Data-Directory OS lock file (one running instance per Data Directory; different `--data-dir` folders do not block each other).
- `logs/app.log`: diagnostic log (rotates atomically to `app.log.prev` at 1 MiB).
- `downloads/`: default **Download Directory**.

Permissions: On macOS/Linux, app-owned data and log directories use `0700` and sensitive files use `0600`; normal startup tightens overly broad existing sensitive files without following symlinks or touching `downloads/`. On Windows, default isolation relies on your user profile folder; if `--data-dir` points outside your home directory, startup prints a permission reminder.

### Change the download folder

Quit the app, open `config.json` in your Data Directory, and set `download.dir` (leave empty for the default `downloads/` folder; relative paths resolve from the active **Data Directory**):

```json
{
  "version": 2,
  "download": {
    "dir": "D:\\Videos\\Channels"
  }
}
```

## Troubleshooting

| Symptom | What to do |
| --- | --- |
| Windows reports DLL load failure | Extract the entire archive into an empty folder without semicolons (`;`) in the path, and keep `_internal/` intact |
| Double-clicking does not open on macOS / Ubuntu | On macOS, check Gatekeeper / terminal permissions; on Ubuntu, allow launching the `.desktop` shortcut or run it from a terminal |
| Startup says another instance is already running | Only one instance can use the same **Data Directory** at a time; switch to the running window or pass a different `--data-dir <path>` |
| Startup says data directory is unwritable or config is invalid | Check directory permissions (no symlinks or Windows reparse points), or fix `config.json` using the reported path and line/column or key name; you can also rename `config.json` as a backup and restart to regenerate defaults without deleting the whole data folder |
| Config version is newer than supported | Upgrade `wechat-channels-downloader` to a newer release; the existing file is left untouched |
| Download drive disconnected or folder unwritable | The app still starts normally and blocks only downloads or `Ctrl+O` with the exact path; retry without restarting once the drive or permissions recover |
| Washed-out light colors or blocky gradient over SSH | Check truecolor environment variables; see [SSH color distortion](#ssh-color-distortion) below |
| Terminal does not show the logo image | Unsupported terminals fall back to a text banner automatically; restart after changing font size or display scaling |
| QR code is cut off | Enlarge the terminal window and follow the status prompt |
| Network error after signing in earlier | Click Retry first without deleting your session; the app prompts for a new QR scan only when the session expires |
| Want to scan a new QR code or reset settings | Quit the app and delete `session.json` or `config.json` in the data directory |
| Terminal stops echoing input after force-kill on Linux/macOS | Run `stty sane` (or `reset`) in the same terminal; press `Ctrl+J` if Enter does not respond |
| HTML viewer cannot play a video | Open the video file link from the page or use a local media player |

Only the latest run result is shown; expand details if a run fails. Re-downloading creates a new subfolder, and partial/interrupted runs keep completed files.

### SSH color distortion

In a Linux SSH session with `TERM=xterm-256color` and no `COLORTERM`, the UI downgrades truecolor to 256 colors, making light backgrounds look gray or gradients look blocky.

Check the active SSH session:

```sh
printf 'TERM=%s\nCOLORTERM=%s\n' "$TERM" "$COLORTERM"
```

If your local terminal supports truecolor (for example, Windows Terminal over SSH), quit the app and relaunch with:

```sh
COLORTERM=truecolor wechat-channels-downloader
```

(Use `./wechat-channels-downloader` for standalone copies.) Leave auto-downgrade as-is on terminals that only support 256 colors.

## Uninstall and cleanup

- **Package managers**: Run `scoop uninstall muzijin701/wechat-channels-downloader` or `brew uninstall wechat-channels-downloader`.
- **One-line scripts**: Delete `%LOCALAPPDATA%\Programs\wechat-channels-downloader` (Windows) or `~/.local/share/wechat-channels-downloader` plus `~/.local/bin/wcd` and `~/.local/bin/wechat-channels-downloader` (macOS / Linux).
- **Standalone copy**: Delete the extracted folder.
- **Remove personal data** (optional): Uninstalling keeps `~/.wechat-channels-downloader/` by default. Back up downloaded videos and images first, then delete `~/.wechat-channels-downloader/` (and any custom `--data-dir` folders) if you want to remove all local data.
