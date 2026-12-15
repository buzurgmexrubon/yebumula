#!/usr/bin/env python3
"""Structural checks for the design docs: every relative link resolves, problem
files are numbered `NNN-slug.md` with a matching `# Problem NNN` title, numbers
are unique and contiguous, and each problem carries a status and a real date.
CI runs this; locally: python3 scripts/check_docs.py
"""

from __future__ import annotations

import os
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", ".claude", "node_modules", ".venv"}

# `](target "title")` — group 1 is the target, `<...>` unwrapped later.
INLINE_LINK = re.compile(
    r"\]\(\s*(<[^>\n]*>|[^)\s]+)(?:\s+(?:\"[^\"]*\"|'[^']*'|\([^)]*\)))?\s*\)"
)
REF_DEF = re.compile(r"^[ \t]*\[([^\]]+)\]:[ \t]*(\S+)", re.MULTILINE)
FENCED = re.compile(r"```.*?```|~~~.*?~~~", re.DOTALL)
INLINE_CODE = re.compile(r"`[^`\n]*`")
SCHEME = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")
PROBLEM_FILE = re.compile(r"^(\d{3})-([a-z0-9-]+)\.md$")
TITLE = re.compile(r"^# Problem (\d{3}) — ")
DATE_LINE = re.compile(r"^Date: (\S+)$", re.MULTILINE)
STATUS = re.compile(r"^Status: \S+", re.MULTILINE)
MAP_FILE = "103-memory-map.md"
MAP_HEADER = [
    "Id",
    "Store",
    "Class",
    "Home",
    "Purpose",
    "Writer / write point",
    "Read rule",
    "Retention / bound",
    "Owner",
]
MAP_ID = re.compile(r"^([A-F])[0-9]+$")
MAP_CLASSES = set("ABCDEF")
YEBUMULA_DIR = re.compile(r"\.yebumula/([A-Za-z0-9_.-]+)/")
STATE_PATH = re.compile(r"\bSTATE:\s*([^|\n]*)")
BACKTICK_PATH = re.compile(r"`([^`\n]+)`")


def _blank(match: re.Match[str]) -> str:
    """Replace a code span with whitespace of the same length, keeping offsets."""
    chunk = match.group(0)
    newlines = chunk.count("\n")
    return "\n" * newlines + " " * (len(chunk) - newlines)


def strip_code(text: str) -> str:
    """Mask fenced and inline code so example links inside it are not checked."""
    return INLINE_CODE.sub(_blank, FENCED.sub(_blank, text))


def resolve(root: Path, doc: Path, target: str) -> Path:
    target = target.strip()
    if target.startswith("<") and target.endswith(">"):
        target = target[1:-1]
    if target.startswith("/"):
        return root / target.lstrip("/")
    return doc.parent / target


