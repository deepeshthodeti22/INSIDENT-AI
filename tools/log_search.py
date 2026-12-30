from tools.evidence_retrieval import EvidenceIndex


def search_logs(query, source_id, evidence):
    """Search only registered, already-redacted evidence from a specified source."""
    return EvidenceIndex(evidence).search(query, source_id=source_id)
