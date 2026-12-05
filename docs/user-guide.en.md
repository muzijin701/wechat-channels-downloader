# User Guide: Configuration & Troubleshooting

[简体中文](user-guide.md) · [Back to home](../README.en.md) · [Upgrades and migration](upgrade.en.md)

## Data and configuration

The app separates the read-only **program directory** from the writable **data directory**:

- **Installed mode** (Scoop, Homebrew, one-line script): stores data in `~/.wechat-channels-downloader/`.
- **Portable mode** (manual archive): stores data in `data/` next to the program. If `data/` exists next to the program, portable mode is locked; if it is not writable or is an invalid link, startup stops with an error.

Inside the data directory:

- `config.json`: settings (`version: 1`) for theme (`ui.appearance`), custom download folder (`download.dir`), and log level (`logging.level`).
- `session.json`: Yuanbao sign-in state (do not share publicly).
- `logs/app.log`: diagnostic log (rotates to `app.log.prev` at 1 MiB).
- `downloads/`: default download folder.

### Change the download folder

Quit the app, open `config.json` in your data directory, and set `download.dir` (leave empty for the default `downloads/` folder; relative paths resolve from the data directory):

```json
{
  "version": 1,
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
| Startup says portable folder is unwritable or config is invalid | Check write permissions on `data/` (not a symlink or read-only folder), or fix/delete a corrupted `config.json` |
| Washed-out light colors or blocky gradient over SSH | Check truecolor environment variables; see [SSH color distortion](#ssh-color-distortion) below |
| Terminal does not show the logo image | Unsupported terminals fall back to a text banner automatically; restart after changing font size or display scaling |
| QR code is cut off | Enlarge the terminal window and follow the status prompt |
| Network error after signing in earlier | Click Retry first without deleting your session; the app prompts for a new QR scan only when the session expires |
| Want to scan a new QR code or reset settings | Quit the app and delete `session.json` or `config.json` in the data directory |
| Terminal stops echoing input after force-kill on Linux/macOS | Run `stty sane` (or `reset`) in the same terminal; press `Ctrl+J` if Enter does not respond |
| File save fails | Check write permissions and free disk space in your download folder |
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

(Use `./wechat-channels-downloader` for portable copies.) Leave auto-downgrade as-is on terminals that only support 256 colors.

## Uninstall and cleanup

- **Package managers**: Run `scoop uninstall muzijin701/wechat-channels-downloader` or `brew uninstall wechat-channels-downloader`.
- **One-line scripts**: Delete `%LOCALAPPDATA%\Programs\wechat-channels-downloader` (Windows) or `~/.local/share/wechat-channels-downloader` plus `~/.local/bin/wcd` and `~/.local/bin/wechat-channels-downloader` (macOS / Linux).
- **Portable copy**: Delete the extracted folder.
- **Remove personal data** (optional): Delete `~/.wechat-channels-downloader/` if you also want to clear sign-in state, settings, and default downloads (back up your videos first).
