from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import List, Optional, Any, Dict
import json


@dataclass
class AccountMemo:
    """
    Structured representation of all operational knowledge we have
    about an account at a given point in time.
    """

    account_id: str
    company_name: Optional[str] = None
    business_hours: Optional[str] = None
    office_address: Optional[str] = None
    services_supported: List[str] = field(default_factory=list)
    emergency_definition: Optional[str] = None
    emergency_routing_rules: Optional[str] = None
    non_emergency_routing_rules: Optional[str] = None
    call_transfer_rules: Optional[str] = None
    integration_constraints: Optional[str] = None
    after_hours_flow_summary: Optional[str] = None
    office_hours_flow_summary: Optional[str] = None
    questions_or_unknowns: List[str] = field(default_factory=list)
    notes: Optional[str] = None

    def __post_init__(self) -> None:
        if not self.account_id or not self.account_id.strip():
            raise ValueError("account_id must be a non-empty string")

        # Normalise strings: strip whitespace and convert empty strings to None
        for field_name, field_def in self.__dataclass_fields__.items():  # type: ignore[attr-defined]
            value = getattr(self, field_name)
            if isinstance(value, str):
                cleaned = value.strip()
                setattr(self, field_name, cleaned if cleaned else None)

        # Deduplicate lists
        self.services_supported = sorted(
            {s.strip() for s in self.services_supported if s and s.strip()}
        )
        self.questions_or_unknowns = sorted(
            {q.strip() for q in self.questions_or_unknowns if q and q.strip()}
        )

    def to_dict(self) -> Dict[str, Any]:
        """Return a JSON-serialisable dict representation."""
        return asdict(self)

    def to_json(self, *, indent: int = 2) -> str:
        """Serialise the memo to a JSON string."""
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AccountMemo":
        """Create an AccountMemo from a dict, with basic validation."""
        return cls(**data)

    @classmethod
    def from_json(cls, raw: str) -> "AccountMemo":
        """Create an AccountMemo from a JSON string."""
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("AccountMemo JSON must represent an object")
        return cls.from_dict(data)

