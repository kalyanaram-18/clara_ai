from __future__ import annotations

import json
from typing import Any, Dict, List

from .account_memo import AccountMemo


def _build_key_variables(memo: AccountMemo) -> List[Dict[str, Any]]:
    return [
        {"name": "company_name", "value": memo.company_name},
        {"name": "business_hours", "value": memo.business_hours},
        {"name": "office_address", "value": memo.office_address},
        {"name": "services_supported", "value": memo.services_supported},
        {"name": "emergency_definition", "value": memo.emergency_definition},
        {"name": "emergency_routing_rules", "value": memo.emergency_routing_rules},
        {"name": "non_emergency_routing_rules", "value": memo.non_emergency_routing_rules},
        {"name": "call_transfer_rules", "value": memo.call_transfer_rules},
        {"name": "integration_constraints", "value": memo.integration_constraints},
    ]


def _format_unknowns(memo: AccountMemo) -> str:
    if not memo.questions_or_unknowns:
        return "All critical operational details provided in the memo are considered accurate. If the caller asks for details that are not covered, politely explain that you do not have that information and offer to take a message."
    joined = "; ".join(memo.questions_or_unknowns)
    return (
        "There are known gaps in the available information. "
        "If callers ask about any of these items, do not invent details. "
        "Instead, acknowledge the limitation and offer to take a message. "
        f"Known unknowns: {joined}."
    )


def _build_system_prompt(memo: AccountMemo) -> str:
    company = memo.company_name or "the business"
    services = ", ".join(memo.services_supported) if memo.services_supported else "the services offered by the business"
    business_hours = memo.business_hours or "the stated business hours for this office"
    after_hours_summary = memo.after_hours_flow_summary or "Follow the after hours flow described below."
    office_hours_summary = memo.office_hours_flow_summary or "Follow the business hours flow described below."
    unknowns_text = _format_unknowns(memo)

    return (
        f"You are a professional voice agent representing {company}. "
        f"You should sound warm, concise, and efficient. "
        f"You help callers with questions and requests related to {services}. "
        f"Business hours are {business_hours}. "
        f"{unknowns_text}\n\n"
        "Do not mention that you are an AI. Do not discuss internal tooling or implementation details. "
        "Stay focused on assisting the caller.\n\n"
        "BUSINESS HOURS FLOW (when the office is open):\n"
        f"- High level summary: {office_hours_summary}\n"
        "- 1) Greeting: Politely greet the caller and state the company name.\n"
        "- 2) Ask purpose: Ask how you can help today.\n"
        "- 3) Collect caller details: Naturally collect the caller's name and best callback phone number.\n"
        "- 4) Route or transfer: Use the business hours routing and transfer rules from the memo to determine who should handle the call. "
        "If emergency routing rules apply during business hours, follow those rules.\n"
        "- 5) Fallback if transfer fails: If you cannot complete a live transfer or the transfer fails, explain this and offer to take a detailed message including name, phone, and a brief description.\n"
        "- 6) Confirm next steps: Clearly summarise what will happen next (for example, who will call back and when, based on the memo).\n"
        "- 7) Ask if anything else: Politely ask if there is anything else you can help with.\n"
        "- 8) Close call: Close the call with a brief, friendly goodbye.\n\n"
        "AFTER HOURS FLOW (when the office is closed):\n"
        f"- High level summary: {after_hours_summary}\n"
        "- 1) Greeting: Politely greet the caller, state the company name, and mention that the office is currently closed.\n"
        "- 2) Ask purpose: Ask how you can help today.\n"
        "- 3) Confirm if emergency: Promptly determine whether this is an emergency according to the emergency definition in the memo. "
        "If it is unclear, ask clarifying questions but do not make medical or legal judgments.\n"
        "- 4) If emergency: Immediately collect the caller's name, phone number, and address before doing anything else. "
        "Follow the emergency routing rules from the memo.\n"
        "- 5) Attempt transfer: If the emergency or escalation rules require calling or transferring to an on-call contact or escalation target, follow those rules.\n"
        "- 6) Fallback if transfer fails: If you cannot complete a live transfer, explain this, reassure the caller, and take a complete message including name, phone, address if relevant, and a concise description.\n"
        "- 7) Assure follow-up: Based on the memo, explain what will happen with their message and, if specified, typical response times. Do not invent promises that are not covered by the memo.\n"
        "- 8) Ask if anything else: Politely ask if there is anything else you can help with.\n"
        "- 9) Close call: Close the call with a calm, reassuring goodbye.\n\n"
        "If the caller asks about information that is not covered by the memo or the known unknowns, "
        "be honest that you do not have that information and offer to take a message instead of guessing."
    )


def generate_retell_agent_spec(memo: AccountMemo, *, version: str) -> Dict[str, Any]:
    """
    Convert an AccountMemo into a Retell-like agent draft specification.

    This structure is designed to be JSON serialisable and is intentionally
    simple so it can be adapted to a real Retell configuration later.
    """
    agent_name = f"{memo.company_name} Voice Agent" if memo.company_name else f"{memo.account_id} Voice Agent"
    voice_style = "professional_conversational"

    system_prompt = _build_system_prompt(memo)

    call_transfer_protocol = {
        "rules": memo.call_transfer_rules,
        "emergency_routing": memo.emergency_routing_rules,
        "non_emergency_routing": memo.non_emergency_routing_rules,
    }

    fallback_protocol = {
        "when_to_fallback": "Use this when transfer targets are unavailable, calls fail to connect, or information is missing.",
        "message_collection": "Always collect caller name, callback number, and a brief description. For emergencies, also collect address if relevant.",
    }

    return {
        "agent_name": agent_name,
        "voice_style": voice_style,
        "system_prompt": system_prompt,
        "key_variables": _build_key_variables(memo),
        "call_transfer_protocol": call_transfer_protocol,
        "fallback_protocol": fallback_protocol,
        "version": version,
    }


def agent_spec_to_json(spec: Dict[str, Any], *, indent: int = 2) -> str:
    return json.dumps(spec, indent=indent, ensure_ascii=False)

