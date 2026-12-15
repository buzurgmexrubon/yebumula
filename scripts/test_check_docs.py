#!/usr/bin/env python3
"""Fixture tests for scripts/check_docs.py, so a regex or walk regression cannot
make the docs gate vacuously green. Run: python3 scripts/test_check_docs.py
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_docs


def write(root: Path, relative: str, text: str) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def problem(number: str = "001", date: str = "2026-12-11", title_number: str | None = None) -> str:
    return (
        f"# Problem {title_number or number} — Title\n\n"
        f"Status: accepted\nDate: {date}\n\nBody.\n"
    )


def map_row(
    id_: str,
    class_: str,
    home: str = "STATE: `logs/`",
    owner: str = "[001](001-a.md)",
) -> str:
    return (
        f"| {id_} | Store | {class_} | {home} | Purpose | Writer | "
        f"Read | Retention | {owner} |\n"
    )


def memory_map(rows: str) -> str:
    return (
        "# Problem 103 — Memory map\n\nStatus: accepted\nDate: 2026-12-15\n\n"
        "## Solution\n\n"
        "| Id | Store | Class | Home | Purpose | Writer / write point | "
        "Read rule | Retention / bound | Owner |\n"
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |\n" + rows
    )


def full_rows(home: str = "STATE: `logs/`") -> str:
    return "".join(
        map_row(f"{letter}1", letter, home=home) for letter in "ABCDEF"
    )


class CheckDocsTest(unittest.TestCase):
    def errors(self, root: Path) -> list[str]:
        return check_docs.find_errors(root)

    def test_valid_tree_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "docs/problems/001-a.md", problem())
            write(root, "README.md", "[one](docs/problems/001-a.md)\n")
            self.assertEqual(self.errors(root), [])

    def test_empty_tree_is_an_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertTrue(self.errors(Path(tmp)))

    def test_broken_inline_link(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "docs/problems/001-a.md", problem())
            write(root, "README.md", "[x](missing.md)\n")
            self.assertTrue(any("missing.md" in e for e in self.errors(root)))

    def test_link_with_title_is_checked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "docs/problems/001-a.md", problem())
            write(root, "README.md", '[x](missing.md "title")\n')
            self.assertTrue(any("missing.md" in e for e in self.errors(root)))

    def test_root_relative_link_resolves_against_root(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "docs/problems/001-a.md", problem())
            write(root, "README.md", "[x](/docs/problems/001-a.md)\n")
            self.assertEqual(self.errors(root), [])

    def test_reference_definition_is_checked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "docs/problems/001-a.md", problem())
            write(root, "README.md", "[x][ref]\n\n[ref]: missing.md\n")
            self.assertTrue(any("missing.md" in e for e in self.errors(root)))

    def test_fenced_code_link_is_ignored(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "docs/problems/001-a.md", problem())
            write(root, "README.md", "```\n[x](missing.md)\n```\n")
            self.assertEqual(self.errors(root), [])

    def test_inline_code_link_is_ignored(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "docs/problems/001-a.md", problem())
            write(root, "README.md", "Example: `[x](missing.md)`\n")
            self.assertEqual(self.errors(root), [])

    def test_title_number_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "docs/problems/001-a.md", problem(title_number="002"))
            self.assertTrue(any("does not match" in e for e in self.errors(root)))

    def test_numbering_gap(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "docs/problems/001-a.md", problem("001"))
            write(root, "docs/problems/003-c.md", problem("003"))
            self.assertTrue(any("missing numbers 002" in e for e in self.errors(root)))

    def test_missing_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "docs/problems/001-a.md", "# Problem 001 — Title\nDate: 2026-12-11\n")
            self.assertTrue(any("Status" in e for e in self.errors(root)))

    def test_invalid_date(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "docs/problems/001-a.md", problem(date="2026-99-99"))
            self.assertTrue(any("invalid date" in e for e in self.errors(root)))

    def test_bad_filename(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "docs/problems/not-a-problem.md", problem())
            self.assertTrue(any("NNN-slug.md" in e for e in self.errors(root)))

    def map_errors(self, root: Path) -> list[str]:
        return [
            e
            for e in self.errors(root)
            if "103-memory-map" in e or "registered home" in e
        ]

    def test_memory_map_valid_tree_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(
                root,
                "docs/problems/001-a.md",
                problem() + "\nEvents live in `.yebumula/logs/`.\n",
            )
            write(root, "docs/problems/103-memory-map.md", memory_map(full_rows()))
            self.assertEqual(self.map_errors(root), [])

    def test_memory_map_unregistered_store_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(
                root,
                "docs/problems/001-a.md",
                problem() + "\nOld log in `.yebumula/sessions/`.\n",
            )
            write(root, "docs/problems/103-memory-map.md", memory_map(full_rows()))
            self.assertTrue(
                any("not a registered home" in e for e in self.map_errors(root))
            )

    def test_memory_map_duplicate_id(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "docs/problems/001-a.md", problem())
            rows = full_rows() + map_row("A1", "A", home="STATE: `quarantine/`")
            write(root, "docs/problems/103-memory-map.md", memory_map(rows))
            self.assertTrue(
                any("duplicate registry id" in e for e in self.map_errors(root))
            )

    def test_memory_map_class_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "docs/problems/001-a.md", problem())
            rows = "".join(
                map_row(f"{letter}1", "B" if letter == "A" else letter)
                for letter in "ABCDEF"
            )
            write(root, "docs/problems/103-memory-map.md", memory_map(rows))
            self.assertTrue(
                any("does not match id" in e for e in self.map_errors(root))
            )

    def test_memory_map_missing_class(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "docs/problems/001-a.md", problem())
            rows = "".join(map_row(f"{letter}1", letter) for letter in "ABCDE")
            write(root, "docs/problems/103-memory-map.md", memory_map(rows))
            self.assertTrue(
                any("class F" in e for e in self.map_errors(root))
            )

    def test_memory_map_missing_header(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "docs/problems/001-a.md", problem())
            write(
                root,
                "docs/problems/103-memory-map.md",
                "# Problem 103 — Memory map\n\nStatus: accepted\nDate: 2026-12-15\n",
            )
            self.assertTrue(
                any("registry table header" in e for e in self.map_errors(root))
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
