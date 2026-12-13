# Upgrades and data migration

[简体中文](upgrade.md) · [Back to home](../README.en.md) · [Configuration and troubleshooting](user-guide.en.md)

Starting with `v0.3.0`, all installation channels and standalone archives store data in `~/.wechat-channels-downloader/`, and legacy portable `data/` mode beside the executable has been removed. The app never scans, moves, or deletes legacy folders automatically.

## Users already on `~/.wechat-channels-downloader/`

Upgrade through your existing channel or unpack the new archive directly—no folder move is needed. On first normal launch, a valid legacy `version: 1` `config.json` upgrades automatically in place to `version: 2` without leaving a backup file.

## Legacy portable `data/` or v0.2.0 and earlier: find the old folders

| Previous setup | Old data location |
| --- | --- |
| v0.2.1 portable archive | `data/` inside the old program folder (containing `config.json`, `session.json`, `downloads/`) |
| v0.2.0 or earlier Scoop (default per-user install) | `data/` and `downloads/` under `%USERPROFILE%\scoop\persist\wechat-channels-downloader\` |
| v0.2.0 or earlier Scoop (custom or global install) | `data/` and `downloads/` under `persist/wechat-channels-downloader/` inside the corresponding Scoop root |
| v0.2.0 or earlier Homebrew | `data/` and `downloads/` under `$(brew --prefix)/var/wechat-channels-downloader/` |
| v0.2.0 or earlier one-line installer or manual extraction | `data/` and `downloads/` in the old program folder (or the custom download folder recorded in old settings) |

## Manual migration steps

1. Quit the app and back up the old data folder. If `~/.wechat-channels-downloader/` already contains files, back it up separately as well. Keep backups private.
2. **Copy** the files you want to keep into `~/.wechat-channels-downloader/`:
   - `session.json`: keeps your sign-in state (skip if the new directory already has a working session; scan again if expired).
   - `config.json` (from v0.2.1 portable): upgrades automatically in place to `version: 2` on first normal launch. If `download.dir` used a relative path, note that it resolves from `~/.wechat-channels-downloader/`.
   - Downloaded archives: copy them into `~/.wechat-channels-downloader/downloads/` (skipping or renaming collisions), or leave them in place and point `download.dir` at their full path in [configuration](user-guide.en.md#change-the-download-folder).
3. Run the new release (you can check paths first with `wcd --paths`), verify everything opens properly, and only then decide whether to remove the old program folder and backups.
