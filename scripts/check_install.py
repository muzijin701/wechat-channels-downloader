"""Check that the built archive omits `data/` and offline install/upgrade preserves user data."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = "wechat-channels-downloader"
WINDOWS = sys.platform == "win32"
APP = f"{NAME}.exe" if WINDOWS else NAME


def _verify_archive_has_no_data_dir(archive: Path) -> None:
    if archive.suffix == ".zip":
        with zipfile.ZipFile(archive) as zipped:
            members = zipped.namelist()
    else:
        with tarfile.open(archive) as tarred:
            members = tarred.getnames()
    normalized = [name.lstrip("./") for name in members]
    if any(name == "data" or name.startswith("data/") for name in normalized):
        raise SystemExit(f"Built archive {archive.name} must not bundle a data/ directory")
    if any(name == "downloads" or name.startswith("downloads/") for name in normalized):
        raise SystemExit(f"Built archive {archive.name} must not bundle a downloads/ directory")


def main() -> None:
    extension = ".zip" if WINDOWS else ".tar.gz"
    archives = list((ROOT / "dist").glob(f"{NAME}-*{extension}"))
    if len(archives) != 1:
        raise SystemExit(f"Expected exactly one built {extension} archive, got {len(archives)}")

    _verify_archive_has_no_data_dir(archives[0])

    with tempfile.TemporaryDirectory(prefix="wcd-install-smoke-") as directory:
        temp = Path(directory)
        home = temp / "home"
        data = home / f".{NAME}"
        downloads = data / "downloads"
        downloads.mkdir(parents=True)
        config = data / "config.json"
        config.write_text('{"version": 1}', encoding="utf-8")
        download = downloads / "sample.txt"
        download.write_text("keep this download", encoding="utf-8")

        dest = temp / "program"
        bin_dir = temp / "bin"
        env = {
            **os.environ,
            "HOME": str(home),
            "USERPROFILE": str(home),
            "TMP": str(temp),
            "TEMP": str(temp),
            "TMPDIR": str(temp),
            "WCD_INSTALL_DIR": str(dest),
            "WCD_BIN_DIR": str(bin_dir),
            "WCD_ARCHIVE": str(archives[0]),
            "WCD_NO_MODIFY_PATH": "1",
        }
        shell = shutil.which("pwsh") if WINDOWS else shutil.which("sh")
        if shell is None:
            raise SystemExit("Required installer shell is not available")
        command = (
            [shell, "-NoProfile", "-NonInteractive", "-File", str(ROOT / "install.ps1")]
            if WINDOWS
            else [shell, str(ROOT / "install.sh")]
        )
        expected_version = archives[0].name.removeprefix(f"{NAME}-").split(
            "-windows-" if WINDOWS else "-macos-" if sys.platform == "darwin" else "-linux-"
        )[0]
        marker = dest / f".{NAME}-install"

        for upgrade in (False, True):
            if upgrade:
                marker.write_text("previous installation", encoding="utf-8")
            subprocess.run(command, cwd=temp, env=env, check=True, timeout=120)
            if any(p.exists() or p.is_symlink() for p in (dest / "data", dest / "downloads")):
                raise SystemExit("Installed program must not contain data/ or downloads/ directories")
            if not marker.is_file() or marker.read_text(encoding="utf-8-sig").strip() != f"{NAME} {expected_version}":
                raise SystemExit("Installer did not replace the previous package")
            if config.read_text(encoding="utf-8") != '{"version": 1}' or (
                download.read_text(encoding="utf-8") != "keep this download"
            ):
                raise SystemExit("Installation modified existing user data")
            entry = dest / APP if WINDOWS else bin_dir / "wcd"
            for flag in ("--version", "-v"):
                version = subprocess.run(
                    [str(entry), flag], cwd=temp, env=env, check=True,
                    capture_output=True, text=True, encoding="utf-8", timeout=30,
                ).stdout.strip()
                if version != f"{NAME} {expected_version}":
                    raise SystemExit(f"Unexpected installed {flag} output: {version!r}")
            paths_out = subprocess.run(
                [str(entry), "--paths"], cwd=temp, env=env, check=True,
                capture_output=True, text=True, encoding="utf-8", timeout=30,
            ).stdout
            for expected_label in ("程序目录：", "数据目录：", "配置文件：", "运行日志：", "下载目录："):
                if expected_label not in paths_out:
                    raise SystemExit(f"Missing {expected_label!r} in --paths output: {paths_out!r}")
            if str(data.resolve()) not in paths_out:
                raise SystemExit(f"Expected data directory {data.resolve()} in --paths output: {paths_out!r}")
            # Read-only queries must not upgrade or modify existing v1 config.json.
            if config.read_text(encoding="utf-8") != '{"version": 1}':
                raise SystemExit("Read-only CLI query modified existing config.json")


if __name__ == "__main__":
    main()
