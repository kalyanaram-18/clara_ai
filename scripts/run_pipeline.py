from __future__ import annotations

import logging
import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from utils.account_memo import AccountMemo
from utils.diff import generate_markdown_changelog
from scripts.generate_v1_agent import process_demo_transcript
from scripts.update_agent_v2 import process_onboarding_transcript
from utils.parser import infer_account_id_from_filename


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)
logger = logging.getLogger("run_pipeline")


DEMO_INPUT_DIR = ROOT_DIR / "inputs" / "demo_calls"
ONBOARDING_INPUT_DIR = ROOT_DIR / "inputs" / "onboarding_calls"
OUTPUT_BASE_DIR = ROOT_DIR / "outputs" / "accounts"
CHANGELOG_DIR = ROOT_DIR / "changelog"


def _generate_changelog_for_account(account_id: str) -> None:
    v1_memo_path = OUTPUT_BASE_DIR / account_id / "v1" / "account_memo.json"
    v2_memo_path = OUTPUT_BASE_DIR / account_id / "v2" / "account_memo.json"

    if not (v1_memo_path.exists() and v2_memo_path.exists()):
        logger.info(
            "Skipping changelog for %s because v1 or v2 memo is missing (%s, %s).",
            account_id,
            v1_memo_path,
            v2_memo_path,
        )
        return

    v1_memo = AccountMemo.from_json(v1_memo_path.read_text(encoding="utf-8"))
    v2_memo = AccountMemo.from_json(v2_memo_path.read_text(encoding="utf-8"))

    changelog_markdown = generate_markdown_changelog(
        account_id=account_id,
        v1_data=v1_memo.to_dict(),
        v2_data=v2_memo.to_dict(),
    )

    CHANGELOG_DIR.mkdir(parents=True, exist_ok=True)
    changelog_path = CHANGELOG_DIR / f"{account_id}_changes.md"
    changelog_path.write_text(changelog_markdown, encoding="utf-8")

    logger.info("Wrote changelog for account %s to %s", account_id, changelog_path)


def run_v1_generation() -> None:
    if not DEMO_INPUT_DIR.exists():
        logger.warning("Demo input directory %s does not exist; nothing to do.", DEMO_INPUT_DIR)
        return

    files = sorted(p for p in DEMO_INPUT_DIR.iterdir() if p.is_file())
    if not files:
        logger.warning("No demo transcripts found in %s", DEMO_INPUT_DIR)
        return

    for path in files:
        try:
            process_demo_transcript(path)
        except Exception as exc:  # pylint: disable=broad-except
            logger.exception("Failed to process demo transcript %s: %s", path, exc)


def run_v2_updates_and_changelogs() -> None:
    if not ONBOARDING_INPUT_DIR.exists():
        logger.warning("Onboarding input directory %s does not exist; nothing to do.", ONBOARDING_INPUT_DIR)
        return

    files = sorted(p for p in ONBOARDING_INPUT_DIR.iterdir() if p.is_file())
    if not files:
        logger.warning("No onboarding transcripts found in %s", ONBOARDING_INPUT_DIR)
        return

    processed_accounts: set[str] = set()

    for path in files:
        try:
            process_onboarding_transcript(path)
            account_id = infer_account_id_from_filename(str(path))
            processed_accounts.add(account_id)
        except Exception as exc:  # pylint: disable=broad-except
            logger.exception("Failed to process onboarding transcript %s: %s", path, exc)

    for account_id in sorted(processed_accounts):
        try:
            _generate_changelog_for_account(account_id)
        except Exception as exc:  # pylint: disable=broad-except
            logger.exception("Failed to generate changelog for account %s: %s", account_id, exc)


def main() -> None:
    logger.info("Starting full pipeline run.")
    run_v1_generation()
    run_v2_updates_and_changelogs()
    logger.info("Pipeline run completed.")


if __name__ == "__main__":
    main()

