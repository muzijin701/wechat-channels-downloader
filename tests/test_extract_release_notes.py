import tempfile
import unittest
from pathlib import Path

from downloader import __version__
from scripts.extract_release_notes import build_release_notes, extract_section


class ExtractReleaseNotesTests(unittest.TestCase):
    def test_extracts_bilingual_notes_for_exact_tag(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "CHANGELOG.md").write_text(
                "# 更新日志\n\n## [Unreleased]\n\n- 待发布\n\n## v0.2.1 (2026-12-03)\n\n- 中文条目\n\n## v0.2.0 (2026-11-26)\n\n- 旧条目\n",
                encoding="utf-8",
            )
            (root / "CHANGELOG.en.md").write_text(
                "# Changelog\n\n## [Unreleased]\n\n- Pending\n\n## v0.2.1 (2026-12-03)\n\n- English item\n\n## v0.2.0 (2026-11-26)\n\n- Old item\n",
                encoding="utf-8",
            )
            notes = build_release_notes(root, "v0.2.1")
            self.assertEqual(
                notes,
                "## 更新内容\n\n- 中文条目\n\n---\n\n## What's Changed\n\n- English item\n",
            )

    def test_extracts_keep_a_changelog_bracket_heading_and_current_repo_version(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "CHANGELOG.md").write_text(
                "# 更新日志\n\n## [0.3.0] - 2026-12-13\n\n- 中文新条目\n\n## v0.2.1 (2026-12-03)\n\n- 旧条目\n",
                encoding="utf-8",
            )
            (root / "CHANGELOG.en.md").write_text(
                "# Changelog\n\n## [0.3.0] - 2026-12-13\n\n- English new item\n\n## v0.2.1 (2026-12-03)\n\n- Old item\n",
                encoding="utf-8",
            )
            notes = build_release_notes(root, "v0.3.0")
            self.assertEqual(
                notes,
                "## 更新内容\n\n- 中文新条目\n\n---\n\n## What's Changed\n\n- English new item\n",
            )

        repo_notes = build_release_notes(Path(__file__).resolve().parents[1], f"v{__version__}")
        self.assertIn("## 更新内容", repo_notes)
        self.assertIn("## What's Changed", repo_notes)

    def test_rejects_missing_empty_and_duplicate_sections(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "CHANGELOG.md"
            for content in (
                "## v0.2.0 (2026-11-26)\n\n- Older\n",
                "## v0.2.1 (2026-12-03)\n\n## v0.2.0 (2026-11-26)\n\n- Older\n",
                "## v0.2.1 (2026-12-03)\n\n- A\n\n## v0.2.1 (2026-12-03)\n\n- B\n",
            ):
                path.write_text(content, encoding="utf-8")
                with self.assertRaises(ValueError):
                    extract_section(path, "v0.2.1")


if __name__ == "__main__":
    unittest.main()
