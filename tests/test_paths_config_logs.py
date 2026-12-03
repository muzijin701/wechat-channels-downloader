"""Unit tests for two-tier data directory resolution, config.json, rotating logs, and CLI."""

from __future__ import annotations

import contextlib
import io
import json
import logging
import os
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch

import main as cli_main
from downloader import __version__
from downloader.config import AppConfig, ConfigError, ConfigStore, parse_config_bytes
from downloader.logs import (
    LOGGER_NAME,
    SafeRotatingFileHandler,
    close_logging,
    configure_logging,
    log_event,
    resolve_log_level,
)
from downloader.paths import (
    HOME_DATA_DIR_NAME,
    DataLocation,
    StorageError,
    resolve_data_dir,
    resolve_download_dir,
)


class PathsTests(unittest.TestCase):
    def test_portable_mode_selected_when_writable_data_dir_exists(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            app_dir = root / "bundle"
            (app_dir / "data").mkdir(parents=True)
            exe = app_dir / "wechat-channels-downloader"
            exe.write_bytes(b"")
            home = root / "home"
            home.mkdir()

            loc = resolve_data_dir(executable=exe, frozen=True, home=home)
            self.assertEqual(loc.source, "portable")
            self.assertEqual(loc.root, (app_dir / "data").resolve())
            self.assertEqual(loc.program_dir, app_dir.resolve())

    def test_installed_mode_selected_when_portable_data_dir_absent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            app_dir = root / "installed"
            app_dir.mkdir()
            exe = app_dir / "wechat-channels-downloader"
            exe.write_bytes(b"")
            home = root / "home"
            home.mkdir()

            loc = resolve_data_dir(executable=exe, frozen=True, home=home)
            self.assertEqual(loc.source, "home")
            self.assertEqual(loc.root, (home / HOME_DATA_DIR_NAME).resolve())
            self.assertEqual(loc.program_dir, app_dir.resolve())

    def test_strict_portable_lock_rejects_file_or_unwritable_data_without_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            app_dir = root / "bundle"
            app_dir.mkdir()
            exe = app_dir / "wechat-channels-downloader"
            exe.write_bytes(b"")
            home = root / "home"
            home.mkdir()

            # Regular file named `data` locks portable mode and fails closed.
            (app_dir / "data").write_text("not-a-dir", encoding="utf-8")
            with self.assertRaises(StorageError):
                resolve_data_dir(executable=exe, frozen=True, home=home)

            # Unwritable `data/` directory locks portable mode and never falls back to home.
            (app_dir / "data").unlink()
            (app_dir / "data").mkdir()
            with patch("downloader.paths.dir_writable", return_value=False):
                with self.assertRaises(StorageError):
                    resolve_data_dir(executable=exe, frozen=True, home=home)

            # Unsafe link (symlink/junction) locks portable mode and fails closed.
            with patch("downloader.paths.is_unsafe_link", side_effect=lambda p: p.name == "data"):
                with self.assertRaises(StorageError):
                    resolve_data_dir(executable=exe, frozen=True, home=home)

    def test_installed_mode_rejects_unsafe_home_link_or_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            app_dir = root / "installed"
            app_dir.mkdir()
            exe = app_dir / "wechat-channels-downloader"
            exe.write_bytes(b"")
            home = root / "home"
            home.mkdir()

            (home / HOME_DATA_DIR_NAME).write_text("file", encoding="utf-8")
            with self.assertRaises(StorageError):
                resolve_data_dir(executable=exe, frozen=True, home=home)

            (home / HOME_DATA_DIR_NAME).unlink()
            (home / HOME_DATA_DIR_NAME).mkdir()
            with patch("downloader.paths.is_unsafe_link", side_effect=lambda p: p.name == HOME_DATA_DIR_NAME):
                with self.assertRaises(StorageError):
                    resolve_data_dir(executable=exe, frozen=True, home=home)

    def test_source_checkout_ignores_site_packages_and_requires_pyproject(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            site_pkg = root / "venv" / "Lib" / "site-packages" / "pkg"
            (site_pkg / "data").mkdir(parents=True)
            home = root / "home"
            home.mkdir()

            loc = resolve_data_dir(frozen=False, project_root=site_pkg, home=home)
            self.assertEqual(loc.source, "home")
            self.assertEqual(loc.root, (home / HOME_DATA_DIR_NAME).resolve())

    def test_macos_app_bundle_resolves_outer_program_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outer = root / "portable"
            exe = outer / "wechat-channels-downloader.app" / "Contents" / "MacOS" / "wechat-channels-downloader"
            exe.parent.mkdir(parents=True)
            exe.write_bytes(b"")
            (outer / "data").mkdir()
            home = root / "home"
            home.mkdir()

            loc = resolve_data_dir(executable=exe, frozen=True, home=home)
            self.assertEqual(loc.source, "portable")
            self.assertEqual(loc.program_dir, outer.resolve())
            self.assertEqual(loc.root, (outer / "data").resolve())

    def test_resolve_download_dir_rules(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data_dir = root / "data"
            home = root / "home"
            self.assertEqual(resolve_download_dir("", data_dir, home=home), data_dir / "downloads")
            self.assertEqual(resolve_download_dir("custom/media", data_dir, home=home), data_dir / "custom" / "media")
            self.assertEqual(resolve_download_dir("~/Videos/wcd", data_dir, home=home), home / "Videos" / "wcd")
            self.assertEqual(resolve_download_dir("~", data_dir, home=home), home)
            abs_dir = (root / "abs-downloads").resolve()
            self.assertEqual(resolve_download_dir(str(abs_dir), data_dir, home=home), abs_dir)


class ConfigTests(unittest.TestCase):
    def test_load_or_create_and_atomic_appearance_update(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            loc = DataLocation(root=root / "data", source="portable", program_dir=root)
            store = ConfigStore(loc)

            cfg = store.load_or_create()
            self.assertEqual(cfg, AppConfig())
            self.assertTrue(loc.config_path.is_file())

            # Write custom download.dir and logging.level, then update appearance and verify preservation.
            raw = json.loads(loc.config_path.read_text(encoding="utf-8"))
            raw["download"]["dir"] = "my-videos"
            raw["logging"]["level"] = "debug"
            loc.config_path.write_text(json.dumps(raw), encoding="utf-8")

            updated = store.update_appearance("dark")
            self.assertEqual(updated.ui.appearance, "dark")
            self.assertEqual(updated.download.dir, "my-videos")
            self.assertEqual(updated.logging.level, "debug")

            reloaded = store.load_or_create()
            self.assertEqual(reloaded, updated)

    def test_strict_validation_rejects_corrupt_duplicate_unknown_and_preserves_file(self) -> None:
        invalid_payloads = [
            b"not-json",
            b"[]",
            b'{"version": 2}',
            b'{"version": true}',
            b'{"version": 1, "unknown": 1}',
            b'{"version": 1, "version": 1}',
            b'{"version": 1, "ui": {"theme": "dark"}}',
            b'{"version": 1, "ui": {"appearance": "purple"}}',
            b'{"version": 1, "download": {"dir": "line1\\nline2"}}',
            b'{"version": 1, "logging": {"level": "trace"}}',
        ]
        for payload in invalid_payloads:
            with self.subTest(payload=payload):
                with self.assertRaises(ConfigError):
                    parse_config_bytes(payload)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data_dir = root / "data"
            data_dir.mkdir()
            loc = DataLocation(root=data_dir, source="portable", program_dir=root)
            corrupt = b'{"version": 99}'
            loc.config_path.write_bytes(corrupt)
            store = ConfigStore(loc)
            with self.assertRaises(ConfigError):
                store.load_or_create()
            self.assertEqual(loc.config_path.read_bytes(), corrupt)


class LoggingTests(unittest.TestCase):
    def test_rotating_file_handler_rotates_to_prev_and_never_writes_stderr(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_path = Path(tmp) / "logs" / "app.log"
            prev_path = log_path.with_name("app.log.prev")
            handler = configure_logging(log_path, level=logging.INFO, max_bytes=120)
            try:
                logger = logging.getLogger(f"{LOGGER_NAME}.test")
                stderr_buf = io.StringIO()
                with contextlib.redirect_stderr(stderr_buf):
                    for idx in range(10):
                        log_event(logger, logging.INFO, "sample_event", count=idx, stage="verify")
                self.assertEqual(stderr_buf.getvalue(), "")
                self.assertTrue(log_path.is_file())
                self.assertTrue(prev_path.is_file())
                self.assertLessEqual(log_path.stat().st_size, 120)
            finally:
                close_logging(handler)

    def test_privacy_isolation_blocks_httpx_and_non_whitelisted_fields(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_path = Path(tmp) / "logs" / "app.log"
            handler = configure_logging(log_path, level=logging.DEBUG)
            try:
                app_logger = logging.getLogger(f"{LOGGER_NAME}.privacy")
                stderr_buf = io.StringIO()
                with contextlib.redirect_stderr(stderr_buf):
                    logging.getLogger("httpx").info("HTTP Request: GET https://channels.weixin.qq.com/?token=SECRET_TOKEN")
                    log_event(
                        app_logger,
                        logging.INFO,
                        "download_done",
                        state="完成",
                        url="https://secret.example/?cookie=LEAK_ME",  # type: ignore[arg-type]
                    )

                content = log_path.read_text(encoding="utf-8")
                self.assertNotIn("SECRET_TOKEN", content)
                self.assertNotIn("LEAK_ME", content)
                self.assertEqual(stderr_buf.getvalue(), "")
                self.assertIn("event=download_done", content)
            finally:
                close_logging(handler)

    def test_log_level_env_override_and_fallback(self) -> None:
        level, warn = resolve_log_level("info", env={"WCD_LOG_LEVEL": "DEBUG"})
        self.assertEqual(level, logging.DEBUG)
        self.assertIsNone(warn)

        level, warn = resolve_log_level("warning", env={"WCD_LOG_LEVEL": "invalid"})
        self.assertEqual(level, logging.WARNING)
        self.assertIsNotNone(warn)

    def test_symlink_or_non_regular_log_suppresses_stderr_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_path = Path(tmp) / "logs" / "app.log"
            log_path.mkdir(parents=True)  # directory instead of regular file
            handler = SafeRotatingFileHandler(log_path)
            try:
                record = logging.LogRecord("downloader", logging.INFO, "", 0, "hello", (), None)
                stderr_buf = io.StringIO()
                with contextlib.redirect_stderr(stderr_buf):
                    handler.emit(record)
                self.assertEqual(stderr_buf.getvalue(), "")
            finally:
                handler.close()


class CliTests(unittest.TestCase):
    def test_version_matches_pyproject_and_cli_flags(self) -> None:
        pyproject = tomllib.loads((Path(__file__).resolve().parents[1] / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertEqual(__version__, str(pyproject["project"]["version"]))

        stdout_buf = io.StringIO()
        with patch.object(sys, "argv", ["wechat-channels-downloader", "--version"]), contextlib.redirect_stdout(stdout_buf):
            cli_main.main()
        self.assertEqual(stdout_buf.getvalue().strip(), f"wechat-channels-downloader {__version__}")

        help_buf = io.StringIO()
        with patch.object(sys, "argv", ["wechat-channels-downloader", "--help"]), contextlib.redirect_stdout(help_buf):
            cli_main.main()
        self.assertIn("--version", help_buf.getvalue())

        err_buf = io.StringIO()
        with (
            patch.object(sys, "argv", ["wechat-channels-downloader", "--unknown-flag"]),
            contextlib.redirect_stderr(err_buf),
            self.assertRaises(SystemExit) as exit_err,
        ):
            cli_main.main()
        self.assertEqual(exit_err.exception.code, 2)
        self.assertIn("不支持的参数", err_buf.getvalue())

    def test_startup_exits_nonzero_on_corrupt_config_without_overwriting(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data_dir = root / "data"
            data_dir.mkdir()
            config_file = data_dir / "config.json"
            config_file.write_text("{corrupt", encoding="utf-8")
            loc = DataLocation(root=data_dir, source="portable", program_dir=root)
            err_buf = io.StringIO()
            with (
                patch.object(sys, "argv", ["wechat-channels-downloader"]),
                patch("downloader.paths.resolve_data_dir", return_value=loc),
                contextlib.redirect_stderr(err_buf),
                self.assertRaises(SystemExit) as exit_err,
            ):
                cli_main.main()
            self.assertEqual(exit_err.exception.code, 1)
            self.assertEqual(config_file.read_text(encoding="utf-8"), "{corrupt")
            self.assertIn("config.json", err_buf.getvalue())


if __name__ == "__main__":
    unittest.main()
