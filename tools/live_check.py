"""Create the report skeleton of a live check from the checklist.

    python tools/live_check.py new integrations/eletechsup --version 0.1.3

The report lives in ``docs/live-checks/<date>-v<version>.md`` and follows
``conventions/live-verification``: what was checked, what was found, and what stayed
unchecked. Building it from ``docs/live-check.md`` keeps one block per checklist
section, so a block cannot be forgotten when the report is written by hand.

The tool never overwrites: a report is a record, and a second check on the same day
and version is a new file with a suffix or a new version.
"""

from __future__ import annotations

import argparse
import datetime
import sys
from pathlib import Path

ENVIRONMENT_ROWS = (
    "| Home Assistant | <версия и тип установки> |",
    "| Интеграция | <версия из Marketplace> |",
    "| Библиотека | <версия из PyPI> |",
    "| Устройство | <модель, адрес, порт> |",
    "| Прошивка | <как определена> |",
)


def blocks(checklist: str) -> list[str]:
    """The sections of the checklist that the report must answer."""
    names: list[str] = []
    for line in checklist.splitlines():
        if line.startswith("### "):
            names.append(line[len("### ") :].strip())
    return names


def skeleton(checklist: str, version: str, date: str) -> str:
    """The report with every checklist block already in place and nothing invented."""
    lines = [
        f"# Живая проверка {version} — {date}",
        "",
        "Проверка идёт на настоящем Home Assistant через Marketplace.",
        "",
        "| Что | Значение |",
        "|---|---|",
        *ENVIRONMENT_ROWS,
        "",
        "## Что проверено",
    ]
    for name in blocks(checklist):
        lines += ["", f"### {name}", "", "| Пункт | Результат |", "|---|---|", "| | |"]
    lines += [
        "",
        "## Что найдено",
        "",
        "Дефекты и наблюдения, с версией, в которой они найдены, и коммитом исправления.",
        "",
        "## Что осталось непроверенным",
        "",
        "Пункты, до которых проверка не дошла, с причиной.",
        "",
        "## Стенд",
        "",
        "Как повторить проверку: установка, устройство, порт, особые условия.",
        "",
    ]
    return "\n".join(lines)


def path_for(repo: Path, version: str, date: str) -> Path:
    """Where the report of this check belongs."""
    return repo / "docs" / "live-checks" / f"{date}-v{version}.md"


def main(argv: list[str] | None = None) -> int:
    """Write the skeleton, refusing to replace an existing report."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("new",))
    parser.add_argument("repo", type=Path, help="integration repository")
    parser.add_argument("--version", required=True, help="version under test")
    parser.add_argument(
        "--date",
        default=datetime.date.today().isoformat(),
        help="check date, defaults to today",
    )
    arguments = parser.parse_args(argv)

    checklist_path = arguments.repo / "docs" / "live-check.md"
    if not checklist_path.exists():
        message = f"{checklist_path}: the checklist is missing"
        print(message)
        return 1

    target = path_for(arguments.repo, arguments.version, arguments.date)
    if target.exists():
        print(f"{target}: already exists; a check is not overwritten")
        return 1

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(skeleton(checklist_path.read_text(encoding="utf-8"), arguments.version, arguments.date).encode("utf-8"))
    print(f"{target}: created with {len(blocks(checklist_path.read_text(encoding='utf-8')))} blocks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
