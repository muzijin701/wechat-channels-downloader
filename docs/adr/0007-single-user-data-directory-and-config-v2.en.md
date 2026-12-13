# Single User Data Directory, Config Schema v2 Auto-Upgrade, and Per-Directory Instance Lock

[简体中文](0007-single-user-data-directory-and-config-v2.md)

Status: accepted

Supersedes the two-tier portable/installed Data Directory rules from [ADR 0004](0004-two-tier-data-dir-config-and-logging.en.md) to align with the unified cross-project CLI standard:

- **Single default Data Directory without Portable Mode**: All distribution channels (standalone archives, one-line install scripts, Scoop, Homebrew, and source runs) default to `~/.wechat-channels-downloader/`. Portable `<Program Directory>/data/` probing, `pyproject.toml`/`site-packages` heuristics, and dual `DataSource` tracking are removed. Release archives no longer bundle `data/`, and manually creating `data/` beside the program does not change where data is stored.
- **`--data-dir` and zero-side-effect queries**: Override the active **Data Directory** for one run via `--data-dir <path>` only (no parallel environment variable). Relative paths resolve from the invoking working directory and are normalized to absolute paths before Windows Terminal handoff. Symlinks and Windows reparse points are rejected; invalid or unwritable targets fail closed without falling back to the default directory. Read-only queries (`-h`/`--help`, `-v`/`--version`, `--paths`) write directly to stdout and exit 0 without creating directories/configs/logs/probe files, acquiring locks, upgrading config, changing permissions, or refreshing `.desktop` icons. When `config.json` is malformed or unreadable, `--paths` still prints all known paths and marks the **Download Directory** with the specific reason rather than misreporting the default path.
- **Config schema `version: 2` and atomic in-place upgrade**: `config.json` uses an independent integer schema version (`2`, decoupled from app release versions). On normal startup, a valid legacy `version: 1` config is strictly validated, converted in memory to `version: 2`, validated against v2, and atomically replaced in place with no backup file. Valid `version: 2` configs are read without rewriting. Higher unknown versions (`> 2`) or invalid files fail closed untouched with file path, line/column or key name, and recovery guidance.
- **Permission hardening and Windows notice**: On macOS/Linux, app-owned data and log directories use `0o700` and sensitive files (`config.json`, `session.json`, `login-qr.png`, `app.lock`, logs) use `0o600`, tightening overly broad existing permissions on normal startup without following symlinks or recursing into `downloads/`. On Windows, default isolation relies on the user profile directory; when `--data-dir` points outside the user's home directory, normal startup emits a non-blocking permission reminder.
- **Per-Data-Directory single-instance lock**: Normal startup holds an OS-level non-blocking lock (`msvcrt.locking` on Windows, `fcntl.flock` on Unix) on `<Data Directory>/app.lock`, automatically released by the OS on exit or crash. Duplicate launches against the same Data Directory notify the user and exit cleanly; distinct `--data-dir` paths do not block each other; read-only queries and smoke tests bypass the lock.
- **Linux `.desktop` refresh and build output**: On normal Linux startup, `refresh_desktop_icon` runs whenever a regular non-symlink `wechat-channels-downloader.desktop` exists beside the program, without blocking startup if the program directory is read-only. Rebuilds promote the staged output atomically over `dist/` without special portable-data preservation checks.

## Considered Options

- **Keep beside-the-binary `data/` Portable Mode**: Rejected; switching between standalone archives and package managers split user state across folders and forced installers/package sources to strip empty `data/` markers.
- **Add an environment variable alongside `--data-dir`**: Rejected; overlapping CLI and environment overrides make active data locations easy to misread.
- **Auto-migrate legacy `<Program Directory>/data/`**: Rejected; automatic moves risk overwriting newer state or copying large video folders across volumes unexpectedly. Manual migration steps are documented instead.
- **Global per-user single-instance lock**: Rejected; unlike system-proxy tools, running isolated instances against separate `--data-dir` directories is safe and useful once each directory is locked independently.

## Consequences

- Users upgrading from legacy portable `<Program Directory>/data/` follow the manual migration steps in the [upgrade guide](../upgrade.en.md). Users already on `~/.wechat-channels-downloader/` keep their folder as-is, and legacy `version: 1` configs auto-upgrade to `version: 2` in place on first normal launch.
- Release archives, install scripts, Scoop, and Homebrew no longer delete empty `data/` directories. On Windows ARM64, `install.ps1` prefers a native `windows-arm64.zip` package and falls back with a notice to `windows-x86_64.zip` when x64 emulation is supported.
