"""Tests of the workspace tools: the pure checks, without network or Home Assistant."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))

import check_marketplace  # noqa: E402
import check_text  # noqa: E402
import live_check  # noqa: E402
import release  # noqa: E402


def _png(width: int, height: int) -> bytes:
    """A header-only PNG: enough for the size check."""
    header = b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR"
    return header + width.to_bytes(4, "big") + height.to_bytes(4, "big")


def test_png_size_reads_the_header(tmp_path: Path) -> None:
    """The catalog cares about the pixel size, not the picture."""
    icon = tmp_path / "icon.png"
    icon.write_bytes(_png(256, 256))

    assert check_marketplace.png_size(icon) == (256, 256)


def test_a_non_png_is_rejected(tmp_path: Path) -> None:
    """A wrong format would fail in the brands repository, not here."""
    wrong = tmp_path / "icon.png"
    wrong.write_bytes(b"GIF89a")

    with pytest.raises(ValueError, match="not a PNG"):
        check_marketplace.png_size(wrong)


def _manifest(**overrides: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "domain": "acme",
        "name": "Acme",
        "codeowners": ["@owner"],
        "config_flow": True,
        "documentation": "https://example.com/acme",
        "integration_type": "device",
        "iot_class": "local_polling",
        "issue_tracker": "https://example.com/acme/issues",
        "loggers": ["acme_library"],
        "quality_scale": "bronze",
        "requirements": ["acme-library==1.0.0"],
        "version": "1.2.3",
    }
    data.update(overrides)
    return data


def test_a_complete_manifest_has_no_problems() -> None:
    """The reference manifest passes, so the other tests fail for their own reason."""
    assert check_marketplace.manifest_problems(_manifest()) == []


@pytest.mark.parametrize(
    ("overrides", "expected"),
    [
        pytest.param({"version": "1.2"}, "not semantic", id="version"),
        pytest.param({"requirements": ["acme-library>=1.0.0"]}, "exact pin", id="pin"),
        pytest.param({"quality_scale": "tin"}, "not a tier", id="tier"),
        pytest.param({"loggers": []}, "loggers is empty", id="loggers"),
        pytest.param({"issue_tracker": "example.com"}, "https", id="tracker"),
    ],
)
def test_manifest_rules_name_their_failure(
    overrides: dict[str, Any], expected: str
) -> None:
    """Every rule reports the key it is about, so the fix needs no digging."""
    problems = check_marketplace.manifest_problems(_manifest(**overrides))

    assert any(expected in problem for problem in problems), problems


def test_manifest_keys_are_alphabetical_after_domain_and_name() -> None:
    """hassfest wants a stable order; a reviewer sees the diff at once."""
    data = _manifest()
    data = {key: data[key] for key in ("domain", "name", "version", *sorted(
        key for key in data if key not in ("domain", "name", "version")
    ))}

    problems = check_marketplace.manifest_problems(data)

    assert any("alphabetical" in problem for problem in problems)


def test_translation_key_parity_is_checked_both_ways() -> None:
    """A key only in the translation is as broken as a key only in the source."""
    strings = {"entity": {"switch": {"relay": {"name": "Relay"}}}}
    translations = {"en": {"entity": {"switch": {"relay": {"name": "Relay", "extra": "x"}}}}}

    problems = check_marketplace.translation_problems(strings, translations)

    assert any("extra is not in strings.json" in problem for problem in problems)


def test_an_upper_case_state_key_is_reported() -> None:
    """The enum value letters cannot be translated; the state key must be a slug."""
    strings = {"entity": {"sensor": {"parity": {"state": {"N": "None"}}}}}

    problems = check_marketplace.translation_problems(strings, {"en": strings})

    assert any("is not a slug" in problem for problem in problems)


def test_an_issue_with_a_description_and_a_fix_flow_is_reported() -> None:
    """hassfest allows one body per issue; both break the catalog."""
    strings = {
        "issues": {
            "auto_report": {
                "title": "Reports",
                "description": "why",
                "fix_flow": {"step": {"confirm": {"title": "Off"}}},
            }
        }
    }

    problems = check_marketplace.translation_problems(strings, {"en": strings})

    assert any("not both" in problem for problem in problems)


def test_brand_images_are_checked_by_size(tmp_path: Path) -> None:
    """The catalog and the brands repository want 256 and 512 icons."""
    brand = tmp_path / "brand"
    brand.mkdir()
    (brand / "icon.png").write_bytes(_png(256, 256))
    (brand / "icon@2x.png").write_bytes(_png(512, 512))
    (brand / "logo.png").write_bytes(_png(345, 256))
    (brand / "logo@2x.png").write_bytes(_png(690, 512))

    assert check_marketplace.brand_problems(brand) == []


def test_a_small_logo_is_reported(tmp_path: Path) -> None:
    """A logo whose short side is below 128 is rejected by the brands repository."""
    brand = tmp_path / "brand"
    brand.mkdir()
    (brand / "icon.png").write_bytes(_png(256, 256))
    (brand / "icon@2x.png").write_bytes(_png(512, 512))
    (brand / "logo.png").write_bytes(_png(100, 60))
    (brand / "logo@2x.png").write_bytes(_png(690, 512))

    problems = check_marketplace.brand_problems(brand)

    assert any("logo.png short side is 60" in problem for problem in problems)


def test_every_exemption_needs_a_reason() -> None:
    """An exemption without a comment is a claim nobody can check."""
    scale = {
        "rules": {
            "action-setup": {"status": "exempt"},
            "config-flow": {"status": "done"},
        }
    }

    problems = check_marketplace.quality_scale_problems(scale)

    assert problems == ["quality_scale: action-setup is exempt without a comment"]


def _repo(tmp_path: Path, **overrides: Any) -> Path:
    """A repository just close enough to the real layout for the release checks."""
    repo = tmp_path / "ha-acme"
    component = repo / "custom_components" / "acme"
    component.mkdir(parents=True)
    (component / "manifest.json").write_text(
        json.dumps(_manifest(**overrides)), encoding="utf-8"
    )
    (repo / "docs" / "releases").mkdir(parents=True)
    (repo / "docs" / "live-checks").mkdir(parents=True)
    return repo


def test_a_release_without_notes_is_reported(tmp_path: Path) -> None:
    """Every tag carries a notes file; without it the tool stops the release."""
    repo = _repo(tmp_path)

    problems = release.check(repo, existing=set())

    rules = {problem.rule for problem in problems}
    assert rules == {"notes", "live-check"}


def test_a_complete_release_passes(tmp_path: Path) -> None:
    """Notes and a live check report, and the tag is still free."""
    repo = _repo(tmp_path)
    (repo / "docs" / "releases" / "1.2.3.md").write_text("Fixed a thing.\n", encoding="utf-8")
    (repo / "docs" / "live-checks" / "2026-12-01-v1.2.3.md").write_text(
        "# check\n", encoding="utf-8"
    )

    assert release.check(repo, existing=set()) == []


def test_a_pre_release_does_not_need_a_live_check(tmp_path: Path) -> None:
    """The convention allows shipping a pre-release before the check is done."""
    repo = _repo(tmp_path)
    (repo / "docs" / "releases" / "1.2.3.md").write_text("First build.\n", encoding="utf-8")

    assert release.check(repo, existing=set(), pre_release=True) == []


def test_an_existing_tag_stops_the_release(tmp_path: Path) -> None:
    """Published versions are not re-tagged; a new patch is the answer."""
    repo = _repo(tmp_path)
    (repo / "docs" / "releases" / "1.2.3.md").write_text("Notes.\n", encoding="utf-8")
    (repo / "docs" / "live-checks" / "2026-12-01-v1.2.3.md").write_text("# check\n")

    problems = release.check(repo, existing={"v1.2.3"})

    assert [problem.rule for problem in problems] == ["tag"]


def test_the_commands_name_the_notes_file(tmp_path: Path) -> None:
    """The owner runs exactly these lines; a typo here costs a release."""
    repo = _repo(tmp_path)

    lines = release.commands(repo, "1.2.3")

    assert lines[-1].endswith("--notes-file docs/releases/1.2.3.md")
    assert "git tag -a v1.2.3" in lines[1]


def test_the_report_skeleton_follows_the_checklist(tmp_path: Path) -> None:
    """Every checklist block gets its table, so none is forgotten."""
    checklist = "# Проверка\n\n### Мастер настройки\n\n| Пункт | Результат |\n|---|---|\n\n### Диагностика\n"

    report = live_check.skeleton(checklist, "0.1.3", "2026-12-02")

    assert "### Мастер настройки" in report
    assert "### Диагностика" in report
    assert "## Что осталось непроверенным" in report
    assert "0.1.3" in report


def test_a_second_report_for_the_same_day_is_refused(tmp_path: Path) -> None:
    """A report is a record; it is not replaced by a second run."""
    repo = _repo(tmp_path)
    (repo / "docs" / "live-check.md").write_text("### Мастер\n", encoding="utf-8")
    (repo / "docs" / "live-checks" / "2026-12-02-v1.2.3.md").write_text("old\n")

    assert live_check.main(["new", str(repo), "--version", "1.2.3", "--date", "2026-12-02"]) == 1


def test_crlf_and_bom_are_reported(tmp_path: Path) -> None:
    """Both come from a Windows write and both break readers that expect plain text."""
    good = tmp_path / "good.md"
    good.write_bytes("текст\n".encode())
    crlf = tmp_path / "crlf.md"
    crlf.write_bytes(b"text\r\n")
    bom = tmp_path / "bom.json"
    bom.write_bytes(b"\xef\xbb\xbf{}")

    problems = check_text.encoding_problems(
        [(good, good.read_bytes()), (crlf, crlf.read_bytes()), (bom, bom.read_bytes())]
    )

    assert len(problems) == 2
    assert any("CRLF" in problem for problem in problems)
    assert any("BOM" in problem for problem in problems)


def test_a_scratch_file_inside_the_repository_is_reported(tmp_path: Path) -> None:
    """Scratch lives in .scratch/ and never in a commit."""
    scratch = tmp_path / "scratch-notes.txt"
    keep = tmp_path / "notes.txt"

    problems = check_text.scratch_problems([(scratch, b""), (keep, b"")])

    assert problems == [f"{scratch}: scratch file inside the repository"]
