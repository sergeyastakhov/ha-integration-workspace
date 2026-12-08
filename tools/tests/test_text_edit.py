"""Tests of the safe text tools: encoding, counts and the local hook."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))

import check_text
import install_hooks
import text_edit

RUSSIAN = "# Заголовок\n\nСтрока с кириллицей и «кавычками».\n"


def _file(tmp_path: Path, text: str = RUSSIAN) -> Path:
    path = tmp_path / "file.md"
    path.write_bytes(text.encode("utf-8"))
    return path


def test_replace_keeps_utf8_without_bom(tmp_path: Path) -> None:
    """A Cyrillic replacement stays UTF-8 and does not gain a BOM."""
    path = _file(tmp_path)

    assert (
        text_edit.main(["replace", str(path), "кириллицей", "текстом", "--write"]) == 0
    )

    data = path.read_bytes()
    assert data.decode("utf-8") == RUSSIAN.replace("кириллицей", "текстом")
    assert not data.startswith(text_edit.BOM)


def test_replace_is_a_dry_run_without_write(tmp_path: Path) -> None:
    """Nothing changes until --write is passed."""
    path = _file(tmp_path)

    assert text_edit.main(["replace", str(path), "кириллицей", "текстом"]) == 0

    assert path.read_text("utf-8") == RUSSIAN


def test_replace_requires_the_expected_count(tmp_path: Path) -> None:
    """A silent partial replacement is worse than a refusal."""
    path = _file(tmp_path)

    assert text_edit.main(["replace", str(path), "нет", "есть", "--write"]) == 2
    assert (
        text_edit.main(["replace", str(path), "Строка", "Строка", "--all", "--write"])
        == 0
    )


def test_replace_refuses_to_drop_a_heading(tmp_path: Path) -> None:
    """The failure this guard exists for: the anchor was the next section's heading."""
    path = tmp_path / "doc.md"
    original = "# Doc\n\n## First\n\nfirst body\n\n## Second\n\nsecond body\n"
    path.write_bytes(original.encode("utf-8"))

    assert (
        text_edit.main(["replace", str(path), "## Second", "body only", "--write"]) == 2
    )
    assert path.read_text("utf-8") == original


def test_replace_allows_a_declared_heading_loss(tmp_path: Path) -> None:
    """Renaming or deleting a section is legitimate, but has to be said out loud."""
    path = tmp_path / "doc.md"
    path.write_bytes(b"# Doc\n\n## Second\n\nsecond body\n")

    assert (
        text_edit.main(
            [
                "replace",
                str(path),
                "## Second",
                "## Renamed",
                "--write",
                "--allow-heading-loss",
            ]
        )
        == 0
    )

    assert "## Renamed" in path.read_text("utf-8")


