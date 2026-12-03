#!/usr/bin/env sh
set -eu

REPO="${WCD_REPO:-muzijin701/wechat-channels-downloader}"
INSTALL_DIR="${WCD_INSTALL_DIR:-$HOME/.local/share/wechat-channels-downloader}"
BIN_DIR="${WCD_BIN_DIR:-$HOME/.local/bin}"
LOCAL_ARCHIVE="${WCD_ARCHIVE:-}"
NO_MODIFY_PATH="${WCD_NO_MODIFY_PATH:-0}"

OS_RAW="$(uname -s)"
case "$OS_RAW" in
  Darwin) OS="macos" ;;
  Linux) OS="linux" ;;
  *)
    echo "Error: Unsupported OS '$OS_RAW'." >&2
    exit 1
    ;;
esac

ARCH_RAW="$(uname -m)"
case "$ARCH_RAW" in
  x86_64|amd64) ARCH="x86_64" ;;
  arm64|aarch64) ARCH="arm64" ;;
  *)
    echo "Error: Unsupported architecture '$ARCH_RAW'." >&2
    exit 1
    ;;
esac

if [ "$OS" = "linux" ] && [ "$ARCH" != "x86_64" ]; then
  echo "Error: Linux releases are currently only built for x86_64 (detected '$ARCH_RAW')." >&2
  exit 1
fi

TMP_DIR="$(mktemp -d)"
cleanup() {
  rm -rf "$TMP_DIR"
}
trap cleanup EXIT

if [ -n "$LOCAL_ARCHIVE" ]; then
  ARCHIVE_PATH="$LOCAL_ARCHIVE"
else
  API_URL="https://api.github.com/repos/$REPO/releases/latest"
  RELEASE_JSON="$TMP_DIR/release.json"
  echo "Fetching latest release metadata from $REPO..."
  curl -fsSL "$API_URL" -o "$RELEASE_JSON"

  ASSET_URL="$(grep -Eo "https://[^\"]+-${OS}-${ARCH}\.tar\.gz" "$RELEASE_JSON" | head -n 1 || true)"
  SUMS_URL="$(grep -Eo 'https://[^"]+/SHA256SUMS\.txt' "$RELEASE_JSON" | head -n 1 || true)"
  if [ -z "$ASSET_URL" ]; then
    echo "Error: Could not find a release asset for ${OS}-${ARCH} in $REPO." >&2
    exit 1
  fi
  if [ -z "$SUMS_URL" ]; then
    echo "Error: Could not find SHA256SUMS.txt in latest release of $REPO." >&2
    exit 1
  fi

  ARCHIVE_PATH="$TMP_DIR/wechat-channels-downloader.tar.gz"
  SUMS_PATH="$TMP_DIR/SHA256SUMS.txt"
  echo "Downloading $ASSET_URL..."
  curl -fsSL "$ASSET_URL" -o "$ARCHIVE_PATH"
  curl -fsSL "$SUMS_URL" -o "$SUMS_PATH"

  ASSET_NAME="${ASSET_URL##*/}"
  EXPECTED_HASH="$(awk -v target="$ASSET_NAME" '$2 == target || $2 == "*" target { print $1; exit }' "$SUMS_PATH" | tr '[:upper:]' '[:lower:]')"
  if [ -z "$EXPECTED_HASH" ]; then
    echo "Error: Checksum entry for '$ASSET_NAME' not found in SHA256SUMS.txt." >&2
    exit 1
  fi

  if command -v sha256sum >/dev/null 2>&1; then
    ACTUAL_HASH="$(sha256sum "$ARCHIVE_PATH" | awk '{print $1}' | tr '[:upper:]' '[:lower:]')"
  elif command -v shasum >/dev/null 2>&1; then
    ACTUAL_HASH="$(shasum -a 256 "$ARCHIVE_PATH" | awk '{print $1}' | tr '[:upper:]' '[:lower:]')"
  else
    echo "Error: Neither sha256sum nor shasum is available to verify archive checksum." >&2
    exit 1
  fi

  if [ "$ACTUAL_HASH" != "$EXPECTED_HASH" ]; then
    echo "Error: SHA256 verification failed for $ASSET_NAME (expected $EXPECTED_HASH, got $ACTUAL_HASH)." >&2
    exit 1
  fi
  echo "Verified SHA256 checksum."
fi

UNPACK_DIR="$TMP_DIR/unpacked"
mkdir -p "$UNPACK_DIR"
tar -xzf "$ARCHIVE_PATH" -C "$UNPACK_DIR"
if [ -d "$UNPACK_DIR/wechat-channels-downloader" ] && [ ! -f "$UNPACK_DIR/wechat-channels-downloader" ]; then
  SRC_DIR="$UNPACK_DIR/wechat-channels-downloader"
else
  SRC_DIR="$UNPACK_DIR"
fi

