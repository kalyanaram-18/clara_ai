## Overview

This project is a small internal-style automation product that turns messy demo and onboarding call transcripts into **versioned AI voice agent configurations**. It is designed to run **fully locally** using **pure Python**, **regex/keyword-based parsing**, and **JSON file storage**—no paid APIs or external LLMs required.

The automation simulates how a RevOps or CX team could operationalise Retell-style agents from raw sales and onboarding calls, while remaining deterministic and auditable.

## Architecture

- **Rule-based extraction layer**: `utils/parser.py` uses regular expressions and keyword detection to conservatively extract structured facts from plain-text transcripts into an `AccountMemo` model.
- **Account knowledge model**: `utils/account_memo.py` defines a validated dataclass that captures all operational knowledge about an account at a given version.
- **Prompt & agent spec generator**: `utils/prompt_generator.py` converts an `AccountMemo` into a Retell-style agent draft spec JSON, including explicit business-hours and after-hours call flows.
- **Versioned pipelines**:
  - `scripts/generate_v1_agent.py` builds **v1** from demo calls.
  - `scripts/update_agent_v2.py` applies onboarding updates to produce **v2** without clobbering unrelated fields.
- **Changelog & diffing**: `utils/diff.py` and `scripts/run_pipeline.py` compare v1 and v2 memos and emit markdown changelogs per account.
- **Batch runner & workflow**:
  - `scripts/run_pipeline.py` orchestrates batch processing over all accounts.
  - `workflows/pipeline.json` documents how this would be wired into an n8n workflow.

The system is **idempotent**: re-running the scripts overwrites the same JSON artefacts and changelogs without duplicating data.

## Data Flow

1. **Demo calls ingestion**
   - Plain-text transcripts are placed in `inputs/demo_calls`.
   - Filenames encode an `account_id` (e.g. `acme_demo_2026-03-04.txt` → `acme`).

2. **v1 generation**
   - `generate_v1_agent.py` parses each demo transcript into an `AccountMemo`.
   - A Retell-style agent spec is generated from that memo.
   - Outputs are written to:
     - `outputs/accounts/<account_id>/v1/account_memo.json`
     - `outputs/accounts/<account_id>/v1/agent_spec.json`

3. **Onboarding updates → v2**
   - Onboarding transcripts go into `inputs/onboarding_calls`.
   - `update_agent_v2.py` loads the existing v1 memo, parses onboarding updates into a second memo, and merges:
     - Non-empty scalar fields from onboarding overwrite v1.
     - List fields (services, questions/unknowns) are **unioned** and deduplicated.
   - v2 artefacts are written to:
     - `outputs/accounts/<account_id>/v2/account_memo.json`
     - `outputs/accounts/<account_id>/v2/agent_spec.json`

4. **Changelog generation**
   - `run_pipeline.py` computes JSON diffs between the v1 and v2 memos.
   - Human-readable markdown changelogs are written to:
     - `changelog/<account_id>_changes.md`

## Project Structure

- **`workflows/`**
  - `pipeline.json` – n8n-style description of the automation pipeline (file watchers, command execution, storage).
- **`scripts/`**
  - `generate_v1_agent.py` – build v1 memos and agent specs from demo transcripts.
  - `update_agent_v2.py` – merge onboarding updates into v2 memos and agent specs.
  - `run_pipeline.py` – batch runner that executes v1 generation, v2 updates, and changelog creation.
- **`utils/`**
  - `account_memo.py` – `AccountMemo` dataclass with validation and JSON helpers.
  - `parser.py` – rule-based transcript parser using regex/keywords; never hallucinates missing data.
  - `prompt_generator.py` – generates Retell-like agent spec JSON from an `AccountMemo`.
  - `diff.py` – generic dict diff + markdown changelog generator.
- **`templates/`**
  - Reserved for any future prompt or config templates; not required for core operation today.
- **`inputs/demo_calls/`**
  - Raw demo call transcripts (plain text).
- **`inputs/onboarding_calls/`**
  - Raw onboarding call transcripts (plain text).
- **`outputs/accounts/<account_id>/v1/`**
  - `account_memo.json` – structured knowledge snapshot after demo.
  - `agent_spec.json` – Retell-style agent draft spec (v1).
- **`outputs/accounts/<account_id>/v2/`**
  - `account_memo.json` – merged knowledge snapshot after onboarding.
  - `agent_spec.json` – Retell-style agent draft spec (v2).
- **`changelog/`**
  - `<account_id>_changes.md` – field-by-field diff between v1 and v2 memos.

## Setup Instructions

