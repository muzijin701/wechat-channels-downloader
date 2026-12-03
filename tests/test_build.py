import plistlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from scripts.build import (
    _publish_stage,
    _require_replaceable_dist,
    create_launcher,
    main,
    platform_tag,
    read_project_version,
    validate_archive_members,
    write_flat_archive,
)


class BuildTests(unittest.TestCase):
    def test_platform_launchers_include_icons_and_keep_the_terminal_entry(self) -> None:
        with tempfile.TemporaryDirectory(prefix="图标 ' % ") as directory:
            root = Path(directory)
            for system in ("darwin", "linux"):
                package = root / system
                package.mkdir()
                create_launcher(package, system, published_package=root / "dist" / system)
            contents = root / "darwin" / "wechat-channels-downloader.app" / "Contents"
            with (contents / "Info.plist").open("rb") as file:
                info = plistlib.load(file)
            self.assertEqual(info["CFBundleExecutable"], "launch")
            self.assertEqual(info["CFBundlePackageType"], "APPL")
            with Image.open(contents / "Resources" / info["CFBundleIconFile"]) as icon:
                self.assertEqual(icon.size, (1024, 1024))
                icon.verify()
            launcher = (contents / "MacOS" / "launch").read_text(encoding="utf-8")
            self.assertIn('"$contents/Resources/launch.applescript" "$package"', launcher)
            self.assertIn("quoted form of packagePath", (contents / "Resources" / "launch.applescript").read_text())
            desktop = (root / "linux" / "wechat-channels-downloader.desktop").read_text(encoding="utf-8")
            self.assertIn("Icon=" + str((root / "dist" / "linux").resolve()).replace("\\", "\\\\"), desktop)
            self.assertNotIn("Icon=" + str((root / "linux").resolve()).replace("\\", "\\\\"), desktop)
            self.assertIn("Terminal=true", desktop)
            self.assertIn(" sh %k", desktop)

    def test_rebuild_refuses_to_overwrite_portable_user_data(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "scripts").mkdir()
            (root / "downloader").mkdir()
            repo_root = Path(__file__).resolve().parents[1]
            shutil.copy2(repo_root / "scripts" / "build.py", root / "scripts" / "build.py")
            shutil.copy2(repo_root / "pyproject.toml", root / "pyproject.toml")
            shutil.copy2(repo_root / "downloader" / "__init__.py", root / "downloader" / "__init__.py")
            shutil.copy2(repo_root / "downloader" / "paths.py", root / "downloader" / "paths.py")
            package = root / "dist" / "wechat-channels-downloader"
            (package / "data").mkdir(parents=True)
            (package / "downloads").mkdir()
            (package / "data" / "session.json").write_bytes(b"preserve-session")
            (package / "downloads" / "video.mp4").write_bytes(b"preserve-download")
            result = subprocess.run([sys.executable, str(root / "scripts" / "build.py")],
                                    cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
            self.assertNotEqual(result.returncode, 0)
            output = result.stdout + result.stderr
            self.assertTrue("拒绝覆盖" in output or r"\u62d2\u7edd\u8986\u76d6" in output, output)
            self.assertEqual((package / "data" / "session.json").read_bytes(), b"preserve-session")
            self.assertEqual((package / "downloads" / "video.mp4").read_bytes(), b"preserve-download")

    def test_dist_does_not_replace_legacy_nested_or_direct_portable_data(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dist = root / "dist"
            for package in (dist / "legacy" / "old-version", dist):
                data = package / "data"
                data.mkdir(parents=True)
                stored = data / "settings.json"
                stored.write_text("preserve", encoding="utf-8")
                try:
                    with self.assertRaises(SystemExit):
                        _require_replaceable_dist(dist)
                    self.assertEqual(stored.read_text(encoding="utf-8"), "preserve")
                finally:
                    stored.unlink()
            detected_link = dist / "legacy" / "old-version" / "data"
            with (
                patch("scripts.build.is_unsafe_link", side_effect=lambda path: path == detected_link),
                self.assertRaises(SystemExit),
            ):
                _require_replaceable_dist(dist)

    def test_build_failure_preserves_dist_and_cleans_stage(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dist = root / "dist"
            dist.mkdir()
            old = dist / "old.zip"
            old.write_bytes(b"old-built-artifact")

            def fail_build(stage: Path, output: Path, version: str) -> None:
                self.assertEqual(stage.parent, output.parent)
                (stage / "unfinished.zip").write_bytes(b"unfinished")
                raise RuntimeError("validation failed")

            with (
                patch("scripts.build.ROOT", root),
                patch("scripts.build.read_project_version", return_value="1.0"),
                patch("scripts.build.APP_VERSION", "1.0"),
                patch("scripts.build._build", side_effect=fail_build),
                self.assertRaisesRegex(RuntimeError, "validation failed"),
            ):
                main()
            self.assertEqual(old.read_bytes(), b"old-built-artifact")
            self.assertEqual(list(root.iterdir()), [dist])

    def test_publish_restores_old_output_on_swap_failure_and_excludes_stale_on_success(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dist, stage = root / "dist", root / ".dist-stage-test"
            dist.mkdir()
            stage.mkdir()
            (dist / "old.zip").write_bytes(b"previous")
            (dist / "SHA256SUMS.txt").write_text("old checksum", encoding="utf-8")
            (stage / "new.zip").write_bytes(b"new")
            (stage / "SHA256SUMS.txt").write_text("new checksum", encoding="utf-8")
            rename = Path.rename

            def fail_publish(path: Path, target: Path) -> Path:
                if path == stage:
                    raise OSError("cannot replace output")
                return rename(path, target)

            with patch.object(Path, "rename", fail_publish), self.assertRaisesRegex(OSError, "cannot replace"):
                _publish_stage(stage, dist)
            self.assertEqual((dist / "old.zip").read_bytes(), b"previous")
            self.assertEqual((dist / "SHA256SUMS.txt").read_text(encoding="utf-8"), "old checksum")
            _publish_stage(stage, dist)
            self.assertEqual({path.name for path in dist.iterdir()}, {"new.zip", "SHA256SUMS.txt"})
            self.assertEqual((dist / "SHA256SUMS.txt").read_text(encoding="utf-8"), "new checksum")
            self.assertEqual(list(root.iterdir()), [dist])

    def test_flat_archive_includes_only_empty_data_marker_and_unified_platform_tags(self) -> None:
        self.assertEqual(platform_tag("Windows", "AMD64"), "windows-x86_64")
        self.assertEqual(platform_tag("Darwin", "arm64"), "macos-arm64")
        self.assertEqual(platform_tag("Darwin", "x86_64"), "macos-x86_64")
        self.assertEqual(platform_tag("Linux", "x86_64"), "linux-x86_64")
        self.assertTrue(read_project_version())

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pkg = root / "pkg"
            (pkg / "_internal").mkdir(parents=True)
            (pkg / "wechat-channels-downloader.exe").write_bytes(b"exe")
            (pkg / "wechat-channels-downloader").write_bytes(b"bin")
            (pkg / "_internal" / "dep.txt").write_text("ok", encoding="utf-8")

            zip_path = root / "test.zip"
            zip_members = write_flat_archive(pkg, zip_path, "windows")
            validate_archive_members(zip_members, "wechat-channels-downloader.exe")
            self.assertIn("data/", zip_members)
            self.assertIn("wechat-channels-downloader.exe", zip_members)

            tar_path = root / "test.tar.gz"
            tar_members = write_flat_archive(pkg, tar_path, "linux")
            validate_archive_members(tar_members, "wechat-channels-downloader")
            self.assertIn("data", tar_members)
            self.assertIn("wechat-channels-downloader", tar_members)

        with self.assertRaises(SystemExit):
            validate_archive_members(["data/", "data/session.json", "wechat-channels-downloader.exe"], "wechat-channels-downloader.exe")
        with self.assertRaises(SystemExit):
            validate_archive_members(["wechat-channels-downloader/data/", "wechat-channels-downloader/wechat-channels-downloader.exe"], "wechat-channels-downloader.exe")
        with self.assertRaises(SystemExit):
            validate_archive_members(["data/", "downloads/a.mp4", "wechat-channels-downloader.exe"], "wechat-channels-downloader.exe")
