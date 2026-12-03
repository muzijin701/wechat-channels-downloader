from __future__ import annotations

import os
import sys
from pathlib import Path

from downloader import __version__

USAGE = """用法：wechat-channels-downloader [选项]

选项：
  --version             显示版本号并退出
  -h, --help            显示帮助信息并退出
  --smoke-test          运行离线打包自检（不读取真实登录态）
  --terminal-smoke-test 运行离线终端自检（不读取真实登录态）
"""


def main() -> None:
    args = sys.argv[1:]
    if sys.platform == "win32" and getattr(sys, "frozen", False) and args != ["--smoke-test"]:
        from downloader.launcher import launch
        if not launch():
            return
        args = sys.argv[1:]

    if args == ["--version"]:
        print(f"wechat-channels-downloader {__version__}")
        return
    if args in (["--help"], ["-h"]):
        print(USAGE, end="")
        return
    if args not in ([], ["--smoke-test"], ["--terminal-smoke-test"]):
        print(f"不支持的参数：{' '.join(args)}\n\n{USAGE}", file=sys.stderr, end="")
        raise SystemExit(2)

    import asyncio
    if getattr(sys, "frozen", False):
        os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(Path(__file__).resolve().parent / "browsers")
    terminal = None
    if sys.platform != "win32" and sys.stdin.isatty():
        import termios
        descriptor = sys.stdin.fileno()
        terminal = descriptor, termios.tcgetattr(descriptor)
    try:
        if args in (["--smoke-test"], ["--terminal-smoke-test"]):
            from downloader.smoke import smoke
            asyncio.run(smoke(terminal=args[0] == "--terminal-smoke-test"))
            print("SMOKE_OK: bundled Chromium and TUI; offline temporary session only.")
        else:
            from downloader.config import ConfigError, ConfigStore
            from downloader.paths import StorageError, resolve_data_dir

            try:
                location = resolve_data_dir()
                store = ConfigStore(location)
                config = store.load_or_create()
            except (StorageError, ConfigError) as error:
                if sys.platform == "win32":
                    from downloader.launcher import show_startup_error
                    show_startup_error(str(error))
                else:
                    print(str(error), file=sys.stderr)
                raise SystemExit(1) from None

            from downloader.app import main as run
            run(location=location, config_store=store, config=config)
    finally:
        if sys.platform != "win32" and terminal is not None:
            # Node exits after Textual restores the terminal and can overwrite that restoration.
            try:
                termios.tcsetattr(terminal[0], termios.TCSANOW, terminal[1])
            except termios.error:
                pass  # The SSH terminal may already have disconnected.


if __name__ == "__main__":
    main()
