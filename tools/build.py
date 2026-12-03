"""Build one platform's flat portable package, verify it offline, and write SHA256SUMS.txt."""

from __future__ import annotations

import hashlib
import os
import platform
import plistlib
import re
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
import tomllib
import zipfile
from pathlib import Path
from urllib.parse import quote

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from downloader import __version__ as APP_VERSION

NAME = "wechat-channels-downloader"
INSTALL_MARKER = ".wechat-channels-downloader-install"


def read_project_version(root: Path = ROOT) -> str:
    data = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    return str(data["project"]["version"])


def platform_tag(system_name: str | None = None, machine_name: str | None = None) -> str:
    sys_name = (system_name or platform.system()).lower()
    if sys_name == "darwin":
        sys_name = "macos"
    machine = (machine_name or platform.machine()).lower()
    arch_map = {"amd64": "x86_64", "x86_64": "x86_64", "arm64": "arm64", "aarch64": "arm64"}
    arch = arch_map.get(machine, machine)
    return f"{sys_name}-{arch}"


def _has_existing_user_data(package: Path) -> bool:
    if package.is_symlink():
        return True
    downloads = package / "downloads"
    if os.path.lexists(downloads):
        return True
    data_dir = package / "data"
    if os.path.lexists(data_dir):
        if data_dir.is_symlink() or not data_dir.is_dir():
            return True
        if any(data_dir.iterdir()):
            return True
    return False


def _write_sha256sums(dist_dir: Path, archive_path: Path, version: str) -> Path:
    digest = hashlib.sha256(archive_path.read_bytes()).hexdigest()
    sums_path = dist_dir / "SHA256SUMS.txt"
    prefix = f"{NAME}-{version}-"
    existing: list[str] = []
    if sums_path.is_file():
        for line in sums_path.read_text(encoding="utf-8").splitlines():
            parts = line.strip().split("  ", 1)
            if len(parts) != 2:
                continue
            name = parts[1]
            if name != archive_path.name and name.startswith(prefix) and (dist_dir / name).is_file():
                existing.append(line.strip())
    existing.append(f"{digest}  {archive_path.name}")
    sums_path.write_text("\n".join(sorted(existing)) + "\n", encoding="utf-8")
    return sums_path


def create_launcher(package: Path, system: str) -> None:
    if system == "darwin":
        contents = package / f"{NAME}.app" / "Contents"
        (contents / "MacOS").mkdir(parents=True)
        (contents / "Resources").mkdir()
        with (contents / "Info.plist").open("wb") as file:
            plistlib.dump({"CFBundleName": NAME, "CFBundleDisplayName": "微信视频号下载",
                          "CFBundleIdentifier": "io.github.MuZiJin701.wechat-channels-downloader",
                          "CFBundlePackageType": "APPL", "CFBundleExecutable": "launch",
                          "CFBundleIconFile": "logo.icns", "CFBundleVersion": "1",
                          "LSMinimumSystemVersion": "14.0", "NSHighResolutionCapable": True,
                          "NSAppleEventsUsageDescription": "打开终端运行微信视频号下载。"}, file)
        shutil.copy2(ROOT / "downloader" / "assets" / "logo.icns", contents / "Resources" / "logo.icns")
        script = contents / "Resources" / "launch.applescript"
        script.write_text('on run argv\n'
                          '  set packagePath to item 1 of argv\n'
                          '  tell application "Terminal"\n'
                          '    do script ("cd " & quoted form of packagePath & " && exec ./wechat-channels-downloader")\n'
                          '    activate\n'
                          '  end tell\n'
                          'end run\n', encoding="utf-8")
        launcher = contents / "MacOS" / "launch"
        launcher.write_text('#!/bin/sh\nset -eu\n'
                            'contents=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)\n'
                            'package=$(CDPATH= cd -- "$contents/../.." && pwd)\n'
                            'exec /usr/bin/osascript "$contents/Resources/launch.applescript" "$package"\n', encoding="utf-8")
        launcher.chmod(0o755)
        if sys.platform == "darwin":
            subprocess.run(["/bin/sh", "-n", str(launcher)], check=True)
            with tempfile.TemporaryDirectory() as directory:
                subprocess.run(["/usr/bin/osacompile", "-o", str(Path(directory) / "launch.scpt"), str(script)], check=True)
    elif system == "linux":
        shell = 'exec "$(dirname "$1")/wechat-channels-downloader"'
        argument = '"' + re.sub(r'(["`$\\])', r'\\\1', shell).replace("\\", "\\\\") + '"'
        launcher = package / f"{NAME}.desktop"
        icon = str(package.resolve() / "_internal" / "downloader" / "assets" / "logo.png")
        icon = icon.replace("\\", "\\\\").replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t")
        launcher.write_text("[Desktop Entry]\nType=Application\nName=微信视频号下载\nTerminal=true\n"
                            + f"Icon={icon}\nExec=sh -c {argument} sh %k\n", encoding="utf-8")
        launcher.chmod(0o755)


