"""Single user Data Directory resolution, permission hardening, and per-directory instance lock."""

from __future__ import annotations

import os
import secrets
import stat
import sys
import time
from dataclasses import dataclass
from pathlib import Path

APP_NAME = "wechat-channels-downloader"
HOME_DATA_DIR_NAME = ".wechat-channels-downloader"
CONFIG_FILENAME = "config.json"
SESSION_FILENAME = "session.json"
QR_FILENAME = "login-qr.png"
LOCK_FILENAME = "app.lock"
DOWNLOADS_DIR_NAME = "downloads"
LOGS_DIR_NAME = "logs"
APP_LOG_FILENAME = "app.log"

REPLACE_ATTEMPTS = 4
REPLACE_RETRY_SECONDS = 0.005


class StorageError(Exception):
    """User-safe storage or configuration error without sensitive details."""


class InstanceLockedError(StorageError):
    """Another instance is already running against the same Data Directory."""


@dataclass(frozen=True)
class DataLocation:
    """Resolved Data Directory and associated Program Directory."""

    root: Path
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
    def lock_path(self) -> Path:
        return self.root / LOCK_FILENAME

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


def _resolve_home_dir(home: Path | None) -> Path:
    if home is not None:
        return home
    try:
        return Path.home()
    except (RuntimeError, OSError) as exc:
        raise StorageError(f"无法确定用户主目录，请检查系统环境或通过 --data-dir 指定有效目录。") from exc


def resolve_data_dir(
    *,
    data_dir: str | Path | None = None,
    cwd: Path | None = None,
    executable: Path | None = None,
    frozen: bool | None = None,
    home: Path | None = None,
    project_root: Path | None = None,
    read_only: bool = False,
) -> DataLocation:
    """Resolve Data Directory: `--data-dir <path>` if provided, otherwise `~/.wechat-channels-downloader`."""
    is_frozen = bool(getattr(sys, "frozen", False)) if frozen is None else frozen
    prog_dir = program_dir(executable=executable, frozen=is_frozen, project_root=project_root)

    if data_dir is not None:
        raw = str(data_dir).strip()
        if not raw or any(ch in raw for ch in ("\r", "\n", "\x00")):
            raise StorageError("指定的数据目录路径无效，请提供有效的普通目录路径。")
        if raw == "~" or raw.startswith(("~/", "~\\")):
            home_dir = _resolve_home_dir(home)
            rest = raw[1:].lstrip("/\\")
            candidate_raw = home_dir / rest if rest else home_dir
            candidate = Path(os.path.abspath(str(candidate_raw)))
        else:
            parsed = Path(raw)
            if parsed.is_absolute():
                candidate = Path(os.path.abspath(str(parsed)))
            else:
                base_cwd = cwd if cwd is not None else Path.cwd()
                candidate = Path(os.path.abspath(os.path.join(str(base_cwd), raw)))
    else:
        home_dir = _resolve_home_dir(home)
        if is_unsafe_link(home_dir):
            raise StorageError(f"用户主目录不能是符号链接或 Windows 重解析点：{home_dir}")
        candidate = Path(os.path.abspath(str(home_dir / HOME_DATA_DIR_NAME)))

    try:
        info = candidate.lstat()
        candidate_exists = True
    except FileNotFoundError:
        info = None
        candidate_exists = False
    except NotADirectoryError:
        raise StorageError(f"数据目录的父级路径不是目录：{candidate}") from None
    except OSError as exc:
        raise StorageError(f"无法访问数据目录：{candidate}，请检查路径与权限。") from exc

    if candidate_exists:
        assert info is not None
        if is_unsafe_link(candidate):
            raise StorageError(f"数据目录不能是符号链接或 Windows 重解析点：{candidate}")
        if not stat.S_ISDIR(info.st_mode):
            raise StorageError(f"数据目录路径不是普通目录：{candidate}")
        if not read_only and not dir_writable(candidate):
            raise StorageError(f"数据目录不可写：{candidate}，请检查目录权限后重试。")
        return DataLocation(root=candidate.resolve(), program_dir=prog_dir)

    nearest: Path | None = None
    nearest_info: os.stat_result | None = None
    for ancestor in candidate.parents:
        try:
            nearest_info = ancestor.lstat()
            nearest = ancestor
            break
        except FileNotFoundError:
            continue
        except NotADirectoryError:
            raise StorageError(f"数据目录的父级路径不是目录：{candidate}") from None
        except OSError as exc:
            raise StorageError(f"无法访问数据目录的父级目录：{ancestor}，请检查路径与权限。") from exc

    if nearest is None or nearest_info is None:
        raise StorageError(f"无法访问数据目录的父级目录：{candidate}，请检查路径是否存在。")
    if is_unsafe_link(nearest):
        raise StorageError(f"数据目录的父级目录不能是符号链接或 Windows 重解析点：{nearest}")
    if not stat.S_ISDIR(nearest_info.st_mode):
        raise StorageError(f"数据目录的父级路径不是目录：{nearest}")
    if not read_only and not dir_writable(nearest):
        raise StorageError(f"数据目录的父级目录不可写：{nearest}，请检查目录权限后重试。")

    relative_tail = candidate.relative_to(nearest)
    resolved_root = nearest.resolve() / relative_tail
    return DataLocation(root=resolved_root, program_dir=prog_dir)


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


