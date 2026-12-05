# Upgrades and data migration

[简体中文](upgrade.md) · [Back to the user guide](../README.en.md)

Since v0.2.1, Scoop, Homebrew, and one-line installers all store data in `~/.wechat-channels-downloader/`. Portable packages still use `data/` inside the extracted folder. Upgrading does not automatically move or delete old data.

## Upgrade without changing the data layout

For an installed app, upgrade through the same channel. No data needs to move. For a portable app, quit, extract the new version into a new folder, then copy your backed-up `data/` into the empty `data/` beside the new program. If the destination already contains files, back it up first and do not overwrite the entire folder.

## v0.2.0 or earlier: find the old folders

| Previous installation | Old data location |
| --- | --- |
| Scoop (default per-user install) | `data/` and `downloads/` under `%USERPROFILE%\scoop\persist\wechat-channels-downloader\` |
| Scoop (custom or global install) | `data/` and `downloads/` under `persist/wechat-channels-downloader/` inside the corresponding Scoop root. Check your Scoop configuration for the actual root; `$env:SCOOP` can be unset on a default installation. |
| Homebrew | `data/` and `downloads/` under `$(brew --prefix)/var/wechat-channels-downloader/` |
| One-line installer or manual extraction | `data/` and `downloads/` in the old program folder. If you configured a different download location, check the old settings or note the actual path. |

## Keep the data you need

1. Quit the app and back up the old `data/` and `downloads/` before upgrading. If you've used the new version already, back up the new data folder too. Keep these backups private.
2. If you still need the old sign-in, **copy** `data/session.json` to `session.json` in the new data folder. Do not replace an existing session; if the old session has expired, scan again. Reapply personal settings in the new app rather than copying the whole folder over it.
3. Copy old downloads to `downloads/` in the new data folder, skipping or renaming folders with matching names. Or keep your old download directory and [point the app at it](user-guide.en.md#change-the-download-folder).
4. Confirm the new app starts and the old files still open before deciding whether to clear backups.
