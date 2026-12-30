from schemas import Assessment
from safety.evidence_validator import validate_diagnosis, claim_ids


def assess(client, diagnosis, evidence):
    validate_diagnosis(diagnosis, evidence)
    cited = claim_ids(diagnosis)
    return client.run(Assessment,
        'Independently audit the proposed diagnosis against cited snippets. Check causal support, competing explanations and contradictions. Reject unsupported claims even if their citation IDs exist. No remediation execution is possible. Return concise verification findings, not chain-of-thought.',
        {'diagnosis': diagnosis.model_dump(), 'evidence': [item.model_dump() for item in evidence if item.evidence_id in cited]})
