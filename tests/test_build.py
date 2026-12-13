import plistlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from scripts.check_install import _verify_archive_has_no_data_dir
from scripts.build import (
    _publish_stage,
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

    def test_publish_restores_old_output_on_swap_failure_and_replaces_entire_dist_on_success(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dist, stage = root / "dist", root / ".dist-stage-test"
            dist.mkdir()
            stage.mkdir()
            (dist / "old.zip").write_bytes(b"previous")
            (dist / "data").mkdir()
            (dist / "data" / "legacy.json").write_text("legacy", encoding="utf-8")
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

    def test_flat_archive_excludes_data_dir_and_uses_unified_platform_tags(self) -> None:
        self.assertEqual(platform_tag("Windows", "AMD64"), "windows-x86_64")
        self.assertEqual(platform_tag("Darwin", "arm64"), "macos-arm64")
        self.assertEqual(platform_tag("Darwin", "x86_64"), "macos-x86_64")
        self.assertEqual(platform_tag("Linux", "x86_64"), "linux-x86_64")
        self.assertTrue(read_project_version())

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pkg = root / "pkg"
            (pkg / "_internal").mkdir(parents=True)
            (pkg / "data").mkdir()
            (pkg / "wechat-channels-downloader.exe").write_bytes(b"exe")
            (pkg / "wechat-channels-downloader").write_bytes(b"bin")
            (pkg / "_internal" / "dep.txt").write_text("ok", encoding="utf-8")

            zip_path = root / "test.zip"
            zip_members = write_flat_archive(pkg, zip_path, "windows")
            validate_archive_members(zip_members, "wechat-channels-downloader.exe")
            _verify_archive_has_no_data_dir(zip_path)
            self.assertNotIn("data/", zip_members)
            self.assertNotIn("data", zip_members)
            self.assertIn("wechat-channels-downloader.exe", zip_members)

            tar_path = root / "test.tar.gz"
            tar_members = write_flat_archive(pkg, tar_path, "linux")
            validate_archive_members(tar_members, "wechat-channels-downloader")
            _verify_archive_has_no_data_dir(tar_path)
            self.assertNotIn("data", tar_members)
            self.assertNotIn("data/", tar_members)
            self.assertIn("wechat-channels-downloader", tar_members)

            import zipfile

            bad_zip = root / "bad.zip"
            with zipfile.ZipFile(bad_zip, "w") as zipped:
                zipped.writestr("data/", "")
                zipped.writestr("wechat-channels-downloader.exe", b"exe")
            with self.assertRaises(SystemExit):
                _verify_archive_has_no_data_dir(bad_zip)

        for bad_members in (
            ["data/", "wechat-channels-downloader.exe"],
            ["data", "wechat-channels-downloader.exe"],
            ["data/session.json", "wechat-channels-downloader.exe"],
            ["wechat-channels-downloader/wechat-channels-downloader.exe"],
            ["downloads/a.mp4", "wechat-channels-downloader.exe"],
        ):
            with self.subTest(bad_members=bad_members):
                with self.assertRaises(SystemExit):
                    validate_archive_members(bad_members, "wechat-channels-downloader.exe")
