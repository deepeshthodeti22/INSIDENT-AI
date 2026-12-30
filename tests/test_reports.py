import json
import pytest
from core.orchestrator import Orchestrator
from reports.generator import export_package
from schemas import Claim


def test_offline_reports_and_human_decision(tmp_path):
    source = tmp_path / 'input.log'
    original = '2025-01-01T10:00:00Z ERROR schema column missing password=hunter2\n'
    source.write_text(original)
    app = Orchestrator(tmp_path / 'state')
    package, trace = app.investigate('Schema error', [source])
    assert package.llm_status == 'LLM unavailable'
    assert package.diagnosis.selected_root_cause is None
    assert package.status == 'manual_assessment_required'
    for decision in ('approved', 'rejected', 'revision_requested'):
        app.decide(package, decision, 'Reviewed user@example.com', trace)
    assert len(app.database.load('human_decisions', package.incident.incident_id)) == 3
    assert sum(event['operation'] == 'human_decision' for event in trace) == 3
    output = tmp_path / 'export'
    export_package(package, trace, output)
    for path in output.rglob('*'):
        if path.is_file():
            assert 'hunter2' not in path.read_text(encoding='utf-8')
            assert 'user@example.com' not in path.read_text(encoding='utf-8')
    loaded = json.loads((output / 'approval_packages/approval_package.json').read_text(encoding='utf-8'))
    assert loaded['human_decision']['decision'] == 'revision_requested'
    assert source.read_text() == original
    assert (output / 'reports/incident_report.md').exists()
    assert (output / 'traces/reasoning_trace.jsonl').exists()
    assert (output / 'usage/usage_declaration.json').exists()


def test_export_revalidates(tmp_path):
    source = tmp_path / 'data.log'
    source.write_text('error detected')
    package, trace = Orchestrator(tmp_path / 'state').investigate('An error', [source])
    package.diagnosis.selected_root_cause = Claim(text='Invented cause', evidence_ids=['fake'])
    with pytest.raises(ValueError):
        export_package(package, trace, tmp_path / 'out')


def test_input_state_overlap_rejected(tmp_path):
    (tmp_path / 'input.log').write_text('error')
    with pytest.raises(ValueError):
        Orchestrator(tmp_path / 'state').investigate('A failure', [tmp_path])
    assert not (tmp_path / 'state').exists()