def write_flat_archive(package: Path, archive_path: Path, system: str) -> list[str]:
    """Package `package` contents flat at archive root with an empty `data/` marker directory."""
    if system == "windows":
        with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as zipped:
            zipped.writestr(zipfile.ZipInfo("data/"), "")
            for item in sorted(package.rglob("*")):
                rel = item.relative_to(package)
                if rel.parts[0] in ("data", "downloads"):
                    continue
                if item.is_file():
                    zipped.write(item, arcname=rel.as_posix())
        with zipfile.ZipFile(archive_path) as zipped:
            return zipped.namelist()

    with tarfile.open(archive_path, "w:gz") as tarred:
        data_info = tarfile.TarInfo("data")
        data_info.type = tarfile.DIRTYPE
        data_info.mode = 0o755
        tarred.addfile(data_info)
        for entry in sorted(package.iterdir()):
            if entry.name in ("data", "downloads"):
                continue
            tarred.add(entry, arcname=entry.name)
    with tarfile.open(archive_path) as tarred:
        return tarred.getnames()


def validate_archive_members(members: list[str], binary_name: str) -> None:
    normalized = [name.lstrip("./") for name in members]
    has_empty_data = any(name in ("data", "data/") for name in normalized)
    if not has_empty_data:
        raise SystemExit("归档缺少空的便携 data/ 目录标记。")
    if any(name.startswith("data/") and name != "data/" for name in normalized):
        raise SystemExit("归档中的 data/ 目录不为空，已拒绝发布包含用户数据的归档。")
    if any(name == "downloads" or name.startswith("downloads/") for name in normalized):
        raise SystemExit("归档包含 downloads/ 目录，已拒绝发布包含用户数据的归档。")
    if binary_name not in normalized:
        raise SystemExit(f"归档未采用平铺布局：根目录缺少 {binary_name}。")
    if any(name.startswith(f"{NAME}/") for name in normalized):
        raise SystemExit("归档包含多余顶层目录，违反平铺归档约定。")


