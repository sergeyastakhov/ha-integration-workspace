"""Print a config flow form the way the Home Assistant front end reads it.

The schema a flow returns and the form a user sees are two different objects: the
front end builds the initial values from ``default`` and, when it is absent, from the
first entry of the legacy ``options`` list. A claim like "the field starts empty" is
therefore a claim about this output, not about the ``probatio`` schema.

Run it inside a repository that has Home Assistant installed:

    python tools/flow_schema.py custom_components.eletechsup.config_flow:_user_schema
    python tools/flow_schema.py custom_components.eletechsup.config_flow:_user_schema --json

The ``--json`` form is meant for a change: paste it into the design or the live check
report instead of describing the field in prose.
"""

from __future__ import annotations

import argparse
import importlib
import json
import sys
from typing import Any


def load_schema(target: str) -> Any:
    """Import ``module:function`` and call it; the function returns a schema."""
    module_name, separator, attribute = target.partition(":")
    if not separator or not attribute:
        message = f"expected module:function, got {target!r}"
        raise SystemExit(message)
    module = importlib.import_module(module_name)
    return getattr(module, attribute)()


def field_list(schema: Any) -> list[dict[str, Any]]:
    """The field list Home Assistant sends to the front end for this schema."""
    import probatio

    from homeassistant.helpers import config_validation as cv

    return probatio.to_field_list(schema, custom_serializer=cv.custom_serializer)


def summarise(fields: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep the facts that decide what a user sees, one row per field."""
    rows: list[dict[str, Any]] = []
    for field in fields:
        selector = field.get("selector") or {}
        kind, config = next(iter(selector.items()), (None, {}))
        legacy = field.get("options") or []
        rows.append(
            {
                "name": field.get("name"),
                "required": bool(field.get("required")),
                "default": field.get("default", "<none>"),
                "selector": kind,
                "options": config.get("options", []),
                "legacy_options": [
                    pair[0] for pair in legacy if isinstance(pair, list) and pair
                ],
            }
        )
    return rows


def render(rows: list[dict[str, Any]]) -> str:
    """A table narrow enough to read in a terminal."""
    lines = [
        f"{'field':<16}{'required':<10}{'default':<12}{'selector':<12}options",
        "-" * 78,
    ]
    for row in rows:
        lines.append(
            f"{str(row['name']):<16}{str(row['required']):<10}"
            f"{str(row['default']):<12}{str(row['selector']):<12}"
            f"{row['options']}"
        )
        if row["legacy_options"] != row["options"]:
            lines.append(
                f"{'':<50}legacy options: {row['legacy_options']} "
                "(what the front end preselects from)"
            )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """Print the form of one schema, as a table or as JSON."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", help="module:function returning the step schema")
    parser.add_argument("--json", action="store_true", help="print the parsed field list")
    arguments = parser.parse_args(argv)

    rows = summarise(field_list(load_schema(arguments.target)))
    print(json.dumps(rows, indent=1, ensure_ascii=False) if arguments.json else render(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
