from __future__ import annotations

from dataclasses import asdict, is_dataclass
from typing import Any, Dict, List, Tuple


def _normalise_obj(obj: Any) -> Any:
    if is_dataclass(obj):
        return asdict(obj)
    return obj


def diff_dicts(old: Dict[str, Any], new: Dict[str, Any], prefix: str = "") -> List[Tuple[str, Any, Any]]:
    """
    Compute a simple diff between two JSON-serialisable dicts.

    Returns a list of (field_path, old_value, new_value). Field paths use dot
    notation for nesting and numeric indices for lists.
    """
    changes: List[Tuple[str, Any, Any]] = []

    all_keys = set(old.keys()) | set(new.keys())
    for key in sorted(all_keys):
        old_val = old.get(key)
        new_val = new.get(key)
        path = f"{prefix}.{key}" if prefix else key

        if isinstance(old_val, dict) and isinstance(new_val, dict):
            changes.extend(diff_dicts(old_val, new_val, prefix=path))
        elif isinstance(old_val, list) and isinstance(new_val, list):
            if old_val != new_val:
                changes.append((path, old_val, new_val))
        else:
            if old_val != new_val:
                changes.append((path, old_val, new_val))

    return changes


def generate_markdown_changelog(account_id: str, v1_data: Dict[str, Any], v2_data: Dict[str, Any]) -> str:
    """
    Generate a human-readable markdown changelog between two versions
    of an account memo or agent spec.
    """
    v1_norm = _normalise_obj(v1_data)
    v2_norm = _normalise_obj(v2_data)

    changes = diff_dicts(v1_norm, v2_norm)

    if not changes:
        return f"# Changes for account {account_id}\n\nNo differences detected between v1 and v2.\n"

    lines: List[str] = [
        f"# Changes for account {account_id}",
        "",
        "The following fields changed between **v1** and **v2**:",
        "",
        "| Field | Previous value | New value |",
        "|-------|----------------|-----------|",
    ]

    def _fmt(val: Any) -> str:
        if val is None:
            return "_None_"
        if isinstance(val, (dict, list)):
            return f"`{val}`"
        text = str(val)
        text = text.replace("|", "\\|")
        return text if text else "_empty_"

    for field_path, old_val, new_val in changes:
        lines.append(f"| `{field_path}` | {_fmt(old_val)} | {_fmt(new_val)} |")

    lines.append("")
    return "\n".join(lines)