# Remove bundled portable data/ (and portable Linux .desktop) so installed binaries use ~/.wechat-channels-downloader.
rm -rf "$SRC_DIR/data"
rm -f "$SRC_DIR/wechat-channels-downloader.desktop"

if [ ! -f "$SRC_DIR/wechat-channels-downloader" ]; then
  echo "Error: Archive verification failed: wechat-channels-downloader executable not found." >&2
  exit 1
fi
[ -f "$SRC_DIR/.wechat-channels-downloader-install" ] || printf '%s\n' "wechat-channels-downloader" > "$SRC_DIR/.wechat-channels-downloader-install"

INSTALL_NAME="$(basename -- "$INSTALL_DIR")"
case "$INSTALL_NAME" in
  /|.|..)
    echo "Error: Use a dedicated installation subdirectory." >&2
    exit 1
    ;;
esac
PARENT_DIR="$(dirname -- "$INSTALL_DIR")"
mkdir -p -- "$PARENT_DIR" "$BIN_DIR"
PARENT_DIR="$(cd -- "$PARENT_DIR" && pwd -P)"
INSTALL_DIR="${PARENT_DIR%/}/$INSTALL_NAME"

for link in "$BIN_DIR/wechat-channels-downloader" "$BIN_DIR/wcd"; do
  if [ -d "$link" ] && [ ! -L "$link" ]; then
    echo "Error: Cannot replace directory '$link' with a symlink." >&2
    exit 1
  fi
done

BACKUP_DIR=""
if [ -e "$INSTALL_DIR" ] || [ -L "$INSTALL_DIR" ]; then
  if [ ! -d "$INSTALL_DIR" ] || [ -L "$INSTALL_DIR" ]; then
    echo "Error: Install path '$INSTALL_DIR' must be a directory that is not a link." >&2
    exit 1
  fi
  for entry in "$INSTALL_DIR"/* "$INSTALL_DIR"/.*; do
    [ -e "$entry" ] || [ -L "$entry" ] || continue
    base="$(basename "$entry")"
    case "$base" in
      .|..|wechat-channels-downloader|wechat-channels-downloader.app|_internal|README.md|README.en.md|.wechat-channels-downloader-install) ;;
      *)
        echo "Error: Refusing to overwrite directory '$INSTALL_DIR' containing unrelated entry '$base'. Use a dedicated subdirectory." >&2
        exit 1
        ;;
    esac
  done
  BACKUP_DIR="${INSTALL_DIR}.bak.$$"
  if [ -e "$BACKUP_DIR" ] || [ -L "$BACKUP_DIR" ] || ! mv "$INSTALL_DIR" "$BACKUP_DIR"; then
    echo "Error: Could not move existing installation '$INSTALL_DIR' to '$BACKUP_DIR'." >&2
    exit 1
  fi
fi

INSTALL_CREATED=0
restore_backup() {
  if [ "$INSTALL_CREATED" = "1" ]; then
    rm -rf "$INSTALL_DIR" || return 1
  fi
  if [ -n "$BACKUP_DIR" ]; then
    if [ -e "$INSTALL_DIR" ] || [ -L "$INSTALL_DIR" ]; then
      return 1
    fi
    mv "$BACKUP_DIR" "$INSTALL_DIR" || return 1
  fi
}

if mkdir "$INSTALL_DIR"; then
  INSTALL_CREATED=1
fi
if [ "$INSTALL_CREATED" = "0" ] ||
   ! cp -RP "$SRC_DIR"/. "$INSTALL_DIR"/ ||
   ! chmod +x "$INSTALL_DIR/wechat-channels-downloader" ||
   ! ln -snf "$INSTALL_DIR/wechat-channels-downloader" "$BIN_DIR/wechat-channels-downloader" ||
   ! ln -snf "$INSTALL_DIR/wechat-channels-downloader" "$BIN_DIR/wcd"; then
  echo "Error: Failed to install into '$INSTALL_DIR'." >&2
  if ! restore_backup; then
    echo "Error: Could not restore '$INSTALL_DIR'. Backup directory: '$BACKUP_DIR'." >&2
  fi
  exit 1
fi
if [ -n "$BACKUP_DIR" ]; then
  rm -rf "$BACKUP_DIR"
fi

if [ "$NO_MODIFY_PATH" != "1" ]; then
  case ":${PATH}:" in
    *":${BIN_DIR}:"*) ;;
    *)
      echo "Note: Add '$BIN_DIR' to your PATH (e.g., export PATH=\"$BIN_DIR:\$PATH\")."
      ;;
  esac
fi

echo "Installed wechat-channels-downloader successfully!"
echo "Program directory: $INSTALL_DIR"
echo "Data directory:    $HOME/.wechat-channels-downloader"
echo "Run: $BIN_DIR/wechat-channels-downloader (or short alias: $BIN_DIR/wcd)"
