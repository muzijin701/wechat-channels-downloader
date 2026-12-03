"""Versioned JSON configuration store (`config.json`) for wechat-channels-downloader."""

from __future__ import annotations

import json
import os
import secrets
import stat
import threading
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Literal

from .paths import (
    CONFIG_FILENAME,
    DataLocation,
    StorageError,
    is_unsafe_link,
    open_nofollow,
    replace_with_retry,
)

CONFIG_VERSION: Literal[1] = 1
AppearanceMode = Literal["system", "light", "dark"]
LogLevel = Literal["debug", "info", "warning", "error"]
APPEARANCE_MODES: tuple[AppearanceMode, ...] = ("system", "light", "dark")
LOG_LEVELS: tuple[LogLevel, ...] = ("debug", "info", "warning", "error")

_TOP_LEVEL_KEYS = frozenset({"version", "ui", "download", "logging"})
_UI_KEYS = frozenset({"appearance"})
_DOWNLOAD_KEYS = frozenset({"dir"})
_LOGGING_KEYS = frozenset({"level"})


class ConfigError(StorageError):
    """Invalid or unreadable `config.json`."""


@dataclass(frozen=True)
class UiConfig:
    """Terminal UI appearance preferences."""

    appearance: AppearanceMode = "system"


@dataclass(frozen=True)
class DownloadConfig:
    """Download directory preferences."""

    dir: str = ""


@dataclass(frozen=True)
class LoggingConfig:
    """File logging preferences."""

    level: LogLevel = "info"


@dataclass(frozen=True)
class AppConfig:
    """Resolved versioned user configuration stored in `config.json`."""

    version: Literal[1] = CONFIG_VERSION
    ui: UiConfig = field(default_factory=UiConfig)
    download: DownloadConfig = field(default_factory=DownloadConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "ui": {"appearance": self.ui.appearance},
            "download": {"dir": self.download.dir},
            "logging": {"level": self.logging.level},
        }


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ConfigError(f"配置文件存在重复键：{key}")
        result[key] = value
    return result


def _expect_section(root: dict[str, Any], name: str, allowed_keys: frozenset[str]) -> dict[str, Any]:
    section = root.get(name)
    if section is None:
        return {}
    if not isinstance(section, dict):
        raise ConfigError(f"配置段 {name} 必须是 JSON 对象。")
    unknown = sorted(set(section.keys()) - allowed_keys)
    if unknown:
        raise ConfigError(f"配置段 {name} 包含不支持的键：{', '.join(unknown)}。")
    return section


def parse_config_bytes(raw: bytes) -> AppConfig:
    """Strictly parse and validate UTF-8 `config.json` bytes."""
    try:
        parsed = json.loads(raw.decode("utf-8"), object_pairs_hook=_reject_duplicate_keys)
    except ConfigError:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ConfigError("配置文件 config.json 语法错误，请修复或删除该文件后重试。") from exc

    if not isinstance(parsed, dict):
        raise ConfigError("配置文件 config.json 根节点必须是 JSON 对象。")

    unknown_top = sorted(set(parsed.keys()) - _TOP_LEVEL_KEYS)
    if unknown_top:
        raise ConfigError(f"配置文件包含不支持的顶层键：{', '.join(unknown_top)}。")

    version_raw = parsed.get("version")
    if isinstance(version_raw, bool) or version_raw != CONFIG_VERSION:
        raise ConfigError(f"不支持的配置版本：{version_raw!r}（当前仅支持 version={CONFIG_VERSION}）。")

    ui_sec = _expect_section(parsed, "ui", _UI_KEYS)
    appearance_raw = ui_sec.get("appearance", "system")
    if not isinstance(appearance_raw, str) or appearance_raw not in APPEARANCE_MODES:
        raise ConfigError("配置项 ui.appearance 仅支持 system、light 或 dark。")
    appearance: AppearanceMode = appearance_raw

    download_sec = _expect_section(parsed, "download", _DOWNLOAD_KEYS)
    dir_raw = download_sec.get("dir", "")
    if not isinstance(dir_raw, str) or any(ch in dir_raw for ch in ("\r", "\n", "\x00")):
        raise ConfigError("配置项 download.dir 必须是单行字符串。")
    download_dir = dir_raw.strip()

    logging_sec = _expect_section(parsed, "logging", _LOGGING_KEYS)
    level_raw = logging_sec.get("level", "info")
    if not isinstance(level_raw, str) or level_raw not in LOG_LEVELS:
        raise ConfigError("配置项 logging.level 仅支持 debug、info、warning 或 error。")
    level: LogLevel = level_raw

    return AppConfig(
        version=CONFIG_VERSION,
        ui=UiConfig(appearance=appearance),
        download=DownloadConfig(dir=download_dir),
        logging=LoggingConfig(level=level),
    )


class ConfigStore:
    """Thread-safe atomic manager for `<Data Directory>/config.json`."""

    def __init__(self, location: DataLocation) -> None:
        self.location = location
        self.path = location.config_path
        self._lock = threading.Lock()

    def _read_locked(self) -> AppConfig:
        if is_unsafe_link(self.path):
            raise ConfigError("配置文件 config.json 不能是符号链接或目录连接。")
        try:
            fd = open_nofollow(self.path, os.O_RDONLY)
        except FileNotFoundError:
            raise
        except OSError as exc:
            raise ConfigError("无法读取配置文件 config.json，请检查文件权限与类型。") from exc
        with os.fdopen(fd, "rb") as source:
            raw = source.read()
        return parse_config_bytes(raw)

    def _write_locked(self, config: AppConfig) -> None:
        if is_unsafe_link(self.path):
            raise ConfigError("拒绝写入符号链接或目录连接类型的配置文件 config.json。")
        try:
            existing_info = self.path.lstat()
        except FileNotFoundError:
            existing_info = None
        except OSError as exc:
            raise ConfigError("无法检查配置文件 config.json 的状态。") from exc
        if existing_info is not None and not stat.S_ISREG(existing_info.st_mode):
            raise ConfigError("配置文件 config.json 不是普通文件，无法写入。")

        try:
            self.location.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        except OSError as exc:
            raise ConfigError("无法创建或访问数据目录，请检查目录权限与类型。") from exc
        payload = (json.dumps(config.to_dict(), indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        temp_path = self.path.with_name(f".{CONFIG_FILENAME}.{os.getpid()}.{secrets.token_hex(6)}.tmp")
        try:
            fd = open_nofollow(temp_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except OSError as exc:
            raise ConfigError("无法写入配置文件 config.json，请检查数据目录权限。") from exc

        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            if is_unsafe_link(self.path):
                raise ConfigError("拒绝替换符号链接或目录连接类型的配置文件 config.json。")
            replace_with_retry(temp_path, self.path)
        except BaseException:
            try:
                temp_path.unlink(missing_ok=True)
            except OSError:
                pass
            raise

    def load_or_create(self) -> AppConfig:
        """Load `config.json`, or atomically create defaults if missing."""
        with self._lock:
            try:
                return self._read_locked()
            except FileNotFoundError:
                default = AppConfig()
                self._write_locked(default)
                return default

    def update_appearance(self, mode: AppearanceMode) -> AppConfig:
        """Atomically update `ui.appearance` while preserving all other settings."""
        if mode not in APPEARANCE_MODES:
            raise ConfigError("不支持的外观模式。")
        with self._lock:
            try:
                current = self._read_locked()
            except FileNotFoundError:
                current = AppConfig()
            updated = replace(current, ui=replace(current.ui, appearance=mode))
            self._write_locked(updated)
            return updated
