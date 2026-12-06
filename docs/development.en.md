# Development and Packaging Guide

[简体中文](development.md) · [User README](../README.en.md) · [Glossary](../GLOSSARY.en.md)

This guide is for source users and maintainers. Architectural trade-offs live in [ADRs](adr/).

## Running from source

Requires `uv` and Python 3.11:

```sh
uv sync --locked
uv run --locked playwright install chromium
uv run --locked python main.py
```

Running from source defaults to **Installed Mode** (`~/.wechat-channels-downloader`). To test **Portable Mode** locally, create an empty `data/` folder at the repository root (recognized only when `pyproject.toml` is present outside `site-packages`). Supported flags: `--version`, `--help`, `--smoke-test`, `--terminal-smoke-test`. For verbose troubleshooting logs, set `WCD_LOG_LEVEL=debug`.

The app uses Playwright-managed Chromium rather than system Chrome. On Linux CI, Chromium system libraries are installed via `uv run --locked playwright install --with-deps --no-shell chromium`.

## Checks and manual acceptance

```sh
uv run --locked mypy
uv run --locked python -m unittest discover -s tests -v
uv run --locked python main.py --smoke-test
```

Automated checks use real Chromium, temporary directories, and mock servers without reading real sign-in state. Linux/macOS also verify real PTY exit restoration via `scripts/check_terminal.py`. Manual acceptance on desktop platforms still covers QR sign-in, session reuse, real downloads, and offline HTML playback.

## Packaging

```sh
uv run --locked python scripts/build.py
uv run --locked python scripts/check_install.py
```

Build natively on each target OS. The build script stages artifacts, runs offline checks, creates the flat archive and `SHA256SUMS.txt`, and replaces `dist/` atomically on success (refusing to overwrite non-empty or symlinked `data/`/`downloads/`). Install checks test first-time install and upgrades inside temporary home directories without touching real `PATH` or user data.

## UI, icons, and poster

The TUI uses a purple flat light/dark palette (`#F7F6FC`/`#6D28D9` light, `#14121E`/`#8B5CF6` dark) persisted in `<data>/config.json` (`ui.appearance`). Icon assets live in `downloader/assets/` (`logo.png`, `logo-dark.png`, `logo.ico`, `logo.icns`) and render via Sixel/Kitty when supported, automatically collapsing when height < 32 rows while displaying a QR code.

To regenerate the 1800×2400 social poster (`docs/images/poster.png`) from local screenshots and icon assets:

```sh
uv run --locked python scripts/draw_poster.py
```

Pass `--font /path/to/Chinese-font.ttf` on non-Windows hosts.

## Data and privacy

**Data Directory** resolves **Portable Mode** (locked whenever `data/` exists beside the binary) or **Installed Mode** (`~/.wechat-channels-downloader`), storing `config.json` (`version: 1`), `session.json`, `logs/app.log` (1 MiB rotation to `.prev`, strictly allowlisted fields), and default `downloads/`. See [upgrade guide](upgrade.en.md) for legacy data migration. Never commit or share sign-in state, QR images, or raw JSON archives.

## CI and releases

- [CI](https://github.com/muzijin701/wechat-channels-downloader/actions/workflows/ci.yml) runs type-checking, unit tests, packaging, and offline install/upgrade checks on Windows x64, Ubuntu x64, macOS ARM64, and macOS Intel.
- [Release](https://github.com/muzijin701/wechat-channels-downloader/actions/workflows/release.yml) runs on `v*` tags or manual dispatch: validates version parity and `CHANGELOG` entries, builds and verifies all four platforms, checks `SHA256SUMS.txt`, generates provenance attestations, extracts bilingual release notes from `CHANGELOG.md` and `CHANGELOG.en.md`, and publishes the [Release](https://github.com/muzijin701/wechat-channels-downloader/releases). Update Scoop and Homebrew only after public assets are verified.