def test_replace_reports_the_structure_it_left(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A silent structural change is what went unnoticed before."""
    path = tmp_path / "doc.md"
    path.write_bytes(b"# Doc\n\nbody\n")

    assert (
        text_edit.main(["replace", str(path), "body", "body\n\n## Added", "--write"])
        == 0
    )

    output = capsys.readouterr().out
    assert "structure: 2 heading(s)" in output
    assert "+ heading added: ## Added" in output


def test_headings_command_shows_the_structure(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The before/after check is one command, not a careful look at a long file."""
    path = tmp_path / "doc.md"
    path.write_bytes(b"# Doc\n\n## Section\n\n| a | b |\n|---|---|\n| 1 | 2 |\n")

    assert text_edit.main(["headings", str(path)]) == 0

    output = capsys.readouterr().out
    assert "## Section" in output
    assert "table 1: 3 rows x 2 columns" in output


def test_check_text_reports_a_control_character(tmp_path: Path) -> None:
    """A PowerShell backtick escape leaves 0x08 and eats a letter; the file stays valid UTF-8."""
    path = tmp_path / "file.md"
    path.write_bytes("bench.equipment".replace("b", "b\x08", 1).encode("utf-8"))

    problems = check_text.encoding_problems([(path, path.read_bytes())])

    assert any("control character U+0008" in problem for problem in problems)


def test_normalize_removes_bom_and_crlf(tmp_path: Path) -> None:
    """A file written through a Windows API can be brought back to the repository rule."""
    path = tmp_path / "file.md"
    path.write_bytes(b"\xef\xbb\xbf" + RUSSIAN.replace("\n", "\r\n").encode("utf-8"))

    assert text_edit.main(["normalize", str(path), "--write"]) == 0

    data = path.read_bytes()
    assert data == RUSSIAN.encode("utf-8")


def test_toggle_tasks_marks_only_checkboxes(tmp_path: Path) -> None:
    """The checklist edit that the shell used to corrupt."""
    path = tmp_path / "tasks.md"
    path.write_bytes(b"- [ ] first\n- [x] second\ntext\n")

    assert text_edit.main(["toggle-tasks", str(path), "--write"]) == 0

    assert path.read_text("utf-8") == "- [x] first\n- [x] second\ntext\n"


def test_a_bom_is_refused_but_can_be_normalized(tmp_path: Path) -> None:
    """A BOM is a defect; only --normalize may remove it."""
    path = tmp_path / "file.md"
    path.write_bytes(b"\xef\xbb\xbf" + RUSSIAN.encode("utf-8"))

    assert text_edit.main(["replace", str(path), "Строка", "Строка", "--write"]) == 2
    assert (
        text_edit.main(
            ["replace", str(path), "Строка", "Строка", "--write", "--normalize"]
        )
        == 0
    )
    assert not path.read_bytes().startswith(text_edit.BOM)


def test_crlf_is_refused_but_can_be_normalized(tmp_path: Path) -> None:
    """CRLF must not be smuggled through a replacement."""
    path = tmp_path / "file.md"
    path.write_bytes(RUSSIAN.replace("\n", "\r\n").encode("utf-8"))

    assert text_edit.main(["replace", str(path), "Строка", "Строка", "--write"]) == 2
    assert (
        text_edit.main(
            ["replace", str(path), "Строка", "Строка", "--write", "--normalize"]
        )
        == 0
    )
    assert b"\r\n" not in path.read_bytes()


def test_verify_names_every_problem(tmp_path: Path) -> None:
    """Invalid UTF-8, BOM, CRLF and U+FFFD are reported separately."""
    invalid = tmp_path / "invalid.md"
    invalid.write_bytes("кириллица".encode("cp1251"))
    replacement = tmp_path / "replacement.md"
    replacement.write_bytes("bad \ufffd text\n".encode("utf-8"))

    assert text_edit.main(["verify", str(invalid), str(replacement)]) == 1


def test_recover_undoes_the_cp1251_round_trip(tmp_path: Path) -> None:
    """The exact damage a shell round trip leaves behind."""
    damaged = RUSSIAN.encode("utf-8").decode("cp1251").encode("utf-8")
    path = tmp_path / "damaged.md"
    path.write_bytes(damaged)

    assert text_edit.main(["recover", str(path), "--from", "cp1251", "--write"]) == 0

    assert path.read_text("utf-8") == RUSSIAN


def test_check_text_reports_a_file_that_stopped_being_utf8(tmp_path: Path) -> None:
    """The old check skipped exactly this case."""
    path = tmp_path / "file.md"
    path.write_bytes("кириллица".encode("cp1251"))

    problems = check_text.encoding_problems([(path, path.read_bytes())])

    assert any("not valid UTF-8" in problem for problem in problems)


def test_check_text_working_tree_reads_unstaged_edits(tmp_path: Path) -> None:
    """A corrupted working copy is visible before git add."""
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    path = _file(tmp_path)
    subprocess.run(["git", "-C", str(tmp_path), "add", path.name], check=True)
    subprocess.run(
        [
            "git",
            "-C",
            str(tmp_path),
            "-c",
            "user.name=t",
            "-c",
            "user.email=t@e",
            "commit",
            "-qm",
            "x",
        ],
        check=True,
    )
    path.write_bytes("кириллица".encode("cp1251"))

    items = check_text.working_tree_contents(tmp_path)
    problems = check_text.encoding_problems(items)

    assert any(path.name in problem for problem in problems)


def test_working_tree_does_not_report_checkout_crlf(tmp_path: Path) -> None:
    """Git stores LF because of .gitattributes; a checkout may materialise CRLF."""
    path = tmp_path / "file.md"
    path.write_bytes(b"text\r\n")

    problems = check_text.encoding_problems(
        [(path, path.read_bytes())], line_endings=False
    )

    assert problems == []


def test_ignored_paths_keep_their_original_encoding(tmp_path: Path) -> None:
    """Vendor source captures stay as the vendor wrote them."""
    (tmp_path / ".check-text-ignore").write_text("docs/**/sources/**\n", "utf-8")
    source = tmp_path / "docs" / "x" / "sources" / "code.txt"
    source.parent.mkdir(parents=True)
    source.write_bytes(b"vendor bytes")

    kept = check_text.without_ignored(
        [(source, source.read_bytes())],
        tmp_path,
        check_text.ignore_patterns(tmp_path),
    )

    assert kept == []


def test_the_hook_is_installed_and_refuses_a_foreign_one(tmp_path: Path) -> None:
    """The local guard is a file in .git/hooks, not a promise in a document."""
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)

    hook = install_hooks.install(tmp_path, force=False)

    assert install_hooks.MARKER in hook.read_text("utf-8")
    if os.name != "nt":
        assert hook.stat().st_mode & 0o111

    hook.write_text("#!/bin/sh\necho custom\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        install_hooks.install(tmp_path, force=False)
    install_hooks.install(tmp_path, force=True)
    assert install_hooks.MARKER in hook.read_text("utf-8")
