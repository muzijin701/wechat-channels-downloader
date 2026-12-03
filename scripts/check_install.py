"""Check that installing and upgrading a built package preserves isolated user data."""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
NAME = "wechat-channels-downloader"
WINDOWS = sys.platform == "win32"
APP = f"{NAME}.exe" if WINDOWS else NAME


def main() -> None:
    extension = ".zip" if WINDOWS else ".tar.gz"
    archives = list((ROOT / "dist").glob(f"{NAME}-*{extension}"))
    if len(archives) != 1:
        raise SystemExit(f"Expected exactly one built {extension} archive, got {len(archives)}")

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
                raise SystemExit("Installed program must not keep bundled user data directories")
            if not marker.is_file() or marker.read_text(encoding="utf-8-sig").strip() != f"{NAME} {expected_version}":
                raise SystemExit("Installer did not replace the previous package")
            if config.read_text(encoding="utf-8") != '{"version": 1}' or (
                download.read_text(encoding="utf-8") != "keep this download"
            ):
                raise SystemExit("Installation modified existing user data")
            entry = dest / APP if WINDOWS else bin_dir / "wcd"
            version = subprocess.run(
                [str(entry), "--version"], cwd=temp, env=env, check=True,
                capture_output=True, text=True, encoding="utf-8", timeout=30,
            ).stdout.strip()
            if version != f"{NAME} {expected_version}":
                raise SystemExit(f"Unexpected installed version output: {version!r}")


if __name__ == "__main__":
    main()
