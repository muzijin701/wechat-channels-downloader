"""Versioned JSON configuration store (`config.json`, schema v2) with in-place v1->v2 upgrade."""

from __future__ import annotations

import json
import os
import secrets
import stat
import sys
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

CONFIG_VERSION: Literal[2] = 2
LEGACY_CONFIG_VERSION: Literal[1] = 1
AppearanceMode = Literal["system", "light", "dark"]
LogLevel = Literal["debug", "info", "warning", "error"]
APPEARANCE_MODES: tuple[AppearanceMode, ...] = ("system", "light", "dark")
LOG_LEVELS: tuple[LogLevel, ...] = ("debug", "info", "warning", "error")

_TOP_LEVEL_KEYS = frozenset({"version", "ui", "download", "logging"})
_UI_KEYS = frozenset({"appearance"})
_DOWNLOAD_KEYS = frozenset({"dir"})
_LOGGING_KEYS = frozenset({"level"})

_RECOVERY_HINT = "请修复该文件后重试，或先改名备份后重新启动以生成默认配置（无需删除整个数据目录）。"


class ConfigError(StorageError):
    """Invalid, unsupported, or unreadable `config.json`."""


class UnsupportedConfigVersionError(ConfigError):
    """Configuration file declares a schema version newer than this release supports."""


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

    version: Literal[2] = CONFIG_VERSION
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


def _label(path: Path | None) -> str:
    return f"配置文件（{path}）" if path is not None else f"配置文件 {CONFIG_FILENAME}"


def _make_reject_duplicate_keys(path: Path | None) -> Any:
    def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise ConfigError(f"{_label(path)}存在重复键 {key!r}。{_RECOVERY_HINT}")
            result[key] = value
        return result

    return _reject_duplicate_keys


def _expect_section(
    root: dict[str, Any],
    name: str,
    allowed_keys: frozenset[str],
    *,
    path: Path | None,
) -> dict[str, Any]:
    section = root.get(name)
    if section is None:
        return {}
    if not isinstance(section, dict):
        raise ConfigError(f"{_label(path)}中的配置段 {name} 必须是 JSON 对象。{_RECOVERY_HINT}")
    unknown = sorted(set(section.keys()) - allowed_keys)
    if unknown:
        raise ConfigError(
            f"{_label(path)}中的配置段 {name} 包含不支持的键：{', '.join(unknown)}。{_RECOVERY_HINT}"
        )
    return section


def _validate_sections(parsed: dict[str, Any], *, path: Path | None) -> tuple[UiConfig, DownloadConfig, LoggingConfig]:
    unknown_top = sorted(set(parsed.keys()) - _TOP_LEVEL_KEYS)
    if unknown_top:
        raise ConfigError(f"{_label(path)}包含不支持的顶层键：{', '.join(unknown_top)}。{_RECOVERY_HINT}")

    ui_sec = _expect_section(parsed, "ui", _UI_KEYS, path=path)
    appearance_raw = ui_sec.get("appearance", "system")
    if not isinstance(appearance_raw, str) or appearance_raw not in APPEARANCE_MODES:
        raise ConfigError(f"{_label(path)}中的配置项 ui.appearance 仅支持 system、light 或 dark。{_RECOVERY_HINT}")
    appearance: AppearanceMode = appearance_raw

    download_sec = _expect_section(parsed, "download", _DOWNLOAD_KEYS, path=path)
    dir_raw = download_sec.get("dir", "")
    if not isinstance(dir_raw, str) or any(ch in dir_raw for ch in ("\r", "\n", "\x00")):
        raise ConfigError(f"{_label(path)}中的配置项 download.dir 必须是单行字符串。{_RECOVERY_HINT}")
    download_dir = dir_raw.strip()

    logging_sec = _expect_section(parsed, "logging", _LOGGING_KEYS, path=path)
    level_raw = logging_sec.get("level", "info")
    if not isinstance(level_raw, str) or level_raw not in LOG_LEVELS:
        raise ConfigError(
            f"{_label(path)}中的配置项 logging.level 仅支持 debug、info、warning 或 error。{_RECOVERY_HINT}"
        )
    level: LogLevel = level_raw

    return UiConfig(appearance=appearance), DownloadConfig(dir=download_dir), LoggingConfig(level=level)


