"""Check an integration repository against the checks the catalog runs in CI.

    python tools/check_marketplace.py integrations/eletechsup

hassfest and the HACS action only run on GitHub, so a translation key with a capital
letter costs a push and a wait. This tool covers the part of those checks that is
decidable from the repository alone:

- the manifest keys ``hassfest`` requires, their order, a semantic version, exact
  pins, a known quality scale tier and a non-empty logger list;
- translations: the same keys in ``strings.json`` and every ``translations/*.json``,
  slug keys, and the issue rules (a title, and either a description or a fix flow,
  never both);
- brand images: the sizes the catalog and the brands repository require;
- ``quality_scale.yaml``: known statuses and a comment on every exemption.

The requirements are in ``conventions/marketplace-packaging`` and
``conventions/localization``.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

import yaml

REQUIRED_KEYS = (
    "domain",
    "name",
    "codeowners",
    "config_flow",
    "documentation",
    "integration_type",
    "iot_class",
    "issue_tracker",
    "version",
    "quality_scale",
    "requirements",
)
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
SLUG = re.compile(r"^(?!.+[_-]{2})(?![_-])[a-z0-9-_]+(?<![_-])$")
TIERS = ("bronze", "silver", "gold", "platinum")
PIN = re.compile(r"^[A-Za-z0-9._-]+==[0-9][^\s]*$")
ICON = 256
ICON_2X = 512
LOGO_SMALL = (128, 256)
LOGO_LARGE = (256, 512)


def png_size(path: Path) -> tuple[int, int]:
    """Width and height from the PNG header, without an image library."""
    header = path.read_bytes()[:24]
    if header[:8] != b"\x89PNG\r\n\x1a\n":
        message = f"{path}: not a PNG"
        raise ValueError(message)
    return int.from_bytes(header[16:20], "big"), int.from_bytes(header[20:24], "big")


def manifest_problems(data: dict[str, Any]) -> list[str]:
    """The manifest rules: keys, order, version, pins, tier, loggers."""
    problems: list[str] = []
    for key in REQUIRED_KEYS:
        if key not in data:
            problems.append(f"manifest: {key} is missing")

    keys = [key for key in data if key not in ("domain", "name")]
    if keys != sorted(keys):
        problems.append(f"manifest: keys after domain/name are not alphabetical: {keys}")

    if not SEMVER.match(str(data.get("version", ""))):
        problems.append(f"manifest: version {data.get('version')!r} is not semantic")
    if data.get("quality_scale") not in TIERS:
        problems.append(f"manifest: quality_scale {data.get('quality_scale')!r} is not a tier")
    for requirement in data.get("requirements", []):
        if not PIN.match(requirement):
            problems.append(f"manifest: requirement {requirement!r} is not an exact pin")
    if not data.get("loggers"):
        problems.append("manifest: loggers is empty; the library and the backend belong there")
    for key in ("documentation", "issue_tracker"):
        if not str(data.get(key, "")).startswith("https://"):
            problems.append(f"manifest: {key} is not an https link")
    return problems


def _keys(tree: dict[str, Any], prefix: str = "") -> dict[str, Any]:
    """Flatten a translation tree into dotted keys with their values."""
    flat: dict[str, Any] = {}
    for key, value in tree.items():
        path = f"{prefix}{key}"
        if isinstance(value, dict):
            flat.update(_keys(value, f"{path}."))
        else:
            flat[path] = value
    return flat


def translation_problems(
    strings: dict[str, Any], translations: dict[str, dict[str, Any]]
) -> list[str]:
    """Key parity, slug keys, and the issue body rules hassfest enforces."""
    problems: list[str] = []
    reference = _keys(strings)
    for name, tree in translations.items():
        candidate = _keys(tree)
        for key in sorted(set(reference) - set(candidate)):
            problems.append(f"translations/{name}: {key} is missing")
        for key in sorted(set(candidate) - set(reference)):
            problems.append(f"translations/{name}: {key} is not in strings.json")

    for platform, entities in strings.get("entity", {}).items():
        for entity, body in entities.items():
            for state in body.get("state", {}):
                if not SLUG.match(state):
                    problems.append(
                        f"strings.json: entity.{platform}.{entity}.state key {state!r} "
                        "is not a slug; an upper-case enum value cannot be translated"
                    )

    for key, issue in strings.get("issues", {}).items():
        if "title" not in issue:
            problems.append(f"strings.json: issues.{key} has no title")
        if ("description" in issue) == ("fix_flow" in issue):
            problems.append(
                f"strings.json: issues.{key} needs a description or a fix_flow, not both"
            )
        for step, body in issue.get("fix_flow", {}).get("step", {}).items():
            if "title" not in body:
                problems.append(f"strings.json: issues.{key}.fix_flow.step.{step} has no title")
    return problems


def brand_problems(brand: Path) -> list[str]:
    """The image names and sizes the catalog and the brands repository expect."""
    problems: list[str] = []
    expected = {
        "icon.png": (ICON, ICON),
        "icon@2x.png": (ICON_2X, ICON_2X),
    }
    for name, (width, height) in expected.items():
        path = brand / name
        if not path.exists():
            problems.append(f"brand: {name} is missing")
            continue
        if png_size(path) != (width, height):
            problems.append(f"brand: {name} is {png_size(path)}, expected {(width, height)}")

    for name, allowed in (("logo.png", LOGO_SMALL), ("logo@2x.png", LOGO_LARGE)):
        path = brand / name
        if not path.exists():
            problems.append(f"brand: {name} is missing")
            continue
        short = min(png_size(path))
        if not allowed[0] <= short <= allowed[1]:
            problems.append(
                f"brand: {name} short side is {short}, expected {allowed[0]}-{allowed[1]}"
            )
    return problems


def quality_scale_problems(data: dict[str, Any]) -> list[str]:
    """Statuses, and a reason for every exemption."""
    rules = data.get("rules") or {}
    problems: list[str] = []
    for name, value in rules.items():
        status = value["status"] if isinstance(value, dict) else value
        if status not in ("todo", "done", "exempt"):
            problems.append(f"quality_scale: {name} has status {status!r}")
        if status == "exempt":
            if not isinstance(value, dict) or not str(value.get("comment", "")).strip():
                problems.append(f"quality_scale: {name} is exempt without a comment")
    return problems


def component(repo: Path) -> Path:
    """The only component folder in the repository."""
    components = sorted(path for path in (repo / "custom_components").iterdir() if path.is_dir())
    if len(components) != 1:
        message = f"{repo}: expected one component, found {len(components)}"
        raise SystemExit(message)
    return components[0]


def repository_problems(repo: Path) -> list[str]:
    """Every problem of one repository, in the order they would be fixed."""
    path = component(repo)
    data = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
    strings = json.loads((path / "strings.json").read_text(encoding="utf-8"))
    translations = {
        file.stem: json.loads(file.read_text(encoding="utf-8"))
        for file in sorted((path / "translations").glob("*.json"))
    }
    problems = manifest_problems(data)
    problems += translation_problems(strings, translations)
    problems += brand_problems(path / "brand")
    if (path / "quality_scale.yaml").exists():
        scale = yaml.safe_load((path / "quality_scale.yaml").read_text(encoding="utf-8"))
        problems += quality_scale_problems(scale)
    return problems


def main(argv: list[str] | None = None) -> int:
    """Report the problems of one or more integration repositories."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repos", nargs="+", type=Path, help="integration repositories")
    arguments = parser.parse_args(argv)

    failed = False
    for repo in arguments.repos:
        problems = repository_problems(repo)
        for problem in problems:
            print(f"{repo.name}: {problem}")
        print(f"{repo.name}: {len(problems)} problems")
        failed = failed or bool(problems)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
