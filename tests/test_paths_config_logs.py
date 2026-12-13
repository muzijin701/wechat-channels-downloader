"""Unit tests for single user data directory, config v2 upgrade, locks, permissions, logs, and CLI."""

from __future__ import annotations

import contextlib
import io
import json
import logging
import os
import stat
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch

import main as cli_main
from downloader import __version__
from downloader.cli import CliArgumentError, normalize_data_dir_for_relaunch, parse_cli_args
from downloader.config import (
    CONFIG_VERSION,
    AppConfig,
    ConfigError,
    ConfigStore,
    UnsupportedConfigVersionError,
    inspect_config_readonly,
    parse_config_bytes,
)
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
    InstanceLockedError,
    SingleInstanceLock,
    StorageError,
    data_dir_outside_home_warning,
    resolve_data_dir,
    resolve_download_dir,
    tighten_permissions,
)


class PathsTests(unittest.TestCase):
    def test_default_data_dir_ignores_beside_program_data_folder(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            app_dir = root / "bundle"
            (app_dir / "data").mkdir(parents=True)
            exe = app_dir / "wechat-channels-downloader"
            exe.write_bytes(b"")
            home = root / "home"
            home.mkdir()

            loc = resolve_data_dir(executable=exe, frozen=True, home=home)
            self.assertEqual(loc.root, (home / HOME_DATA_DIR_NAME).resolve())
            self.assertEqual(loc.program_dir, app_dir.resolve())

    def test_source_run_also_defaults_to_home_even_with_local_data_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            proj = root / "repo"
            (proj / "data").mkdir(parents=True)
            (proj / "pyproject.toml").write_text("[project]\nname='x'\n", encoding="utf-8")
            home = root / "home"
            home.mkdir()

            loc = resolve_data_dir(frozen=False, project_root=proj, home=home)
            self.assertEqual(loc.root, (home / HOME_DATA_DIR_NAME).resolve())
            self.assertEqual(loc.program_dir, proj.resolve())

    def test_data_dir_override_supports_relative_absolute_and_tilde(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            work = root / "work"
            work.mkdir()
            home = root / "home"
            home.mkdir()

            rel = resolve_data_dir(data_dir="./sub/custom", cwd=work, home=home)
            self.assertEqual(rel.root, (work / "sub" / "custom").resolve())
            self.assertFalse(rel.root.exists())

            abs_target = (root / "explicit").resolve()
            explicit = resolve_data_dir(data_dir=str(abs_target), cwd=work, home=home)
            self.assertEqual(explicit.root, abs_target)

            tilde = resolve_data_dir(data_dir="~/alt-wcd", cwd=work, home=home)
            self.assertEqual(tilde.root, (home / "alt-wcd").resolve())

    def test_data_dir_rejects_file_symlink_reparse_and_unwritable_without_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            home = root / "home"
            home.mkdir()

            file_target = root / "not-a-dir"
            file_target.write_text("file", encoding="utf-8")
            with self.assertRaises(StorageError):
                resolve_data_dir(data_dir=file_target, home=home)

            # Nested path under a regular file also fails closed.
            with self.assertRaises(StorageError):
                resolve_data_dir(data_dir=file_target / "child", home=home)

            # Unwritable existing data dir fails closed (no fallback to home).
            target_dir = root / "custom"
            target_dir.mkdir()
            with patch("downloader.paths.dir_writable", return_value=False):
                with self.assertRaises(StorageError):
                    resolve_data_dir(data_dir=target_dir, home=home)

            # Unwritable parent for non-existent target fails closed.
            with patch("downloader.paths.dir_writable", return_value=False):
                with self.assertRaises(StorageError):
                    resolve_data_dir(data_dir=target_dir / "nested", home=home)

            # Symlink / Windows reparse point on target fails closed.
            with patch("downloader.paths.is_unsafe_link", side_effect=lambda p: p.name == "custom"):
                with self.assertRaises(StorageError):
                    resolve_data_dir(data_dir=target_dir, home=home)
                with self.assertRaises(StorageError):
                    resolve_data_dir(data_dir=target_dir / "nested", home=home)

            # Default home target rejects file or unsafe link without fallback.
            (home / HOME_DATA_DIR_NAME).write_text("file", encoding="utf-8")
            with self.assertRaises(StorageError):
                resolve_data_dir(home=home)

            (home / HOME_DATA_DIR_NAME).unlink()
            (home / HOME_DATA_DIR_NAME).mkdir()
            with patch("downloader.paths.is_unsafe_link", side_effect=lambda p: p.name == HOME_DATA_DIR_NAME):
                with self.assertRaises(StorageError):
                    resolve_data_dir(home=home)

    def test_read_only_resolution_skips_write_probe_and_directory_creation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            home = root / "home"
            home.mkdir()
            target = root / "nonexistent-dir" / "sub"
            with patch("downloader.paths.dir_writable", side_effect=AssertionError("must not probe write")):
                loc = resolve_data_dir(data_dir=target, home=home, read_only=True)
            self.assertEqual(loc.root, root.resolve() / "nonexistent-dir" / "sub")
            self.assertFalse((root / "nonexistent-dir").exists())

            # Symlinks still fail closed in read-only mode.
            link_dir = root / "linked"
            link_dir.mkdir()
            with patch("downloader.paths.is_unsafe_link", side_effect=lambda p: p.name == "linked"):
                with self.assertRaises(StorageError):
                    resolve_data_dir(data_dir=link_dir, home=home, read_only=True)

    def test_macos_app_bundle_resolves_outer_program_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outer = root / "bundle"
            exe = outer / "wechat-channels-downloader.app" / "Contents" / "MacOS" / "wechat-channels-downloader"
            exe.parent.mkdir(parents=True)
            exe.write_bytes(b"")
            home = root / "home"
            home.mkdir()

            loc = resolve_data_dir(executable=exe, frozen=True, home=home)
            self.assertEqual(loc.program_dir, outer.resolve())
            self.assertEqual(loc.root, (home / HOME_DATA_DIR_NAME).resolve())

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

    def test_windows_outside_home_warning(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            home = root / "home"
            home.mkdir()
            inside = DataLocation(root=home / HOME_DATA_DIR_NAME, program_dir=root)
            outside = DataLocation(root=root / "other-data", program_dir=root)

            self.assertIsNone(data_dir_outside_home_warning(inside, home=home, platform_name="win32"))
            warning = data_dir_outside_home_warning(outside, home=home, platform_name="win32")
            self.assertIsNotNone(warning)
            assert warning is not None
            self.assertIn(str(outside.root.resolve()), warning)
            self.assertIsNone(data_dir_outside_home_warning(outside, home=home, platform_name="linux"))
            self.assertIsNone(data_dir_outside_home_warning(outside, home=home, platform_name="darwin"))

    @unittest.skipIf(sys.platform == "win32", "POSIX permission tightening test")
    def test_posix_tighten_permissions_only_hardens_app_sensitive_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data_dir = root / "data"
            logs_dir = data_dir / "logs"
            downloads_dir = data_dir / "downloads"
            logs_dir.mkdir(parents=True)
            downloads_dir.mkdir(parents=True)
            loc = DataLocation(root=data_dir, program_dir=root)

            loc.config_path.write_text('{"version": 2}\n', encoding="utf-8")
            loc.session_path.write_text("{}", encoding="utf-8")
            loc.app_log_path.write_text("log\n", encoding="utf-8")
            download_file = downloads_dir / "video.mp4"
            download_file.write_bytes(b"mp4")

            os.chmod(data_dir, 0o755)
            os.chmod(logs_dir, 0o755)
            os.chmod(downloads_dir, 0o755)
            os.chmod(loc.config_path, 0o644)
            os.chmod(loc.session_path, 0o644)
            os.chmod(loc.app_log_path, 0o644)
            os.chmod(download_file, 0o644)

            outside_target = root / "outside.txt"
            outside_target.write_text("outside", encoding="utf-8")
            os.chmod(outside_target, 0o644)
            loc.qr_path.symlink_to(outside_target)

            tighten_permissions(loc)

            self.assertEqual(stat.S_IMODE(data_dir.stat().st_mode), 0o700)
            self.assertEqual(stat.S_IMODE(logs_dir.stat().st_mode), 0o700)
            self.assertEqual(stat.S_IMODE(loc.config_path.stat().st_mode), 0o600)
            self.assertEqual(stat.S_IMODE(loc.session_path.stat().st_mode), 0o600)
            self.assertEqual(stat.S_IMODE(loc.app_log_path.stat().st_mode), 0o600)
            # downloads/ and symlink targets must never be altered.
            self.assertEqual(stat.S_IMODE(downloads_dir.stat().st_mode), 0o755)
            self.assertEqual(stat.S_IMODE(download_file.stat().st_mode), 0o644)
            self.assertEqual(stat.S_IMODE(outside_target.stat().st_mode), 0o644)


class SingleInstanceLockTests(unittest.TestCase):
    def test_lock_blocks_same_data_dir_and_allows_distinct_data_dirs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            loc_a = DataLocation(root=root / "dir-a", program_dir=root)
            loc_b = DataLocation(root=root / "dir-b", program_dir=root)

            lock_a1 = SingleInstanceLock(loc_a)
            lock_a2 = SingleInstanceLock(loc_a)
            lock_b = SingleInstanceLock(loc_b)
            with lock_a1:
                with self.assertRaises(InstanceLockedError):
                    lock_a2.acquire()
                # Different data directory must not be blocked.
                with lock_b:
                    self.assertTrue(loc_b.lock_path.is_file())
            # After releasing lock_a1, lock_a2 can acquire cleanly.
            with lock_a2:
                self.assertTrue(loc_a.lock_path.is_file())

    def test_lock_rejects_unsafe_link(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data_dir = root / "dir-a"
            data_dir.mkdir()
            loc = DataLocation(root=data_dir, program_dir=root)
            loc.lock_path.write_text("", encoding="utf-8")
            with patch("downloader.paths.is_unsafe_link", side_effect=lambda p: p == loc.lock_path):
                with self.assertRaises(StorageError):
                    SingleInstanceLock(loc).acquire()


class ConfigTests(unittest.TestCase):
    def test_load_or_create_writes_v2_and_atomic_appearance_update(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            loc = DataLocation(root=root / "data", program_dir=root)
            store = ConfigStore(loc)

            cfg = store.load_or_create()
            self.assertEqual(cfg, AppConfig())
            self.assertEqual(cfg.version, CONFIG_VERSION)
            self.assertEqual(cfg.version, 2)
            self.assertTrue(loc.config_path.is_file())
            self.assertEqual(json.loads(loc.config_path.read_text(encoding="utf-8"))["version"], 2)

            # Write custom download.dir and logging.level, then update appearance and verify preservation.
            raw = json.loads(loc.config_path.read_text(encoding="utf-8"))
            raw["download"]["dir"] = "my-videos"
            raw["logging"]["level"] = "debug"
            loc.config_path.write_text(json.dumps(raw), encoding="utf-8")

            updated = store.update_appearance("dark")
            self.assertEqual(updated.version, 2)
            self.assertEqual(updated.ui.appearance, "dark")
            self.assertEqual(updated.download.dir, "my-videos")
            self.assertEqual(updated.logging.level, "debug")

            reloaded = store.load_or_create()
            self.assertEqual(reloaded, updated)

    def test_v1_config_upgrades_atomically_in_place_without_backup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data_dir = root / "data"
            data_dir.mkdir()
            loc = DataLocation(root=data_dir, program_dir=root)
            v1_payload = {
                "version": 1,
                "ui": {"appearance": "dark"},
                "download": {"dir": "saved-videos"},
                "logging": {"level": "warning"},
            }
            loc.config_path.write_text(json.dumps(v1_payload), encoding="utf-8")

            store = ConfigStore(loc)
            loaded = store.load_or_create()
            self.assertEqual(loaded.version, 2)
            self.assertEqual(loaded.ui.appearance, "dark")
            self.assertEqual(loaded.download.dir, "saved-videos")
            self.assertEqual(loaded.logging.level, "warning")

            # Disk file is upgraded in place with no backup files created.
            on_disk = json.loads(loc.config_path.read_text(encoding="utf-8"))
            self.assertEqual(on_disk["version"], 2)
            self.assertEqual(on_disk["ui"]["appearance"], "dark")
            self.assertEqual(on_disk["download"]["dir"], "saved-videos")
            self.assertEqual(on_disk["logging"]["level"], "warning")
            self.assertEqual([p.name for p in data_dir.iterdir()], ["config.json"])

    def test_v2_config_is_not_rewritten_on_startup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data_dir = root / "data"
            data_dir.mkdir()
            loc = DataLocation(root=data_dir, program_dir=root)
            compact_v2 = b'{"version":2,"ui":{"appearance":"light"}}\n'
            loc.config_path.write_bytes(compact_v2)

            store = ConfigStore(loc)
            with patch.object(ConfigStore, "_write_locked", side_effect=AssertionError("must not rewrite v2")):
                loaded = store.load_or_create()
            self.assertEqual(loaded.version, 2)
            self.assertEqual(loaded.ui.appearance, "light")
            self.assertEqual(loc.config_path.read_bytes(), compact_v2)

    def test_strict_validation_rejects_corrupt_duplicate_unknown_and_higher_version(self) -> None:
        invalid_payloads = [
            b"not-json",
            b"[]",
            b'{"version": 0}',
            b'{"version": 3}',
            b'{"version": 99}',
            b'{"version": true}',
            b'{"version": 2, "unknown": 1}',
            b'{"version": 2, "version": 2}',
            b'{"version": 1, "ui": {"theme": "dark"}}',
            b'{"version": 2, "ui": {"appearance": "purple"}}',
            b'{"version": 2, "download": {"dir": "line1\\nline2"}}',
            b'{"version": 2, "logging": {"level": "trace"}}',
        ]
        for payload in invalid_payloads:
            with self.subTest(payload=payload):
                with self.assertRaises(ConfigError):
                    parse_config_bytes(payload)

        with self.assertRaises(UnsupportedConfigVersionError) as higher:
            parse_config_bytes(b'{"version": 3}', path=Path("/tmp/config.json"))
        self.assertIn("更新版本", str(higher.exception))
        self.assertIn("config.json", str(higher.exception))

        with self.assertRaises(ConfigError) as syntax_err:
            parse_config_bytes(b'{\n  "version": \n}', path=Path("/tmp/config.json"))
        self.assertIn("第 3 行", str(syntax_err.exception))

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data_dir = root / "data"
            data_dir.mkdir()
            loc = DataLocation(root=data_dir, program_dir=root)
            corrupt_v1 = b'{"version": 1, "unknown_key": true}'
            loc.config_path.write_bytes(corrupt_v1)
            store = ConfigStore(loc)
            with self.assertRaises(ConfigError) as err:
                store.load_or_create()
            self.assertIn("unknown_key", str(err.exception))
            self.assertEqual(loc.config_path.read_bytes(), corrupt_v1)
            self.assertEqual([p.name for p in data_dir.iterdir()], ["config.json"])

    def test_inspect_config_readonly_never_modifies_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cfg_path = root / "config.json"

            # Missing file -> defaults without creating anything.
            cfg, reason = inspect_config_readonly(cfg_path)
            self.assertEqual(cfg, AppConfig())
            self.assertIsNone(reason)
            self.assertFalse(cfg_path.exists())

            # Valid v1 -> parsed in memory without rewriting on disk.
            v1_raw = b'{"version": 1, "download": {"dir": "custom-dl"}}'
            cfg_path.write_bytes(v1_raw)
            cfg, reason = inspect_config_readonly(cfg_path)
            self.assertIsNotNone(cfg)
            assert cfg is not None
            self.assertEqual(cfg.download.dir, "custom-dl")
            self.assertIsNone(reason)
            self.assertEqual(cfg_path.read_bytes(), v1_raw)

            # Corrupt JSON -> returns error reason and leaves file untouched.
            cfg_path.write_bytes(b"{broken")
            cfg, reason = inspect_config_readonly(cfg_path)
            self.assertIsNone(cfg)
            self.assertEqual(reason, "配置文件格式错误")
            self.assertEqual(cfg_path.read_bytes(), b"{broken")

            # Higher version -> returns unsupported version reason.
            cfg_path.write_bytes(b'{"version": 9}')
            cfg, reason = inspect_config_readonly(cfg_path)
            self.assertIsNone(cfg)
            self.assertEqual(reason, "配置文件版本不受支持")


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
            log_path.mkdir(parents=True)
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
    def test_parse_cli_args_and_relaunch_normalization(self) -> None:
        self.assertEqual(parse_cli_args([]).mode, "run")
        self.assertEqual(parse_cli_args(["-v"]).mode, "version")
        self.assertEqual(parse_cli_args(["--version"]).mode, "version")
        self.assertEqual(parse_cli_args(["-h"]).mode, "help")
        self.assertEqual(parse_cli_args(["--help"]).mode, "help")
        self.assertEqual(parse_cli_args(["--paths"]).mode, "paths")

        opts = parse_cli_args(["--data-dir", "./isolated", "--paths"])
        self.assertEqual(opts.mode, "paths")
        self.assertEqual(opts.data_dir, "./isolated")

        opts_eq = parse_cli_args(["--data-dir=./isolated"])
        self.assertEqual(opts_eq.mode, "run")
        self.assertEqual(opts_eq.data_dir, "./isolated")

        with tempfile.TemporaryDirectory() as tmp:
            cwd = Path(tmp)
            normalized = normalize_data_dir_for_relaunch("./rel-dir", cwd=cwd)
            self.assertEqual(normalized, os.path.abspath(os.path.join(str(cwd), "./rel-dir")))
            self.assertEqual(normalize_data_dir_for_relaunch("~/keep-tilde", cwd=cwd), "~/keep-tilde")

        for bad in (
            ["--unknown-flag"],
            ["--data-dir"],
            ["--data-dir="],
            ["--data-dir", "a", "--data-dir", "b"],
            ["--version", "--paths"],
            ["--data-dir", "a", "--smoke-test"],
            ["--data-dir", "a", "--version"],
        ):
            with self.subTest(bad=bad):
                with self.assertRaises(CliArgumentError):
                    parse_cli_args(bad)

    def test_version_help_and_paths_have_zero_side_effects(self) -> None:
        pyproject = tomllib.loads((Path(__file__).resolve().parents[1] / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertEqual(__version__, str(pyproject["project"]["version"]))

        for flag in ("--version", "-v"):
            stdout_buf = io.StringIO()
            with patch.object(sys, "argv", ["wechat-channels-downloader", flag]), contextlib.redirect_stdout(stdout_buf):
                cli_main.main()
            self.assertEqual(stdout_buf.getvalue().strip(), f"wechat-channels-downloader {__version__}")

        for flag in ("--help", "-h"):
            help_buf = io.StringIO()
            with patch.object(sys, "argv", ["wechat-channels-downloader", flag]), contextlib.redirect_stdout(help_buf):
                cli_main.main()
            self.assertIn("--paths", help_buf.getvalue())
            self.assertIn("--data-dir", help_buf.getvalue())

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "fresh-data"
            paths_buf = io.StringIO()
            with (
                patch.object(sys, "argv", ["wechat-channels-downloader", "--data-dir", str(target), "--paths"]),
                patch("downloader.appearance.refresh_desktop_icon", side_effect=AssertionError("must not refresh desktop icon")),
                contextlib.redirect_stdout(paths_buf),
            ):
                cli_main.main()
            output = paths_buf.getvalue()
            self.assertIn("程序目录：", output)
            self.assertIn(f"数据目录：{target.resolve()}", output)
            self.assertIn(f"配置文件：{target.resolve() / 'config.json'}", output)
            self.assertIn(f"运行日志：{target.resolve() / 'logs' / 'app.log'}", output)
            self.assertIn(f"下载目录：{target.resolve() / 'downloads'}", output)
            # Zero side effects: nothing created on disk.
            self.assertFalse(target.exists())

    def test_paths_reports_malformed_or_unsupported_config_without_misreporting_default(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data_dir = root / "data"
            data_dir.mkdir()
            config_file = data_dir / "config.json"
            config_file.write_text("{corrupt", encoding="utf-8")

            paths_buf = io.StringIO()
            with (
                patch.object(sys, "argv", ["wechat-channels-downloader", "--data-dir", str(data_dir), "--paths"]),
                contextlib.redirect_stdout(paths_buf),
            ):
                cli_main.main()
            output = paths_buf.getvalue()
            self.assertIn(f"数据目录：{data_dir.resolve()}", output)
            self.assertIn(f"配置文件：{config_file.resolve()}", output)
            self.assertIn("下载目录：无法确定（配置文件格式错误）", output)
            self.assertNotIn(str(data_dir.resolve() / "downloads"), output)
            self.assertEqual(config_file.read_text(encoding="utf-8"), "{corrupt")

            # Unsupported higher version also marks reason clearly without modifying file.
            config_file.write_text('{"version": 99}', encoding="utf-8")
            paths_buf2 = io.StringIO()
            with (
                patch.object(sys, "argv", ["wechat-channels-downloader", "--data-dir", str(data_dir), "--paths"]),
                contextlib.redirect_stdout(paths_buf2),
            ):
                cli_main.main()
            self.assertIn("下载目录：无法确定（配置文件版本不受支持）", paths_buf2.getvalue())

            # Valid v1 config shows custom download dir without upgrading config.json.
            v1_raw = '{"version": 1, "download": {"dir": "videos"}}'
            config_file.write_text(v1_raw, encoding="utf-8")
            paths_buf3 = io.StringIO()
            with (
                patch.object(sys, "argv", ["wechat-channels-downloader", "--data-dir", str(data_dir), "--paths"]),
                contextlib.redirect_stdout(paths_buf3),
            ):
                cli_main.main()
            self.assertIn(f"下载目录：{data_dir.resolve() / 'videos'}", paths_buf3.getvalue())
            self.assertEqual(config_file.read_text(encoding="utf-8"), v1_raw)

    def test_startup_exits_nonzero_on_corrupt_config_without_overwriting(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data_dir = root / "data"
            data_dir.mkdir()
            config_file = data_dir / "config.json"
            config_file.write_text("{corrupt", encoding="utf-8")
            err_buf = io.StringIO()
            with (
                patch.object(sys, "argv", ["wechat-channels-downloader", "--data-dir", str(data_dir)]),
                contextlib.redirect_stderr(err_buf),
                self.assertRaises(SystemExit) as exit_err,
            ):
                cli_main.main()
            self.assertEqual(exit_err.exception.code, 1)
            self.assertEqual(config_file.read_text(encoding="utf-8"), "{corrupt")
            self.assertIn("config.json", err_buf.getvalue())

    def test_startup_exits_cleanly_when_same_data_dir_is_locked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data_dir = root / "locked-data"
            loc = DataLocation(root=data_dir, program_dir=root)
            err_buf = io.StringIO()
            with SingleInstanceLock(loc):
                with (
                    patch.object(sys, "argv", ["wechat-channels-downloader", "--data-dir", str(data_dir)]),
                    contextlib.redirect_stderr(err_buf),
                    self.assertRaises(SystemExit) as exit_err,
                ):
                    cli_main.main()
            self.assertEqual(exit_err.exception.code, 1)
            self.assertIn("已有运行中", err_buf.getvalue())

    def test_startup_emits_windows_outside_home_warning_without_blocking(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            home = root / "home"
            home.mkdir()
            outside = root / "outside-data"
            err_buf = io.StringIO()
            captured: dict[str, object] = {}

            def fake_run(**kwargs: object) -> None:
                captured.update(kwargs)

            original_warning = data_dir_outside_home_warning
            with (
                patch.object(sys, "argv", ["wechat-channels-downloader", "--data-dir", str(outside)]),
                patch("pathlib.Path.home", return_value=home),
                patch(
                    "downloader.paths.data_dir_outside_home_warning",
                    side_effect=lambda loc, **kw: original_warning(loc, home=home, platform_name="win32"),
                ),
                patch("downloader.app.main", side_effect=fake_run),
                contextlib.redirect_stderr(err_buf),
            ):
                cli_main.main()
            self.assertIn("用户主目录之外", err_buf.getvalue())
            self.assertIn("用户主目录之外", str(captured.get("startup_warning", "")))

    def test_unknown_flag_exits_2(self) -> None:
        err_buf = io.StringIO()
        with (
            patch.object(sys, "argv", ["wechat-channels-downloader", "--unknown-flag"]),
            contextlib.redirect_stderr(err_buf),
            self.assertRaises(SystemExit) as exit_err,
        ):
            cli_main.main()
        self.assertEqual(exit_err.exception.code, 2)
        self.assertIn("不支持的参数", err_buf.getvalue())


if __name__ == "__main__":
    unittest.main()