def _decode_json_object(raw: bytes, *, path: Path | None) -> dict[str, Any]:
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ConfigError(f"{_label(path)}不是有效的 UTF-8 文本。{_RECOVERY_HINT}") from exc
    try:
        parsed = json.loads(text, object_pairs_hook=_make_reject_duplicate_keys(path))
    except ConfigError:
        raise
    except json.JSONDecodeError as exc:
        raise ConfigError(
            f"{_label(path)}存在 JSON 语法错误（第 {exc.lineno} 行第 {exc.colno} 列）。{_RECOVERY_HINT}"
        ) from exc
    if not isinstance(parsed, dict):
        raise ConfigError(f"{_label(path)}根节点必须是 JSON 对象。{_RECOVERY_HINT}")
    return parsed


def _parse_v2_object(parsed: dict[str, Any], *, path: Path | None = None) -> AppConfig:
    version_raw = parsed.get("version")
    if isinstance(version_raw, bool) or version_raw != CONFIG_VERSION:
        raise ConfigError(f"{_label(path)}中的配置项 version 必须为 {CONFIG_VERSION}。{_RECOVERY_HINT}")
    ui, download, logging_cfg = _validate_sections(parsed, path=path)
    return AppConfig(version=CONFIG_VERSION, ui=ui, download=download, logging=logging_cfg)


def _upgrade_v1_object(parsed: dict[str, Any], *, path: Path | None = None) -> AppConfig:
    """Validate legacy v1 schema, convert in memory to v2, and validate against v2 schema."""
    ui, download, logging_cfg = _validate_sections(parsed, path=path)
    upgraded_dict: dict[str, Any] = {
        "version": CONFIG_VERSION,
        "ui": {"appearance": ui.appearance},
        "download": {"dir": download.dir},
        "logging": {"level": logging_cfg.level},
    }
    return _parse_v2_object(upgraded_dict, path=path)


def parse_config_bytes_with_upgrade(
    raw: bytes,
    *,
    path: Path | None = None,
) -> tuple[AppConfig, bool]:
    """Strictly parse `config.json` bytes, returning `(config, needs_upgrade)`."""
    parsed = _decode_json_object(raw, path=path)
    version_raw = parsed.get("version")
    if isinstance(version_raw, bool) or not isinstance(version_raw, int):
        raise ConfigError(
            f"{_label(path)}中的配置项 version 无效（当前值：{version_raw!r}，支持整数 {LEGACY_CONFIG_VERSION} 或 {CONFIG_VERSION}）。{_RECOVERY_HINT}"
        )
    if version_raw > CONFIG_VERSION:
        raise UnsupportedConfigVersionError(
            f"{_label(path)}的版本为 {version_raw}，高于当前软件支持的最高版本（{CONFIG_VERSION}）。"
            "请升级到更新版本的 wechat-channels-downloader 后重试；原文件未修改。"
        )
    if version_raw == LEGACY_CONFIG_VERSION:
        return _upgrade_v1_object(parsed, path=path), True
    if version_raw == CONFIG_VERSION:
        return _parse_v2_object(parsed, path=path), False
    raise ConfigError(
        f"{_label(path)}中的配置项 version 不受支持（当前值：{version_raw!r}）。{_RECOVERY_HINT}"
    )


def parse_config_bytes(raw: bytes, *, path: Path | None = None) -> AppConfig:
    """Strictly parse and validate UTF-8 `config.json` bytes (accepts v1 upgrade or v2)."""
    config, _ = parse_config_bytes_with_upgrade(raw, path=path)
    return config