def main() -> None:
    version = read_project_version(ROOT)
    if version != APP_VERSION:
        raise SystemExit(f"版本号不一致：pyproject.toml={version}，downloader.__version__={APP_VERSION}")

    package = ROOT / "dist" / NAME
    if _has_existing_user_data(package):
        raise SystemExit("拒绝覆盖包含便携数据的输出目录；请先将现有程序及 data/downloads 整体移到其他位置。")

    subprocess.run([sys.executable, "-m", "playwright", "install", "--no-shell", "chromium"], cwd=ROOT, check=True)
    with sync_playwright() as playwright:
        executable = Path(playwright.chromium.executable_path)
    browser = next(path for path in executable.parents if re.fullmatch(r"chromium-\d+", path.name))
    assert executable.is_file(), "Managed Chromium is missing"
    browser_arguments = [] if sys.platform == "darwin" else [
        "--add-data", f"{browser}{os.pathsep}browsers/{browser.name}"]
    command = [
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--onedir", "--name", NAME,
        "--distpath", str(ROOT / "dist"), "--workpath", str(ROOT / "build" / "pyinstaller"),
        "--specpath", str(ROOT / "build"), "--collect-all", "textual", "--collect-all", "playwright",
        "--recursive-copy-metadata", "textual", "--recursive-copy-metadata", "playwright",
        "--recursive-copy-metadata", "httpx", "--recursive-copy-metadata", "pillow",
        "--add-data", f"{ROOT / 'downloader' / 'assets'}{os.pathsep}downloader/assets",
        *browser_arguments, str(ROOT / "main.py"),
    ]
    if sys.platform == "win32":
        command = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--distpath", str(ROOT / "dist"),
                   "--workpath", str(ROOT / "build" / "pyinstaller"), str(ROOT / "tools" / "windows.spec")]
    subprocess.run(command, cwd=ROOT, check=True)
    if sys.platform == "darwin":
        # Preserve Chromium's signed app bundle and framework symlinks without PyInstaller rewriting its binaries.
        shutil.copytree(browser, package / "_internal" / "browsers" / browser.name, symlinks=True)
    for document in ("README.md", "README.en.md"):
        def package_link(match: re.Match[str]) -> str:
            target = match[1]
            if re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:|#", target) or target in ("README.md", "README.en.md"):
                return match[0]
            if target == "THIRD_PARTY_NOTICES.md":
                return "](_internal/THIRD_PARTY_NOTICES.md)"
            source = ROOT / target.split("#", 1)[0]
            assert source.exists(), "README link points to a missing source document"
            kind = "tree" if source.is_dir() else "blob"
            return f"](https://github.com/MuZiJin701/{NAME}/{kind}/main/{quote(target, safe='/#')})"

        readme = re.sub(r"\]\(([^)]+)\)", package_link, (ROOT / document).read_text(encoding="utf-8"))
        (package / document).write_text(readme, encoding="utf-8")
    shutil.copy2(ROOT / "THIRD_PARTY_NOTICES.md", package / "_internal" / "THIRD_PARTY_NOTICES.md")
    shutil.copytree(ROOT / "licenses", package / "_internal" / "licenses", dirs_exist_ok=True)
    (package / INSTALL_MARKER).write_text(f"{NAME} {version}\n", encoding="utf-8")

    system = platform.system().lower()
    create_launcher(package, system)
    binary = package / (NAME + (".exe" if system == "windows" else ""))
    if system == "windows":
        from xml.etree import ElementTree
        from PyInstaller.utils.win32.winmanifest import read_manifest_from_executable  # type: ignore[import-untyped]
        assert {path.name for path in package.glob("*.exe")} == {binary.name}, "Unexpected Windows entry"
        image = binary.read_bytes()
        header = struct.unpack_from("<I", image, 0x3c)[0]
        assert struct.unpack_from("<H", image, header + 24 + 68)[0] == 3, "Wrong Windows entry subsystem"
        manifest = ElementTree.fromstring(read_manifest_from_executable(str(binary)))
        policy = manifest.find(".//{http://schemas.microsoft.com/SMI/2024/WindowsSettings}consoleAllocationPolicy")
        assert policy is not None and policy.text == "detached", "Console allocation policy is missing"

    with tempfile.TemporaryDirectory() as working_directory:
        version_out = subprocess.run(
            [str(binary), "--version"], cwd=working_directory, check=True,
            capture_output=True, text=True, encoding="utf-8", timeout=30,
        )
        assert version_out.stdout.strip() == f"{NAME} {version}", f"Unexpected --version output: {version_out.stdout!r}"
        subprocess.run([str(binary), "--help"], cwd=working_directory, check=True,
                       capture_output=True, text=True, encoding="utf-8", timeout=30)
        subprocess.run([str(binary), "--smoke-test"], cwd=working_directory, check=True, timeout=120)
        if system == "windows":
            with tempfile.TemporaryDirectory(prefix="启动100% !' & ", dir=ROOT / "build") as directory:
                alias = Path(directory) / NAME
                shutil.copytree(package, alias, copy_function=os.link)
                subprocess.run([str(alias / binary.name), "--smoke-test"], cwd=working_directory,
                               check=True, timeout=120)
        if os.name == "posix":
            subprocess.run([sys.executable, str(ROOT / "tools" / "check_terminal.py"), str(binary)],
                           cwd=working_directory, check=True, timeout=90)

    assert not (package / "data").exists(), "Smoke check must not write data into package dir"
    assert not (package / "downloads").exists(), "Smoke check must not write downloads into package dir"
    assert {path.name for path in package.glob("*.md")} == {"README.md", "README.en.md"}, "Unexpected package documents"
    assert not (package / "docs").exists(), "Development documents must not be distributed"
    assert (package / "_internal" / "licenses").is_dir(), "Third-party licenses are missing"

    tag = platform_tag()
    ext = "zip" if system == "windows" else "tar.gz"
    archive_path = ROOT / "dist" / f"{NAME}-{version}-{tag}.{ext}"
    members = write_flat_archive(package, archive_path, system)
    try:
        validate_archive_members(members, binary.name)
    except BaseException:
        archive_path.unlink(missing_ok=True)
        raise

    # Create empty portable marker in unpacked dist/ for convenient local testing.
    (package / "data").mkdir(exist_ok=True)
    sums_path = _write_sha256sums(ROOT / "dist", archive_path, version)
    print(archive_path)
    print(sums_path)


if __name__ == "__main__":
    main()
