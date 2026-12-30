"""Strict, bounded models shared by UI, agents and persistence."""
from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4
from pydantic import BaseModel, ConfigDict, Field


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


class Model(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)


class Incident(Model):
    incident_id: str = Field(default_factory=lambda: str(uuid4()), pattern=r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$')
    summary: str = Field(min_length=3, max_length=10000)
    created_at: str = Field(default_factory=utcnow)


class Evidence(Model):
    evidence_id: str = Field(default_factory=lambda: 'ev_' + uuid4().hex[:16])
    source_id: str
    source_type: str
    source_name: str
    file_path: str
    record_reference: str = ''
    timestamp: str | None = None
    retrieved_at: str = Field(default_factory=utcnow)
    snippet: str = Field(max_length=4000)
    relevance_score: float | None = None
    redaction_status: Literal['clean', 'redacted'] = 'clean'
    tool_name: str


class Claim(Model):
    text: str = Field(min_length=1, max_length=2000)
    evidence_ids: list[str] = Field(min_length=1, max_length=30)


class Hypothesis(Model):
    hypothesis: str = Field(max_length=1000)
    query: str = Field(max_length=500)


class Plan(Model):
    hypotheses: list[Hypothesis] = Field(min_length=2, max_length=5)


class Diagnosis(Model):
    incident_decision: Literal['incident', 'false_alarm', 'inconclusive'] = 'inconclusive'
    failure_domain: str = Field(default='unknown', max_length=200)
    severity: Literal['critical', 'high', 'medium', 'low', 'unknown'] = 'unknown'
    classification_claims: list[Claim] = Field(default_factory=list, max_length=10)
    hypotheses_considered: list[Claim] = Field(default_factory=list, max_length=10)
    selected_root_cause: Claim | None = None
    causal_chain: list[Claim] = Field(default_factory=list, max_length=15)
    confidence: float = Field(default=0.0, ge=0, le=1)
    confidence_rationale: str = Field(default='Manual assessment required.', max_length=2000)
    contradictions: list[Claim] = Field(default_factory=list, max_length=10)
    missing_evidence: list[str] = Field(default_factory=list, max_length=20)


class Recommendation(Model):
    proposed_remediation: list[str] = Field(default_factory=lambda: ['Manual assessment required; review cited evidence before proposing a change.'], min_length=1, max_length=15)
    evidence_ids: list[str] = Field(default_factory=list, max_length=30)
    risks: list[str] = Field(default_factory=lambda: ['Changing a system before diagnosis may worsen the incident.'], min_length=1, max_length=15)
    impact: str = Field(default='No changes executed. Operational impact remains unverified.', min_length=1, max_length=2000)
    validation_plan: list[str] = Field(default_factory=lambda: ['Confirm scope, baseline and affected services with the system owner.'], min_length=1, max_length=15)
    rollback_plan: list[str] = Field(default_factory=lambda: ['Prepare a system-specific rollback plan before any separately authorized change.'], min_length=1, max_length=15)


class Assessment(Model):
    accepted: bool
    unsupported_claims: list[str] = Field(default_factory=list, max_length=20)
    missing_evidence: list[str] = Field(default_factory=list, max_length=20)


class Usage(Model):
    model_name: str = 'none'
    model_version: str = 'not supplied'
    prompt_version: str = 'incidentai-v1'
    input_tokens: int | None = None
    output_tokens: int | None = None
    tool_call_total: int = 0
    external_services_used: list[str] = Field(default_factory=list)


class Decision(Model):
    decision: Literal['pending', 'approved', 'rejected', 'revision_requested'] = 'pending'
    note: str = Field(default='', max_length=3000)
    timestamp: str = Field(default_factory=utcnow)


class ApprovalPackage(Model):
    incident: Incident
    status: Literal['awaiting_approval', 'manual_assessment_required']
    llm_status: str
    diagnosis: Diagnosis
    recommendation: Recommendation
    investigation_plan: Plan | None = None
    timeline: list[dict] = Field(default_factory=list, max_length=300)
    dependency_graph: dict = Field(default_factory=dict)
    evidence: list[Evidence] = Field(max_length=600)
    human_decision: Decision = Field(default_factory=Decision)
    timestamp: str = Field(default_factory=utcnow)
    usage: Usage = Field(default_factory=Usage)
    coverage: dict = Field(default_factory=dict)
