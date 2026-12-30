from schemas import Diagnosis, ApprovalPackage


def claim_ids(diagnosis: Diagnosis):
    claims = diagnosis.classification_claims + diagnosis.hypotheses_considered + diagnosis.causal_chain + diagnosis.contradictions
    if diagnosis.selected_root_cause:
        claims.append(diagnosis.selected_root_cause)
    return {eid for claim in claims for eid in claim.evidence_ids}


def validate_diagnosis(diagnosis, evidence):
    known = {item.evidence_id for item in evidence}
    missing = claim_ids(diagnosis) - known
    if missing:
        raise ValueError('Unknown evidence citations: ' + ', '.join(sorted(missing)))
    if (diagnosis.incident_decision != 'inconclusive' or diagnosis.failure_domain != 'unknown' or diagnosis.severity != 'unknown') and not diagnosis.classification_claims:
        raise ValueError('Classification requires cited evidence.')
    if diagnosis.selected_root_cause is None and diagnosis.confidence > 0:
        raise ValueError('Root-cause confidence must be zero when inconclusive.')


def validate_package(package: ApprovalPackage):
    known = {item.evidence_id for item in package.evidence}
    validate_diagnosis(package.diagnosis, package.evidence)
    if set(package.recommendation.evidence_ids) - known:
        raise ValueError('Recommendation cites unknown evidence.')
    for item in package.timeline:
        if item.get('evidence_id') not in known:
            raise ValueError('Timeline cites unknown evidence.')
    for edge in package.dependency_graph.get('edges', []):
        if edge.get('evidence_id') not in known:
            raise ValueError('Dependency cites unknown evidence.')
