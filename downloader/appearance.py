"""Purple modern flat palettes, OS appearance detection, and Linux desktop icon refresh."""

from __future__ import annotations

import stat
import subprocess
import sys
import tempfile
from pathlib import Path

from textual.theme import Theme

from .paths import is_unsafe_link

THEMES = (
    Theme(name="channels-light", primary="#6D28D9", accent="#5B21B6", secondary="#6B6189",
          foreground="#1E1833", background="#F7F6FC", surface="#ECE8F8", panel="#E3DCF5",
          success="#059669", warning="#B45309", error="#DC2626", dark=False, text_alpha=1,
          variables={"muted": "#6B6189", "entry-bg": "#FFFFFF", "line": "#CFC6EA",
                     "button-fg": "#FFFFFF", "primary-hover": "#5B21B6",
                     "disabled-bg": "#EFEBF7", "disabled-fg": "#A49BC0",
                     "gradient-start": "#6D28D9", "gradient-end": "#DDD6FE"}),
    Theme(name="channels-dark", primary="#8B5CF6", accent="#C4B5FD", secondary="#9E95BA",
          foreground="#F3F1FA", background="#14121E", surface="#1E1A2E", panel="#2A2440",
          success="#34D399", warning="#FBBF24", error="#F87171", dark=True, text_alpha=1,
          variables={"muted": "#9E95BA", "entry-bg": "#1B1729", "line": "#3E355C",
                     "button-fg": "#FFFFFF", "primary-hover": "#7C3AED",
                     "disabled-bg": "#1B1829", "disabled-fg": "#635B7D",
                     "gradient-start": "#6D28D9", "gradient-end": "#C4B5FD"}),
)
MODES = ("system", "light", "dark")


def system_dark() -> bool:
    """Read the executing machine's appearance; unavailable preferences mean light."""
    try:
        if sys.platform == "win32":
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as key:
                value = winreg.QueryValueEx(key, "AppsUseLightTheme")[0]
                return isinstance(value, int) and value == 0
        command = (["defaults", "read", "-g", "AppleInterfaceStyle"] if sys.platform == "darwin" else
                   ["gsettings", "get", "org.gnome.desktop.interface", "color-scheme"])
        result = subprocess.run(command, capture_output=True, text=True, timeout=1)
        return result.returncode == 0 and result.stdout.strip().strip("'").lower() in ("dark", "prefer-dark")
    except (OSError, subprocess.SubprocessError):
        return False


def refresh_desktop_icon(program_dir: Path) -> None:
    launcher = program_dir / "wechat-channels-downloader.desktop"
    if is_unsafe_link(launcher):
        return
    try:
        info = launcher.lstat()
    except OSError:
        return
    if not stat.S_ISREG(info.st_mode):
        return
    icon = str(Path(__file__).with_name("assets").resolve() / "logo.png")
    icon = icon.replace("\\", "\\\\").replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t")
    original = launcher.read_text(encoding="utf-8")
    lines = original.splitlines()
    if "[Desktop Entry]" not in lines:
        return
    start = lines.index("[Desktop Entry]") + 1
    end = next((i for i in range(start, len(lines)) if lines[i].startswith("[")), len(lines))
    index = next((i for i in range(start, end) if lines[i].startswith("Icon=")), end)
    if index < end:
        if lines[index] == f"Icon={icon}":
            return
        lines[index] = f"Icon={icon}"
    else:
        lines.insert(index, f"Icon={icon}")
    updated = "\n".join(lines) + "\n"
    # Desktop Entry requires absolute icon paths; refresh only our portable launcher after a move.
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=program_dir, delete=False) as file:
            temporary = Path(file.name)
            file.write(updated)
        temporary.chmod(launcher.stat().st_mode)
        temporary.replace(launcher)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
