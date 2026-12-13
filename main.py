from __future__ import annotations

import os
import sys
from pathlib import Path

from downloader import __version__
from downloader.cli import USAGE, CliArgumentError, parse_cli_args


def _report_startup_error(message: str) -> None:
    if sys.platform == "win32":
        from downloader.launcher import show_startup_error

        show_startup_error(message)
    else:
        print(message, file=sys.stderr)


def _print_paths(data_dir_arg: str | None) -> None:
    from downloader.config import inspect_config_readonly
    from downloader.paths import StorageError, resolve_data_dir, resolve_download_dir

    try:
        location = resolve_data_dir(data_dir=data_dir_arg, read_only=True)
    except StorageError as error:
        _report_startup_error(str(error))
        raise SystemExit(1) from None

    config, error_reason = inspect_config_readonly(location.config_path)
    if config is not None:
        download_display = str(resolve_download_dir(config.download.dir, location.root))
    else:
        download_display = f"无法确定（{error_reason}）"

    print(f"程序目录：{location.program_dir}")
    print(f"数据目录：{location.root}")
    print(f"配置文件：{location.config_path}")
    print(f"运行日志：{location.app_log_path}")
    print(f"下载目录：{download_display}")


def main() -> None:
    args = sys.argv[1:]
    if sys.platform == "win32" and getattr(sys, "frozen", False) and args != ["--smoke-test"]:
        from downloader.launcher import launch

        if not launch():
            return
        args = sys.argv[1:]

    try:
        options = parse_cli_args(args)
    except CliArgumentError as error:
        print(f"{error}\n\n{USAGE}", file=sys.stderr, end="")
        raise SystemExit(2) from None

    if options.mode == "version":
        print(f"wechat-channels-downloader {__version__}")
        return
    if options.mode == "help":
        print(USAGE, end="")
        return
    if options.mode == "paths":
        _print_paths(options.data_dir)
        return

    import asyncio

    if getattr(sys, "frozen", False):
        os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(Path(__file__).resolve().parent / "browsers")
    terminal = None
    if sys.platform != "win32" and sys.stdin.isatty():
        import termios

        descriptor = sys.stdin.fileno()
        terminal = descriptor, termios.tcgetattr(descriptor)
    try:
        if options.mode in ("smoke", "terminal_smoke"):
            from downloader.smoke import smoke

            asyncio.run(smoke(terminal=options.mode == "terminal_smoke"))
            print("SMOKE_OK: bundled Chromium and TUI; offline temporary session only.")
        else:
            from downloader.config import ConfigError, ConfigStore
            from downloader.paths import (
                SingleInstanceLock,
                StorageError,
                data_dir_outside_home_warning,
                resolve_data_dir,
                tighten_permissions,
            )

            try:
                location = resolve_data_dir(data_dir=options.data_dir)
                lock = SingleInstanceLock(location)
                lock.acquire()
            except StorageError as error:
                _report_startup_error(str(error))
                raise SystemExit(1) from None

            try:
                try:
                    tighten_permissions(location)
                    store = ConfigStore(location)
                    config = store.load_or_create()
                except (StorageError, ConfigError) as error:
                    _report_startup_error(str(error))
                    raise SystemExit(1) from None

                warning = data_dir_outside_home_warning(location)
                if warning is not None and sys.stderr is not None:
                    print(warning, file=sys.stderr)

                from downloader.app import main as run

                run(location=location, config_store=store, config=config, startup_warning=warning)
            finally:
                lock.release()
    finally:
        if sys.platform != "win32" and terminal is not None:
            # Node exits after Textual restores the terminal and can overwrite that restoration.
            try:
                termios.tcsetattr(terminal[0], termios.TCSANOW, terminal[1])
            except termios.error:
                pass  # The SSH terminal may already have disconnected.


if __name__ == "__main__":
    main()
