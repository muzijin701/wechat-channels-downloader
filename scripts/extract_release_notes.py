"""Extract bilingual GitHub Release notes from CHANGELOG.md and CHANGELOG.en.md."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

TAG_RE = re.compile(r"^v\d+\.\d+\.\d+(?:[-.][0-9A-Za-z.]+)?$")


def validate_tag(tag: str) -> str:
    cleaned = tag.strip()
    if not TAG_RE.fullmatch(cleaned):
        raise ValueError(f"Invalid release tag: {tag!r}")
    return cleaned


def extract_section(path: Path, tag: str) -> str:
    tag = validate_tag(tag)
    if not path.is_file():
        raise ValueError(f"Missing changelog file: {path}")
    text = path.read_text(encoding="utf-8")
    version = tag.removeprefix("v")
    pattern = re.compile(
        rf"^##[ \t]+(?:{re.escape(tag)}(?:[ \t]+\([^)]+\))?|\[v?{re.escape(version)}\](?:[ \t]+-[ \t]+\S+)?)[ \t]*$",
        re.MULTILINE,
    )
    matches = list(pattern.finditer(text))
    if len(matches) != 1:
        raise ValueError(f"{path.name} must contain exactly one section for {tag} (found {len(matches)})")
    start = matches[0].end()
    next_heading = re.search(r"^##[ \t]+", text[start:], re.MULTILINE)
    end = start + next_heading.start() if next_heading else len(text)
    body = text[start:end].strip()
    if not body:
        raise ValueError(f"{path.name} section for {tag} is empty")
    return body


def build_release_notes(root: Path, tag: str) -> str:
    zh = extract_section(root / "CHANGELOG.md", tag)
    en = extract_section(root / "CHANGELOG.en.md", tag)
    return f"## 更新内容\n\n{zh}\n\n---\n\n## What's Changed\n\n{en}\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Extract bilingual release notes from CHANGELOG files")
    parser.add_argument("tag", help="Release tag such as v0.2.1")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args(argv)
    try:
        notes = build_release_notes(args.root, args.tag)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    if args.output is not None:
        args.output.write_text(notes, encoding="utf-8", newline="\n")
    else:
        sys.stdout.write(notes)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
