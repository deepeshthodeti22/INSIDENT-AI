import pytest
from tools.anomaly_detection import detect_anomalies
from tools.dependency_graph import build_dependency_graph
from tools.timeline import build_timeline


def test_insufficient():
    assert detect_anomalies([[1], [2]])['status'] == 'anomaly detection skipped: insufficient baseline data'


def test_sufficient():
    assert any(row['row'] == 41 for row in detect_anomalies([[1.0]] * 40 + [[1000.0]])['rows'])
    with pytest.raises(ValueError):
        detect_anomalies([[float('nan')]] * 30)


def test_graph_timeline():
    assert build_dependency_graph([{'source':'api', 'target':'db', 'evidence_id':'e1'}])['is_acyclic']
    events = [{'timestamp':'2025-01-01T02:00:00+02:00'}, {'timestamp':'2025-01-01T00:30:00Z'}]
    assert build_timeline(events)[0] == events[0]