def inspect_config_readonly(path: Path) -> tuple[AppConfig | None, str | None]:
    """Read `config.json` strictly read-only for `--paths`; never writes, creates, or upgrades."""
    if is_unsafe_link(path):
        return None, "无法读取配置文件"
    try:
        fd = open_nofollow(path, os.O_RDONLY)
    except FileNotFoundError:
        return AppConfig(), None
    except OSError:
        return None, "无法读取配置文件"
    try:
        with os.fdopen(fd, "rb") as source:
            raw = source.read()
    except OSError:
        return None, "无法读取配置文件"
    try:
        config, _ = parse_config_bytes_with_upgrade(raw, path=path)
        return config, None
    except UnsupportedConfigVersionError:
        return None, "配置文件版本不受支持"
    except ConfigError:
        return None, "配置文件格式错误"


class ConfigStore:
    """Thread-safe atomic manager for `<Data Directory>/config.json`."""

    def __init__(self, location: DataLocation) -> None:
        self.location = location
        self.path = location.config_path
        self._lock = threading.Lock()

    def _read_locked(self) -> tuple[AppConfig, bool]:
        if is_unsafe_link(self.path):
            raise ConfigError(f"{_label(self.path)}不能是符号链接或 Windows 重解析点。{_RECOVERY_HINT}")
        try:
            fd = open_nofollow(self.path, os.O_RDONLY)
        except FileNotFoundError:
            raise
        except OSError as exc:
            raise ConfigError(f"无法读取{_label(self.path)}，请检查文件权限与类型。{_RECOVERY_HINT}") from exc
        with os.fdopen(fd, "rb") as source:
            raw = source.read()
        return parse_config_bytes_with_upgrade(raw, path=self.path)

    def _write_locked(self, config: AppConfig) -> None:
        if is_unsafe_link(self.path):
            raise ConfigError(f"拒绝写入符号链接或 Windows 重解析点类型的{_label(self.path)}。")
        try:
            existing_info = self.path.lstat()
        except FileNotFoundError:
            existing_info = None
        except OSError as exc:
            raise ConfigError(f"无法检查{_label(self.path)}的状态。") from exc
        if existing_info is not None and not stat.S_ISREG(existing_info.st_mode):
            raise ConfigError(f"{_label(self.path)}不是普通文件，无法写入。")

        try:
            self.location.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        except OSError as exc:
            raise ConfigError(f"无法创建或访问数据目录（{self.location.root}），请检查目录权限与类型。") from exc
        payload = (json.dumps(config.to_dict(), indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        temp_path = self.path.with_name(f".{CONFIG_FILENAME}.{os.getpid()}.{secrets.token_hex(6)}.tmp")
        try:
            fd = open_nofollow(temp_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except OSError as exc:
            raise ConfigError(f"无法写入{_label(self.path)}，请检查数据目录权限。") from exc

        try:
            if sys.platform != "win32":
                try:
                    os.fchmod(fd, 0o600)
                except OSError:
                    pass
            with os.fdopen(fd, "wb") as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            if is_unsafe_link(self.path):
                raise ConfigError(f"拒绝替换符号链接或 Windows 重解析点类型的{_label(self.path)}。")
            replace_with_retry(temp_path, self.path)
        except BaseException:
            try:
                temp_path.unlink(missing_ok=True)
            except OSError:
                pass
            raise

    def load_or_create(self) -> AppConfig:
        """Load `config.json` (auto-upgrading v1->v2 atomically in place without backup), or create v2 defaults."""
        with self._lock:
            try:
                config, needs_upgrade = self._read_locked()
            except FileNotFoundError:
                default = AppConfig()
                self._write_locked(default)
                return default
            if needs_upgrade:
                self._write_locked(config)
            return config

    def update_appearance(self, mode: AppearanceMode) -> AppConfig:
        """Atomically update `ui.appearance` while preserving all other settings."""
        if mode not in APPEARANCE_MODES:
            raise ConfigError("不支持的外观模式。")
        with self._lock:
            try:
                current, _ = self._read_locked()
            except FileNotFoundError:
                current = AppConfig()
            updated = replace(current, ui=replace(current.ui, appearance=mode))
            self._write_locked(updated)
            return updated
