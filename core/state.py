from dataclasses import dataclass, field
from schemas import Evidence


@dataclass
class InvestigationState:
    incident_id: str
    evidence: list[Evidence] = field(default_factory=list)
    audit: list[dict] = field(default_factory=list)
    tool_calls: int = 0
    max_tool_calls: int = 140
    max_evidence: int = 600
    bytes_read: int = 0
    max_bytes: int = 10 * 1024 * 1024
    source_limit: int | None = None
    coverage: list[dict] = field(default_factory=list)