1. **Prerequisites**
   - Python 3.10+ installed locally.
   - Ability to run scripts from a terminal (PowerShell, bash, etc.).

2. **Install dependencies**

   From the project root:

   ```bash
   pip install -r requirements.txt
   ```

   The dependency set is intentionally minimal and uses only the standard library plus tooling for linting or formatting if you choose to add it.

3. **Prepare input folders**
   - Place demo call transcripts as `.txt` files in `inputs/demo_calls`.
   - Place onboarding call transcripts as `.txt` files in `inputs/onboarding_calls`.
   - Use filenames that start with a stable `account_id`, for example:
     - `acme_demo_2026-03-04.txt`
     - `acme_onboarding_2026-03-10.txt`

## Running the Pipeline

- **Generate v1 from demo calls only**

  ```bash
  python scripts/generate_v1_agent.py
  ```

- **Generate v2 from onboarding calls only (requires v1 first)**

  ```bash
  python scripts/update_agent_v2.py
  ```

- **Run the full batch pipeline (recommended)**

  ```bash
  python scripts/run_pipeline.py
  ```

  This will:

  - Process all demo transcripts to create/update v1 memos and agent specs.
  - Process all onboarding transcripts to create/update v2 memos and agent specs.
  - Generate or refresh markdown changelogs in `changelog/`.

All scripts are **idempotent**: running them multiple times with the same inputs will overwrite the same JSON and markdown outputs, without duplicating entries or compounding state.

## Dataset Usage

- **Transcript format**
  - Plain-text (UTF-8) transcripts from demo and onboarding calls.
  - The parser is intentionally conservative:
    - It looks for explicit patterns like “business hours are …” or “we offer …”.
    - If it cannot confidently match a pattern, the corresponding field is left empty.
    - A descriptive entry is added to `questions_or_unknowns` instead of guessing.

- **Batch processing**
  - Multiple accounts are supported by simply adding more transcript files.
  - `account_id` is derived from the filename stem up to the first underscore, e.g.:
    - `acme_demo_2026-03-04.txt` → `acme`.
    - `globex.txt` → `globex`.

## Outputs Explanation

- **`account_memo.json`**
  - An `AccountMemo` JSON representation containing:
    - `account_id`, `company_name`, `business_hours`, `office_address`
    - `services_supported`, `emergency_definition`
    - `emergency_routing_rules`, `non_emergency_routing_rules`
    - `call_transfer_rules`, `integration_constraints`
    - `after_hours_flow_summary`, `office_hours_flow_summary`
    - `questions_or_unknowns`, `notes`
  - This is the single source of truth for downstream automation (including prompt generation).

- **`agent_spec.json`**
  - A Retell-style draft configuration:
    - `agent_name`, `voice_style`, `system_prompt`
    - `key_variables`, `call_transfer_protocol`, `fallback_protocol`
    - `version` (`v1` or `v2`)
  - The `system_prompt` contains explicit **Business Hours** and **After Hours** flows without mentioning tools or function calls.

- **Changelogs (`changelog/<account_id>_changes.md`)**
  - Markdown table summarising field-level differences between v1 and v2 memos:
    - Field path (e.g. `business_hours`, `services_supported`)
    - Previous value
    - New value

## Limitations

- **Heuristic parsing**
  - The parser relies on simple regex and keyword patterns, so:
    - It may miss information if phrasing differs significantly from expected patterns.
    - It will never fabricate or infer values; ambiguous content is treated as unknown.
  - This is a design choice to avoid hallucinations and keep the system auditable.

- **Transcript format assumptions**
  - Assumes transcripts are reasonably clean, plain-text logs of spoken calls.
  - No built-in diarisation, timestamp handling, or advanced NLP.

- **Retell integration**
  - The agent spec is a **draft JSON shape**, not an officially versioned Retell schema.
  - Additional fields and adaptation would be needed to push configs directly to Retell.

## Future Improvements

- **Richer parsing**
  - Expand regex libraries and keyword dictionaries to cover more phrasing variants.
  - Add lightweight semantic cues (still rule-based) for better routing rule extraction.

- **Flow summaries**
  - Add optional logic to infer `office_hours_flow_summary` and `after_hours_flow_summary` from onboarding calls when phrasing is explicit.

- **Validation & tooling**
  - Add JSON schema validation for agent specs.
  - Integrate simple CLI commands for inspecting, diffing, and validating account configs.

- **Deeper workflow automation**
  - Extend `workflows/pipeline.json` into a fully deployable n8n workflow with error routes, notifications, and manual approval steps for publishing new versions.

