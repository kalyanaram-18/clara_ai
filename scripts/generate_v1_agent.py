from __future__ import annotations

import logging
import sys
from pathlib import Path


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
logger = logging.getLogger("generate_v1_agent")


DEMO_INPUT_DIR = ROOT_DIR / "inputs" / "demo_calls"
OUTPUT_BASE_DIR = ROOT_DIR / "outputs" / "accounts"


def process_demo_transcript(path: Path) -> None:
    logger.info("Processing demo transcript %s", path)
    text = path.read_text(encoding="utf-8")

    account_id = infer_account_id_from_filename(str(path))
    memo = parse_transcript_to_memo(text, account_id=account_id, source_label=f"demo call ({path.name})")

    account_dir = OUTPUT_BASE_DIR / account_id / "v1"
    account_dir.mkdir(parents=True, exist_ok=True)

    memo_path = account_dir / "account_memo.json"
    agent_path = account_dir / "agent_spec.json"

    memo_json = memo.to_json()
    agent_spec = generate_retell_agent_spec(memo, version="v1")
    agent_json = agent_spec_to_json(agent_spec)

    memo_path.write_text(memo_json, encoding="utf-8")
    agent_path.write_text(agent_json, encoding="utf-8")

    logger.info("Wrote v1 memo and agent spec for account %s", account_id)


def main() -> None:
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


if __name__ == "__main__":
    main()