def is_outside_home(path: Path, *, home: Path | None = None) -> bool:
    """Return True if `path` is outside the current user's home directory."""
    try:
        home_dir = (home if home is not None else Path.home()).resolve()
        resolved = path.resolve()
    except (RuntimeError, OSError):
        return True
    norm_home = os.path.normcase(str(home_dir))
    norm_path = os.path.normcase(str(resolved))
    try:
        return os.path.commonpath([norm_path, norm_home]) != norm_home
    except ValueError:
        return True


def data_dir_outside_home_warning(
    location: DataLocation,
    *,
    home: Path | None = None,
    platform_name: str | None = None,
) -> str | None:
    """On Windows, return a permission reminder when Data Directory is outside user home."""
    active_platform = sys.platform if platform_name is None else platform_name
    if active_platform != "win32":
        return None
    if not is_outside_home(location.root, home=home):
        return None
    return (
        f"提示：当前数据目录位于用户主目录之外（{location.root}），"
        "请自行确认该目录的访问权限，避免同机其他账号读取配置和登录态。"
    )


def _tighten_dir_mode(path: Path) -> None:
    if sys.platform == "win32":
        return
    try:
        info = path.lstat()
    except OSError:
        return
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
        return
    if (stat.S_IMODE(info.st_mode) & 0o077) == 0:
        return
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_DIRECTORY", 0)
    try:
        fd = os.open(path, flags)
    except OSError:
        return
    try:
        finfo = os.fstat(fd)
        if stat.S_ISDIR(finfo.st_mode):
            os.fchmod(fd, stat.S_IMODE(finfo.st_mode) & 0o700)
    except OSError:
        pass
    finally:
        os.close(fd)


def _tighten_file_mode(path: Path) -> None:
    if sys.platform == "win32":
        return
    try:
        info = path.lstat()
    except OSError:
        return
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode):
        return
    if (stat.S_IMODE(info.st_mode) & 0o177) == 0:
        return
    try:
        fd = open_nofollow(path, os.O_RDONLY)
    except OSError:
        return
    try:
        finfo = os.fstat(fd)
        if stat.S_ISREG(finfo.st_mode):
            os.fchmod(fd, stat.S_IMODE(finfo.st_mode) & 0o600)
    except OSError:
        pass
    finally:
        os.close(fd)


def tighten_permissions(location: DataLocation) -> None:
    """On macOS/Linux, tighten app-owned sensitive dirs (0700) and files (0600) without touching `downloads/`."""
    if sys.platform == "win32":
        return
    _tighten_dir_mode(location.root)
    _tighten_dir_mode(location.logs_dir)
    for sensitive in (
        location.config_path,
        location.session_path,
        location.qr_path,
        location.lock_path,
        location.app_log_path,
        location.app_log_path.with_name(f"{APP_LOG_FILENAME}.prev"),
    ):
        _tighten_file_mode(sensitive)


class SingleInstanceLock:
    """OS-level non-blocking per-Data-Directory lock released automatically on exit or crash."""

    def __init__(self, location: DataLocation) -> None:
        self.location = location
        self.path = location.lock_path
        self._fd: int | None = None

    def acquire(self) -> None:
        if self._fd is not None:
            return
        if is_unsafe_link(self.location.root):
            raise StorageError(f"数据目录不能是符号链接或 Windows 重解析点：{self.location.root}")
        try:
            self.location.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        except OSError as exc:
            raise StorageError(f"无法创建或访问数据目录：{self.location.root}，请检查目录权限。") from exc
        if is_unsafe_link(self.path):
            raise StorageError(f"实例锁文件不能是符号链接或 Windows 重解析点：{self.path}")
        try:
            fd = open_nofollow(self.path, os.O_RDWR | os.O_CREAT, 0o600)
        except OSError as exc:
            raise StorageError(f"无法打开实例锁文件：{self.path}，请检查目录权限与文件类型。") from exc
        try:
            if sys.platform == "win32":
                import msvcrt

                os.lseek(fd, 0, os.SEEK_SET)
                try:
                    msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                except OSError as exc:
                    raise InstanceLockedError(
                        f"当前数据目录（{self.location.root}）已有运行中的微信视频号下载实例，请使用已打开的程序窗口。"
                    ) from exc
            else:
                import fcntl

                try:
                    os.fchmod(fd, 0o600)
                except OSError:
                    pass
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except OSError as exc:
                    raise InstanceLockedError(
                        f"当前数据目录（{self.location.root}）已有运行中的微信视频号下载实例，请使用已打开的程序窗口。"
                    ) from exc
        except BaseException:
            os.close(fd)
            raise
        self._fd = fd

    def release(self) -> None:
        fd = self._fd
        if fd is None:
            return
        self._fd = None
        try:
            if sys.platform == "win32":
                import msvcrt

                try:
                    os.lseek(fd, 0, os.SEEK_SET)
                    msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
                except OSError:
                    pass
            else:
                import fcntl

                try:
                    fcntl.flock(fd, fcntl.LOCK_UN)
                except OSError:
                    pass
        finally:
            try:
                os.close(fd)
            except OSError:
                pass

    def __enter__(self) -> SingleInstanceLock:
        self.acquire()
        return self

    def __exit__(self, *_: object) -> None:
        self.release()
