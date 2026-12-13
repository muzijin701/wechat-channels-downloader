"""Shared CLI argument parsing and path normalization for entry points and Windows launcher."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

CliMode = Literal["run", "help", "version", "paths", "smoke", "terminal_smoke"]

USAGE = """用法：wechat-channels-downloader [选项]

选项：
  -h, --help            显示帮助信息并退出
  -v, --version         显示版本号并退出
  --paths               显示程序目录、数据目录、配置文件、日志和下载目录后退出
  --data-dir <路径>     本次运行使用指定的数据目录（可与正常启动或 --paths 组合）
  --smoke-test          运行离线打包自检（不读取真实登录态）
  --terminal-smoke-test 运行离线终端自检（不读取真实登录态）
"""


class CliArgumentError(ValueError):
    """Invalid or conflicting command-line arguments."""


@dataclass(frozen=True)
class CliOptions:
    """Parsed command-line options."""

    mode: CliMode = "run"
    data_dir: str | None = None

    @property
    def is_direct_cli(self) -> bool:
        """Return True for non-TUI commands that run directly in the current console."""
        return self.mode in ("help", "version", "paths", "smoke")

    @property
    def is_read_only(self) -> bool:
        """Return True for zero-side-effect query flags."""
        return self.mode in ("help", "version", "paths")


def parse_cli_args(args: list[str]) -> CliOptions:
    """Strictly parse CLI arguments into `CliOptions`."""
    mode: CliMode | None = None
    data_dir: str | None = None
    index = 0
    while index < len(args):
        token = args[index]
        if token in ("-h", "--help"):
            if mode is not None and mode != "help":
                raise CliArgumentError(f"不支持的参数组合：{' '.join(args)}")
            mode = "help"
            index += 1
        elif token in ("-v", "--version"):
            if mode is not None and mode != "version":
                raise CliArgumentError(f"不支持的参数组合：{' '.join(args)}")
            mode = "version"
            index += 1
        elif token == "--paths":
            if mode is not None and mode != "paths":
                raise CliArgumentError(f"不支持的参数组合：{' '.join(args)}")
            mode = "paths"
            index += 1
        elif token == "--smoke-test":
            if mode is not None and mode != "smoke":
                raise CliArgumentError(f"不支持的参数组合：{' '.join(args)}")
            mode = "smoke"
            index += 1
        elif token == "--terminal-smoke-test":
            if mode is not None and mode != "terminal_smoke":
                raise CliArgumentError(f"不支持的参数组合：{' '.join(args)}")
            mode = "terminal_smoke"
            index += 1
        elif token == "--data-dir":
            if data_dir is not None:
                raise CliArgumentError("选项 --data-dir 只能指定一次。")
            if index + 1 >= len(args):
                raise CliArgumentError("选项 --data-dir 需要提供目录路径。")
            value = args[index + 1]
            if not value.strip():
                raise CliArgumentError("选项 --data-dir 不能为空。")
            data_dir = value
            index += 2
        elif token.startswith("--data-dir="):
            if data_dir is not None:
                raise CliArgumentError("选项 --data-dir 只能指定一次。")
            value = token.split("=", 1)[1]
            if not value.strip():
                raise CliArgumentError("选项 --data-dir 不能为空。")
            data_dir = value
            index += 1
        else:
            raise CliArgumentError(f"不支持的参数：{' '.join(args)}")

    resolved_mode: CliMode = "run" if mode is None else mode
    if data_dir is not None and resolved_mode not in ("run", "paths"):
        raise CliArgumentError("选项 --data-dir 仅可与正常启动或 --paths 组合使用。")
    return CliOptions(mode=resolved_mode, data_dir=data_dir)


def normalize_data_dir_for_relaunch(value: str, *, cwd: Path | None = None) -> str:
    """Convert relative `--data-dir` to absolute from invoking CWD without following symlinks."""
    stripped = value.strip()
    if stripped == "~" or stripped.startswith(("~/", "~\\")):
        return value
    if Path(value).is_absolute():
        return value
    base = cwd if cwd is not None else Path.cwd()
    return os.path.abspath(os.path.join(str(base), value))


def build_relaunch_args(options: CliOptions, *, cwd: Path | None = None) -> list[str]:
    """Build normalized CLI arguments to pass across Windows Terminal handoff."""
    relaunch: list[str] = []
    if options.data_dir is not None:
        relaunch.extend(["--data-dir", normalize_data_dir_for_relaunch(options.data_dir, cwd=cwd)])
    if options.mode == "terminal_smoke":
        relaunch.append("--terminal-smoke-test")
    return relaunch
