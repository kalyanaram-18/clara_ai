from __future__ import annotations

import logging
import os
import re
from typing import List, Tuple

from .account_memo import AccountMemo

logger = logging.getLogger(__name__)


COMPANY_NAME_PATTERNS = [
    re.compile(r"\b(?:this is|you're speaking with|we are)\s+([A-Z][\w&\s]+?)\b(?:\s+calling|,|\.|$)", re.IGNORECASE),
    re.compile(r"\bcompany\s+name\s+is\s+([A-Z][\w&\s]+)", re.IGNORECASE),
]

BUSINESS_HOURS_PATTERNS = [
    re.compile(r"\b(open|opening|business)\s+hours?\s+(?:are|from)\s+([^\.]+)", re.IGNORECASE),
    re.compile(r"\bwe'?re\s+open\s+from\s+([^\.]+)", re.IGNORECASE),
]

ADDRESS_PATTERNS = [
    re.compile(r"\baddress\s+(?:is|at)\s+([^\.]+)", re.IGNORECASE),
]

SERVICES_PATTERNS = [
    re.compile(r"\bwe\s+(?:offer|provide|handle|support)\s+([^\.]+)", re.IGNORECASE),
    re.compile(r"\bservices?\s+include\s+([^\.]+)", re.IGNORECASE),
]

EMERGENCY_DEFINITION_PATTERNS = [
    re.compile(r"\bby\s+emergency\s+we\s+mean\s+([^\.]+)", re.IGNORECASE),
    re.compile(r"\bemergency\s+means\s+([^\.]+)", re.IGNORECASE),
]

EMERGENCY_ROUTING_PATTERNS = [
    re.compile(r"\bemergency\s+calls?\s+(?:should|will)\s+([^\.]+)", re.IGNORECASE),
]

NON_EMERGENCY_ROUTING_PATTERNS = [
    re.compile(r"\bnon[-\s]?emergency\s+calls?\s+(?:should|will)\s+([^\.]+)", re.IGNORECASE),
]

TRANSFER_RULE_PATTERNS = [
    re.compile(r"\btransfer\s+the\s+call\s+to\s+([^\.]+)", re.IGNORECASE),
    re.compile(r"\bif\s+no\s+one\s+answers,\s*([^\.]+)", re.IGNORECASE),
]

INTEGRATION_CONSTRAINT_PATTERNS = [
    re.compile(r"\bwe\s+use\s+([^\.]+?)\s+for\s+our\s+CRM", re.IGNORECASE),
    re.compile(r"\bthe\s+system\s+can'?t\s+([^\.]+)", re.IGNORECASE),
]


def _extract_first(patterns: List[re.Pattern], text: str) -> Tuple[str | None, bool]:
    for pattern in patterns:
        match = pattern.search(text)
        if match:
            value = match.group(1).strip()
            if value:
                return value, True
    return None, False


def _extract_services(text: str) -> Tuple[List[str], bool]:
    for pattern in SERVICES_PATTERNS:
        match = pattern.search(text)
        if match:
            raw = match.group(1)
            parts = [p.strip(" .") for p in re.split(r",| and ", raw) if p.strip(" .")]
            if parts:
                return parts, True
    return [], False


def infer_account_id_from_filename(path: str) -> str:
    """
    Infer account_id from a transcript filename.

    Strategy: take the base filename without extension and, if present,
    split on the first underscore. Everything before the underscore is the id.
    """
    name = os.path.basename(path)
    stem, _ = os.path.splitext(name)
    if "_" in stem:
        return stem.split("_", 1)[0]
    return stem


def parse_transcript_to_memo(transcript_text: str, account_id: str, *, source_label: str) -> AccountMemo:
    """
    Parse a single transcript into an AccountMemo.

    This is deliberately conservative: if a field cannot be confidently
    extracted, it is left empty and a note is appended to questions_or_unknowns.
    """
    text = transcript_text.replace("\n", " ")

    questions: List[str] = []

    company_name, found_company = _extract_first(COMPANY_NAME_PATTERNS, text)
    if not found_company:
        questions.append(f"Company name not clearly specified in {source_label}.")

    business_hours, found_hours = _extract_first(BUSINESS_HOURS_PATTERNS, text)
    if not found_hours:
        questions.append(f"Business hours not clearly specified in {source_label}.")

    office_address, found_address = _extract_first(ADDRESS_PATTERNS, text)
    if not found_address:
        questions.append(f"Office address not clearly specified in {source_label}.")

    services_supported, found_services = _extract_services(text)
    if not found_services:
        questions.append(f"Services supported not clearly enumerated in {source_label}.")

    emergency_definition, found_em_def = _extract_first(EMERGENCY_DEFINITION_PATTERNS, text)
    if not found_em_def:
        questions.append(f"Emergency definition not clearly specified in {source_label}.")

    emergency_routing_rules, found_em_route = _extract_first(EMERGENCY_ROUTING_PATTERNS, text)
    if not found_em_route:
        questions.append(f"Emergency routing rules not clearly specified in {source_label}.")

    non_emergency_routing_rules, found_non_em = _extract_first(NON_EMERGENCY_ROUTING_PATTERNS, text)
    if not found_non_em:
        questions.append(f"Non-emergency routing rules not clearly specified in {source_label}.")

    call_transfer_rules, found_transfer = _extract_first(TRANSFER_RULE_PATTERNS, text)
    if not found_transfer:
        questions.append(f"Call transfer rules not clearly specified in {source_label}.")

    integration_constraints, found_integrations = _extract_first(INTEGRATION_CONSTRAINT_PATTERNS, text)
    if not found_integrations:
        questions.append(f"Integration constraints not clearly specified in {source_label}.")

    memo = AccountMemo(
        account_id=account_id,
        company_name=company_name,
        business_hours=business_hours,
        office_address=office_address,
        services_supported=services_supported,
        emergency_definition=emergency_definition,
        emergency_routing_rules=emergency_routing_rules,
        non_emergency_routing_rules=non_emergency_routing_rules,
        call_transfer_rules=call_transfer_rules,
        integration_constraints=integration_constraints,
        after_hours_flow_summary=None,
        office_hours_flow_summary=None,
        questions_or_unknowns=questions,
        notes=None,
    )

    logger.debug("Parsed transcript into AccountMemo for %s", account_id)
    return memo

