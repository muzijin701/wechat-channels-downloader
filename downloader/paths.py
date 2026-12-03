"""Two-tier Data Directory resolution and safe filesystem helpers."""

from __future__ import annotations

import os
import secrets
import stat
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

APP_NAME = "wechat-channels-downloader"
HOME_DATA_DIR_NAME = ".wechat-channels-downloader"
CONFIG_FILENAME = "config.json"
SESSION_FILENAME = "session.json"
QR_FILENAME = "login-qr.png"
DOWNLOADS_DIR_NAME = "downloads"
LOGS_DIR_NAME = "logs"
APP_LOG_FILENAME = "app.log"

REPLACE_ATTEMPTS = 4
REPLACE_RETRY_SECONDS = 0.005

DataSource = Literal["portable", "home"]


class StorageError(Exception):
    """User-safe storage or configuration error without sensitive details."""


@dataclass(frozen=True)
class DataLocation:
    """Resolved Data Directory, active storage mode, and associated Program Directory."""

    root: Path
    source: DataSource
    program_dir: Path

    @property
    def config_path(self) -> Path:
        return self.root / CONFIG_FILENAME

    @property
    def session_path(self) -> Path:
        return self.root / SESSION_FILENAME

    @property
    def qr_path(self) -> Path:
        return self.root / QR_FILENAME

    @property
    def default_downloads_dir(self) -> Path:
        return self.root / DOWNLOADS_DIR_NAME

    @property
    def logs_dir(self) -> Path:
        return self.root / LOGS_DIR_NAME

    @property
    def app_log_path(self) -> Path:
        return self.logs_dir / APP_LOG_FILENAME


def is_unsafe_link(path: Path) -> bool:
    """Return True if `path` exists as a symlink or Windows reparse point (junction)."""
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    except OSError:
        return True
    if stat.S_ISLNK(info.st_mode):
        return True
    reparse_flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    if reparse_flag and (getattr(info, "st_file_attributes", 0) & reparse_flag):
        return True
    return False


def open_nofollow(path: Path, flags: int, mode: int = 0o600) -> int:
    """Open a regular file without following symlinks or Windows junctions."""
    no_follow = getattr(os, "O_NOFOLLOW", 0)
    if not no_follow and is_unsafe_link(path):
        raise OSError(f"Refusing symlink or junction path: {path}")
    fd = os.open(path, flags | no_follow, mode)
    try:
        if not no_follow:
            info = path.lstat()
            reparse_flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
            if (
                not stat.S_ISREG(info.st_mode)
                or (reparse_flag and (getattr(info, "st_file_attributes", 0) & reparse_flag))
                or not os.path.samestat(info, os.fstat(fd))
            ):
                raise OSError(f"Refusing unsafe non-regular file: {path}")
        else:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode):
                raise OSError(f"Refusing non-regular file: {path}")
        return fd
    except BaseException:
        os.close(fd)
        raise


def replace_with_retry(source: Path | str, target: Path) -> None:
    """Atomically replace `target` with `source`, tolerating brief Windows reader locks."""
    for attempt in range(REPLACE_ATTEMPTS):
        try:
            os.replace(source, target)
            return
        except PermissionError:
            if attempt + 1 == REPLACE_ATTEMPTS:
                raise
            time.sleep(REPLACE_RETRY_SECONDS * (attempt + 1))


def dir_writable(path: Path) -> bool:
    """Return True if a private probe file can be created and removed inside `path`."""
    probe = path / f".{APP_NAME}-write-probe-{os.getpid()}-{secrets.token_hex(4)}"
    try:
        fd = os.open(probe, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(fd)
        probe.unlink()
        return True
    except OSError:
        try:
            probe.unlink(missing_ok=True)
        except OSError:
            pass
        return False


def _is_site_packages_path(path: Path) -> bool:
    parts = {part.lower() for part in path.parts}
    return "site-packages" in parts or "dist-packages" in parts


def program_dir(
    *,
    executable: Path | None = None,
    frozen: bool | None = None,
    project_root: Path | None = None,
) -> Path:
    """Resolve the Program Directory (outside `.app` on macOS, resolving symlinks)."""
    is_frozen = bool(getattr(sys, "frozen", False)) if frozen is None else frozen
    if is_frozen:
        exe = (Path(executable) if executable is not None else Path(sys.executable)).resolve()
        for parent in exe.parents:
            if parent.suffix == ".app":
                return parent.parent
        return exe.parent
    if project_root is not None:
        return project_root.resolve()
    return Path(__file__).resolve().parents[1]


def resolve_data_dir(
    *,
    executable: Path | None = None,
    frozen: bool | None = None,
    home: Path | None = None,
    project_root: Path | None = None,
) -> DataLocation:
    """Resolve Data Directory with strict portable lock-in: `data/` -> `~/.wechat-channels-downloader`."""
    is_frozen = bool(getattr(sys, "frozen", False)) if frozen is None else frozen
    prog_dir = program_dir(executable=executable, frozen=is_frozen, project_root=project_root)

    portable_base: Path | None = None
    if is_frozen:
        portable_base = prog_dir
    elif project_root is not None:
        if not _is_site_packages_path(prog_dir):
            portable_base = prog_dir
    elif not _is_site_packages_path(prog_dir) and (prog_dir / "pyproject.toml").is_file():
        portable_base = prog_dir

    if portable_base is not None:
        portable = portable_base / "data"
        try:
            portable.lstat()
            portable_exists = True
        except FileNotFoundError:
            portable_exists = False
        except OSError:
            portable_exists = True

        if portable_exists:
            if not is_unsafe_link(portable) and portable.is_dir() and dir_writable(portable):
                return DataLocation(root=portable.resolve(), source="portable", program_dir=prog_dir)
            raise StorageError("便携数据目录 data 不可写或类型非法，请检查程序目录权限，或移至可写目录后重试。")

    home_dir: Path | None
    if home is not None:
        home_dir = home
    else:
        try:
            home_dir = Path.home()
        except (RuntimeError, OSError):
            home_dir = None

    if home_dir is not None:
        home_candidate = home_dir / HOME_DATA_DIR_NAME
        try:
            home_candidate.lstat()
            candidate_exists = True
        except FileNotFoundError:
            candidate_exists = False
        except OSError:
            candidate_exists = True

        if candidate_exists:
            if (
                not is_unsafe_link(home_candidate)
                and home_candidate.is_dir()
                and dir_writable(home_candidate)
            ):
                return DataLocation(root=home_candidate.resolve(), source="home", program_dir=prog_dir)
        elif not is_unsafe_link(home_dir) and home_dir.is_dir() and dir_writable(home_dir):
            return DataLocation(root=home_candidate.resolve(), source="home", program_dir=prog_dir)

    raise StorageError(f"无法定位可写的数据目录，请检查用户主目录 ~/{HOME_DATA_DIR_NAME} 的写入权限。")


def resolve_download_dir(configured_dir: str, data_dir: Path, *, home: Path | None = None) -> Path:
    """Resolve effective Download Directory from `download.dir` (relative paths anchor to `data_dir`)."""
    cleaned = configured_dir.strip()
    if not cleaned:
        return data_dir / DOWNLOADS_DIR_NAME
    if cleaned == "~" or cleaned.startswith(("~/", "~\\")):
        base_home = home if home is not None else Path.home()
        rest = cleaned[1:].lstrip("/\\")
        return base_home / rest if rest else base_home
    candidate = Path(cleaned)
    if not candidate.is_absolute():
        return data_dir / candidate
    return candidate
