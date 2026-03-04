from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Any, List

from flask import Flask, render_template, abort


ROOT_DIR = Path(__file__).resolve().parent
OUTPUT_BASE_DIR = ROOT_DIR / "outputs" / "accounts"
CHANGELOG_DIR = ROOT_DIR / "changelog"

app = Flask(__name__, template_folder=str(ROOT_DIR / "templates"))


def _list_accounts() -> List[str]:
    if not OUTPUT_BASE_DIR.exists():
        return []
    return sorted(
        d.name for d in OUTPUT_BASE_DIR.iterdir() if d.is_dir()
    )


def _load_json(path: Path) -> Dict[str, Any] | None:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


@app.route("/")
def index() -> str:
    accounts = []
    for account_id in _list_accounts():
        v1_dir = OUTPUT_BASE_DIR / account_id / "v1"
        v2_dir = OUTPUT_BASE_DIR / account_id / "v2"
        accounts.append(
            {
                "id": account_id,
                "has_v1": (v1_dir / "account_memo.json").exists(),
                "has_v2": (v2_dir / "account_memo.json").exists(),
            }
        )
    return render_template("index.html", accounts=accounts)


@app.route("/accounts/<account_id>")
def account_detail(account_id: str) -> str:
    account_dir = OUTPUT_BASE_DIR / account_id
    if not account_dir.exists():
        abort(404)

    v1_memo = _load_json(account_dir / "v1" / "account_memo.json")
    v1_agent = _load_json(account_dir / "v1" / "agent_spec.json")
    v2_memo = _load_json(account_dir / "v2" / "account_memo.json")
    v2_agent = _load_json(account_dir / "v2" / "agent_spec.json")

    changelog_path = CHANGELOG_DIR / f"{account_id}_changes.md"
    has_changelog = changelog_path.exists()

    return render_template(
        "account.html",
        account_id=account_id,
        v1_memo=v1_memo,
        v1_agent=v1_agent,
        v2_memo=v2_memo,
        v2_agent=v2_agent,
        has_changelog=has_changelog,
    )


@app.route("/accounts/<account_id>/changelog")
def account_changelog(account_id: str) -> str:
    changelog_path = CHANGELOG_DIR / f"{account_id}_changes.md"
    if not changelog_path.exists():
        abort(404)
    markdown_text = changelog_path.read_text(encoding="utf-8")
    return render_template(
        "changelog.html",
        account_id=account_id,
        changelog_markdown=markdown_text,
    )


if __name__ == "__main__":
    # Simple local dev server
    app.run(host="127.0.0.1", port=5000, debug=True)

