from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import List


ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from utils.account_memo import AccountMemo
from utils.parser import parse_transcript_to_memo, infer_account_id_from_filename
from utils.prompt_generator import generate_retell_agent_spec, agent_spec_to_json


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)
logger = logging.getLogger("update_agent_v2")


ONBOARDING_INPUT_DIR = ROOT_DIR / "inputs" / "onboarding_calls"
OUTPUT_BASE_DIR = ROOT_DIR / "outputs" / "accounts"


def _merge_memos(base: AccountMemo, updates: AccountMemo) -> AccountMemo:
    """
    Merge two memos, treating `base` as v1 and `updates` as onboarding-derived
    information.

    Non-empty scalar fields from `updates` overwrite the corresponding
    fields in `base`. List fields are merged by union. Questions and notes
    from both versions are kept.
    """
    merged_data = base.to_dict()
    updates_data = updates.to_dict()

    list_fields = {"services_supported", "questions_or_unknowns"}

    for key, new_val in updates_data.items():
        if key == "account_id":
            continue  # keep original id from base

        if key in list_fields:
            old_list = merged_data.get(key) or []
            combined: List[str] = sorted({*(old_list or []), *(new_val or [])})
            merged_data[key] = combined
            continue

        if isinstance(new_val, str):
            if new_val.strip():
                merged_data[key] = new_val
        elif new_val is not None:
            merged_data[key] = new_val

    return AccountMemo.from_dict(merged_data)


def process_onboarding_transcript(path: Path) -> None:
    logger.info("Processing onboarding transcript %s", path)

    text = path.read_text(encoding="utf-8")
    account_id = infer_account_id_from_filename(str(path))

    v1_dir = OUTPUT_BASE_DIR / account_id / "v1"
    v1_memo_path = v1_dir / "account_memo.json"

    if not v1_memo_path.exists():
        logger.warning(
            "No v1 memo found for account %s (expected at %s). Skipping.",
            account_id,
            v1_memo_path,
        )
        return

    base_memo = AccountMemo.from_json(v1_memo_path.read_text(encoding="utf-8"))
    onboarding_memo = parse_transcript_to_memo(
        text, account_id=account_id, source_label=f"onboarding call ({path.name})"
    )

    merged_memo = _merge_memos(base_memo, onboarding_memo)

    v2_dir = OUTPUT_BASE_DIR / account_id / "v2"
    v2_dir.mkdir(parents=True, exist_ok=True)

    v2_memo_path = v2_dir / "account_memo.json"
    v2_agent_path = v2_dir / "agent_spec.json"

    v2_memo_json = merged_memo.to_json()
    v2_agent_spec = generate_retell_agent_spec(merged_memo, version="v2")
    v2_agent_json = agent_spec_to_json(v2_agent_spec)

    v2_memo_path.write_text(v2_memo_json, encoding="utf-8")
    v2_agent_path.write_text(v2_agent_json, encoding="utf-8")

    logger.info("Wrote v2 memo and agent spec for account %s", account_id)


def main() -> None:
    if not ONBOARDING_INPUT_DIR.exists():
        logger.warning("Onboarding input directory %s does not exist; nothing to do.", ONBOARDING_INPUT_DIR)
        return

    files = sorted(p for p in ONBOARDING_INPUT_DIR.iterdir() if p.is_file())
    if not files:
        logger.warning("No onboarding transcripts found in %s", ONBOARDING_INPUT_DIR)
        return

    for path in files:
        try:
            process_onboarding_transcript(path)
        except Exception as exc:  # pylint: disable=broad-except
            logger.exception("Failed to process onboarding transcript %s: %s", path, exc)


if __name__ == "__main__":
    main()

