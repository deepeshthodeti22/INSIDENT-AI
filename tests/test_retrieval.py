from tools.evidence_retrieval import EvidenceIndex


def test_tfidf(evidence):
    results = EvidenceIndex(evidence).search('schema migration missing')
    assert results[0].evidence_id == evidence[0].evidence_id
    assert results[0].relevance_score > 0
    assert not EvidenceIndex(evidence).search('unrelatedxyz')
    assert not EvidenceIndex([]).search('error')
