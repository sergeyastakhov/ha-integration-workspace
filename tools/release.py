"""Check an integration release against the workspace rules, then print the commands.

    python tools/release.py check integrations/eletechsup
    python tools/release.py check integrations/eletechsup --version 0.1.3 --print-commands

The rules live in ``conventions/marketplace-packaging`` and
``conventions/live-verification``: the version in the manifest is the tag, every tag
has its own notes file, a release that is not verified live is a pre-release, and
published tags are never moved. The tool checks what can be checked without the
network, so a mistake costs a second instead of a release:

- the manifest carries a semantic version, and ``--version`` agrees with it;
- ``docs/releases/<version>.md`` exists and says something;
- ``docs/live-checks/*-v<version>.md`` exists unless the release is a pre-release;
- the tag ``v<version>`` does not exist yet.

Pushing and creating the GitHub release stay with the owner: the tool prints the
exact commands and never runs them.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
COMPONENT = "custom_components"


def manifest_path(repo: Path) -> Path:
    """The manifest of the only component in the repository."""
    components = sorted(path for path in (repo / COMPONENT).iterdir() if path.is_dir())
    if len(components) != 1:
        message = f"{repo}: expected one component under {COMPONENT}/, found {len(components)}"
        raise SystemExit(message)
    return components[0] / "manifest.json"


@dataclass(frozen=True)
class Problem:
    """One broken rule, named so the fix is obvious."""

    rule: str
    message: str


def manifest(repo: Path) -> dict[str, object]:
    """The parsed manifest of the repository's component."""
    return json.loads(manifest_path(repo).read_text(encoding="utf-8"))


def tags(repo: Path) -> set[str]:
    """Tags that already exist locally; a pushed tag is the owner's to check."""
    result = subprocess.run(
        ["git", "-C", str(repo), "tag", "--list"],
        check=False,
        capture_output=True,
        text=True,
    )
    return {line.strip() for line in result.stdout.splitlines() if line.strip()}


def notes_file(repo: Path, version: str) -> Path:
    """Where the notes of one release live."""
    return repo / "docs" / "releases" / f"{version}.md"


def live_check_report(repo: Path, version: str) -> Path | None:
    """The report of the live check that covered this version, if there is one."""
    reports = sorted((repo / "docs" / "live-checks").glob(f"*-v{version}.md"))
    return reports[-1] if reports else None


def check(
    repo: Path,
    version: str | None = None,
    *,
    pre_release: bool = False,
    existing: Iterable[str] | None = None,
) -> list[Problem]:
    """Every rule the release breaks, in the order a reviewer would hit them."""
    data = manifest(repo)
    declared = str(data.get("version", ""))
    problems: list[Problem] = []

    if not SEMVER.match(declared):
        problems.append(Problem("version", f"manifest version {declared!r} is not semantic"))
    if version is not None and version != declared:
        problems.append(
            Problem(
                "version",
                f"--version {version!r} disagrees with the manifest {declared!r}",
            )
        )
    target = version or declared

    notes = notes_file(repo, target)
    if not notes.exists():
        problems.append(Problem("notes", f"{notes.relative_to(repo)} is missing"))
    elif not notes.read_text(encoding="utf-8").strip():
        problems.append(Problem("notes", f"{notes.relative_to(repo)} is empty"))

    if not pre_release and live_check_report(repo, target) is None:
        problems.append(
            Problem(
                "live-check",
                f"no docs/live-checks/*-v{target}.md; pass --pre-release to ship without one",
            )
        )

    known = set(existing) if existing is not None else tags(repo)
    if f"v{target}" in known:
        problems.append(
            Problem("tag", f"tag v{target} already exists; published versions are not re-tagged")
        )
    return problems


def commands(repo: Path, version: str, *, pre_release: bool = False) -> list[str]:
    """What the owner runs after ``check`` is green."""
    name = repo.name
    lines = [
        f"cd {name}",
        f'git tag -a v{version} -m "{version}"',
        "git push origin main",
        f"git push origin v{version}",
        f'gh release create v{version} --title "{version}" '
        f"--notes-file docs/releases/{version}.md",
    ]
    if pre_release:
        lines[-1] += " --prerelease"
    return lines


def main(argv: list[str] | None = None) -> int:
    """Report the broken rules of one release, then print the commands."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("check",))
    parser.add_argument("repo", type=Path, help="integration repository")
    parser.add_argument("--version", default=None, help="version being released")
    parser.add_argument(
        "--pre-release", action="store_true", help="ship without a live check report"
    )
    parser.add_argument(
        "--print-commands", action="store_true", help="print the owner's commands"
    )
    arguments = parser.parse_args(argv)

    version = arguments.version or str(manifest(arguments.repo).get("version", ""))
    problems = check(arguments.repo, version, pre_release=arguments.pre_release)
    for problem in problems:
        print(f"[{problem.rule}] {problem.message}")
    if problems:
        print(f"{len(problems)} problems")
        return 1

    print(f"release {version} is ready to be created by the owner")
    if arguments.print_commands:
        print()
        for line in commands(arguments.repo, version, pre_release=arguments.pre_release):
            print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
