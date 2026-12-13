"""One Windows console entry, with optional handoff to Windows Terminal."""

from __future__ import annotations

import base64
import ctypes
import os
import shutil
import subprocess
import sys

from .cli import CliArgumentError, build_relaunch_args, parse_cli_args

_DIRECT_CLI_ARGS = (["--version"], ["-v"], ["--help"], ["-h"], ["--paths"], ["--smoke-test"])


def restore_streams() -> None:
    # Textual's Windows driver writes to __stdout__, not just stdout.
    for name, device, mode in (("stdin", "CONIN$", "r"), ("stdout", "CONOUT$", "w"),
                               ("stderr", "CONOUT$", "w")):
        stream = getattr(sys, name)
        if stream is None:
            stream = open(device, mode, encoding="utf-8", buffering=1)
            setattr(sys, name, stream)
        if getattr(sys, f"__{name}__") is None:
            setattr(sys, f"__{name}__", stream)


def has_parent_console() -> bool:
    """Return True if a Windows process shares a console with a parent shell or redirected stderr."""
    if sys.platform != "win32":
        return True
    if sys.stderr is not None and not getattr(sys.stderr, "isatty", lambda: False)():
        return True
    kernel = ctypes.windll.kernel32
    processes = (ctypes.c_ulong * 2)()
    count = int(kernel.GetConsoleProcessList(processes, len(processes)))
    return count > 1


def show_startup_error(message: str) -> None:
    """Report a pre-TUI startup failure cleanly to console or Windows MessageBox."""
    if sys.platform == "win32" and getattr(sys, "frozen", False) and not has_parent_console():
        ctypes.windll.user32.MessageBoxW(None, message, "微信视频号下载", 0x10)
        return
    if sys.stderr is not None:
        print(message, file=sys.stderr)


def _prepare_direct_console() -> None:
    if sys.platform != "win32":
        return
    kernel = ctypes.windll.kernel32
    processes = (ctypes.c_ulong * 2)()
    count = kernel.GetConsoleProcessList(processes, len(processes))
    attached = bool(count) or bool(kernel.AttachConsole(-1))
    if attached and (sys.stdout is None or sys.stderr is None):
        restore_streams()
    elif sys.stdout is None or sys.stderr is None:
        if not kernel.AllocConsole():
            raise OSError("Unable to allocate console for command-line output")
        restore_streams()
    for name in ("stdout", "stderr"):
        stream = getattr(sys, name)
        if stream is not None and hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")


def launch() -> bool:
    """Return true to run here; false after handing off to another terminal."""
    if sys.platform != "win32":
        raise RuntimeError("The console launcher is Windows-only")
    arguments = sys.argv[1:]
    try:
        terminal_child = arguments[:1] == ["--terminal-child"]
        if terminal_child:
            arguments = arguments[1:]
            sys.argv[1:] = arguments
        try:
            options = parse_cli_args(arguments)
        except CliArgumentError:
            if has_parent_console():
                _prepare_direct_console()
                return True
            raise ValueError("Unsupported launcher arguments") from None

        if arguments in _DIRECT_CLI_ARGS or options.is_direct_cli:
            _prepare_direct_console()
            return True

        kernel = ctypes.windll.kernel32
        processes = (ctypes.c_ulong * 2)()
        count = kernel.GetConsoleProcessList(processes, len(processes))
        attached = not count and kernel.AttachConsole(-1)
        # shortcut: a sole console process means double-click, revisit for shell-less Windows hosts.
        if terminal_child or count > 1 or attached:
            if not count and not attached and not kernel.AllocConsole():
                raise OSError("Unable to allocate console")
            restore_streams()
            return True
        relaunch_args = build_relaunch_args(options)
        command = [sys.executable, "--terminal-child", *relaunch_args]
        terminal = shutil.which("wt.exe")
        if terminal:
            powershell = shutil.which("pwsh.exe") or shutil.which("powershell.exe")
            if powershell:
                # Encoded arguments keep wt's semicolon parser and the shell away from local paths.
                script = "& " + " ".join("'" + value.replace("'", "''") + "'" for value in command) + "; exit $LASTEXITCODE"
                encoded = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
                shell = [powershell, "-NoLogo", "-NoProfile", "-EncodedCommand", encoded]
            else:
                # Expand the quoted command after wt parses it; delayed expansion stays off for ! in paths.
                os.environ["WCD_LAUNCH_COMMAND"] = subprocess.list2cmdline(command)
                shell = [os.environ.get("ComSpec", "cmd.exe"), "/d", "/v:off", "/c", "%WCD_LAUNCH_COMMAND%"]
            try:
                subprocess.run([terminal, "-w", "new", "--size", "110,40", "new-tab", "--title", "微信视频号下载",
                                "--suppressApplicationTitle", "--", *shell], check=True, timeout=10)
                return False
            except (OSError, subprocess.SubprocessError):
                pass
        if not count and not kernel.AllocConsole():
            raise OSError("Unable to allocate console")
        restore_streams()
        return True
    except (OSError, ValueError, subprocess.SubprocessError):
        ctypes.windll.user32.MessageBoxW(None, "无法启动微信视频号下载。请完整解压程序包，或在终端运行 wechat-channels-downloader.exe。",
                                        "微信视频号下载", 0x10)
        raise SystemExit(1)