def valid_date(value: str) -> bool:
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def link_errors(root: Path, path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    searchable = strip_code(text)
    found = [(match.group(1), match.start()) for match in INLINE_LINK.finditer(searchable)]
    found += [(match.group(2), match.start()) for match in REF_DEF.finditer(searchable)]
    errors: list[str] = []
    for target, start in found:
        if SCHEME.match(target):
            continue
        target = target.split("#", 1)[0]
        if not target:
            continue
        if not resolve(root, path, target).exists():
            line = searchable.count("\n", 0, start) + 1
            errors.append(
                f"{path.relative_to(root)}:{line}: missing link target {target}"
            )
    return errors


def problem_errors(root: Path) -> list[str]:
    problems = root / "docs" / "problems"
    if not problems.is_dir():
        return ["docs/problems is missing"]
    errors: list[str] = []
    seen: dict[str, str] = {}
    for path in sorted(problems.glob("*.md")):
        match = PROBLEM_FILE.match(path.name)
        if not match:
            errors.append(f"docs/problems/{path.name}: expected NNN-slug.md")
            continue
        number = match.group(1)
        if number in seen:
            errors.append(
                f"docs/problems: number {number} used twice "
                f"({seen[number]}, {path.name})"
            )
        seen[number] = path.name

        text = path.read_text(encoding="utf-8")
        title = TITLE.match(text)
        if not title:
            errors.append(
                f"docs/problems/{path.name}: first line must be "
                f"'# Problem {number} — ...'"
            )
        elif title.group(1) != number:
            errors.append(
                f"docs/problems/{path.name}: title number {title.group(1)} "
                f"does not match file number {number}"
            )
        if not STATUS.search(text):
            errors.append(f"docs/problems/{path.name}: missing 'Status:' line")
        date_match = DATE_LINE.search(text)
        if not date_match:
            errors.append(
                f"docs/problems/{path.name}: missing 'Date: YYYY-MM-DD' line"
            )
        elif not valid_date(date_match.group(1)):
            errors.append(
                f"docs/problems/{path.name}: invalid date {date_match.group(1)}"
            )

    if seen:
        highest = max(int(number) for number in seen)
        missing = [
            f"{number:03d}"
            for number in range(1, highest + 1)
            if f"{number:03d}" not in seen
        ]
        if missing:
            errors.append("docs/problems: missing numbers " + ", ".join(missing))
    return errors


def table_cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def memory_map_errors(root: Path) -> list[str]:
    """The registry table in the memory map is the closed list of stores: every
    row has all columns, ids are unique, every class A-F is present, owners link
    a document, and no other problem names an unregistered `.yebumula/` dir.
    """
    problems = root / "docs" / "problems"
    map_path = problems / MAP_FILE
    if not map_path.is_file():
        return []
    text = map_path.read_text(encoding="utf-8")
    lines = text.splitlines()
    header_index = next(
        (i for i, line in enumerate(lines) if table_cells(line) == MAP_HEADER),
        None,
    )
    if header_index is None:
        return [f"docs/problems/{MAP_FILE}: registry table header not found"]
    errors: list[str] = []
    allowed_dirs = {"memory"}
    for state_match in STATE_PATH.finditer(text):
        for path in BACKTICK_PATH.findall(state_match.group(1)):
            first = path.strip("/").split("/", 1)[0]
            if first and "/" not in first and not first.startswith("~"):
                allowed_dirs.add(first)
    seen: set[str] = set()
    classes: set[str] = set()
    index = header_index + 2
    while index < len(lines) and lines[index].strip().startswith("|"):
        cells = table_cells(lines[index])
        lineno = index + 1
        if len(cells) != len(MAP_HEADER):
            errors.append(
                f"docs/problems/{MAP_FILE}:{lineno}: registry row has "
                f"{len(cells)} columns, expected {len(MAP_HEADER)}"
            )
            index += 1
            continue
        row = dict(zip(MAP_HEADER, cells))
        match = MAP_ID.match(row["Id"])
        if not match:
            errors.append(
                f"docs/problems/{MAP_FILE}:{lineno}: invalid registry id "
                f"{row['Id']!r}"
            )
        else:
            if row["Id"] in seen:
                errors.append(
                    f"docs/problems/{MAP_FILE}:{lineno}: duplicate registry id "
                    f"{row['Id']}"
                )
            seen.add(row["Id"])
            classes.add(match.group(1))
            if row["Class"] != match.group(1):
                errors.append(
                    f"docs/problems/{MAP_FILE}:{lineno}: class {row['Class']!r} "
                    f"does not match id {row['Id']}"
                )
        for column in MAP_HEADER:
            if not row[column]:
                errors.append(
                    f"docs/problems/{MAP_FILE}:{lineno}: empty {column} for "
                    f"{row['Id']}"
                )
        if "](" not in row["Owner"]:
            errors.append(
                f"docs/problems/{MAP_FILE}:{lineno}: owner for {row['Id']} "
                "must link a document"
            )
        index += 1
    missing_classes = sorted(MAP_CLASSES - classes)
    if missing_classes:
        errors.append(
            f"docs/problems/{MAP_FILE}: registry covers no row for class "
            + ", ".join(missing_classes)
        )
    for path in sorted(problems.glob("*.md")):
        if path.name == MAP_FILE:
            continue
        for match in YEBUMULA_DIR.finditer(path.read_text(encoding="utf-8")):
            directory = match.group(1)
            if directory not in allowed_dirs:
                errors.append(
                    f"docs/problems/{path.name}: .yebumula/{directory}/ is not "
                    f"a registered home in {MAP_FILE} §3"
                )
    return errors


def markdown_files(root: Path):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            if name.endswith(".md"):
                yield Path(dirpath) / name


def find_errors(root: Path) -> list[str]:
    files = list(markdown_files(root))
    if not files:
        return ["no markdown files found"]
    errors: list[str] = []
    for paths in files:
        errors.extend(link_errors(root, paths))
    errors.extend(problem_errors(root))
    errors.extend(memory_map_errors(root))
    return errors


def main() -> int:
    errors = find_errors(ROOT)
    if errors:
        print("\n".join(errors))
        print(f"\n{len(errors)} problem(s) found")
        return 1
    print("docs checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
