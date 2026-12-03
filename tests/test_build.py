import plistlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image
from tools.build import (
    create_launcher,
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
                create_launcher(package, system)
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
            self.assertIn("Icon=" + str((root / "linux").resolve()).replace("\\", "\\\\"), desktop)
            self.assertIn("Terminal=true", desktop)
            self.assertIn(" sh %k", desktop)

    def test_rebuild_refuses_to_overwrite_portable_user_data(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "tools").mkdir()
            (root / "downloader").mkdir()
            repo_root = Path(__file__).resolve().parents[1]
            shutil.copy2(repo_root / "tools" / "build.py", root / "tools" / "build.py")
            shutil.copy2(repo_root / "pyproject.toml", root / "pyproject.toml")
            shutil.copy2(repo_root / "downloader" / "__init__.py", root / "downloader" / "__init__.py")
            package = root / "dist" / "wechat-channels-downloader"
            (package / "data").mkdir(parents=True)
            (package / "downloads").mkdir()
            (package / "data" / "session.json").write_bytes(b"preserve-session")
            (package / "downloads" / "video.mp4").write_bytes(b"preserve-download")
            result = subprocess.run([sys.executable, str(root / "tools" / "build.py")],
                                    cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
            self.assertNotEqual(result.returncode, 0)
            output = result.stdout + result.stderr
            self.assertTrue("拒绝覆盖" in output or r"\u62d2\u7edd\u8986\u76d6" in output, output)
            self.assertEqual((package / "data" / "session.json").read_bytes(), b"preserve-session")
            self.assertEqual((package / "downloads" / "video.mp4").read_bytes(), b"preserve-download")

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
