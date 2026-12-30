import json
from pathlib import Path
import pytest
from PySide6.QtWidgets import QApplication, QFileDialog
from app.evidence_view import EvidenceView
from app.main_window import MainWindow
from core.orchestrator import Orchestrator
from safety.path_policy import PathPolicy
from tools.file_reader import FileReader
from reports.generator import export_package


@pytest.fixture
def qt():
    return QApplication.instance() or QApplication([])


def test_evidence_selection_resets_between_cases_and_filters(qt, evidence):
    view = EvidenceView()
    view.set_evidence(evidence[:1])
    view.table.selectRow(0)
    assert evidence[0].snippet in view.detail.toPlainText()
    view.set_evidence(evidence[1:2])  # same row count was particularly prone to stale state
    assert not view.detail.toPlainText()
    assert view.table.currentRow() == -1
    view.table.selectRow(0)
    assert evidence[1].snippet in view.detail.toPlainText()
    view.filter.setText('no-match')
    assert not view.detail.toPlainText()
    view.set_evidence([])
    assert not view.filter.text()
    assert not view.detail.toPlainText()


def test_explicit_packaged_example_allowed_but_generated_children_excluded(tmp_path):
    root = tmp_path / 'dist' / 'IncidentAI' / 'examples' / 'demo'
    root.mkdir(parents=True)
    (root / 'input.log').write_text('error from service')
    (root / 'dist').mkdir()
    (root / 'dist' / 'generated.log').write_text('generated')
    policy = PathPolicy([root])
    assert policy.catalogue() == [root / 'input.log']
    assert FileReader(policy).read_text_file(root / 'input.log') == 'error from service'
    with pytest.raises(PermissionError):
        policy.check(root / 'dist' / 'generated.log')
    with pytest.raises(PermissionError):
        PathPolicy([tmp_path / 'dist']).catalogue()


def test_prior_exports_excluded_even_when_renamed(tmp_path):
    root = tmp_path / 'snapshot'
    root.mkdir()
    log = root / 'app.log'
    log.write_text('primary service evidence')
    package, trace = Orchestrator(tmp_path / 'state').investigate('Original case', [log])
    export_package(package, trace, root / 'outputs')
    (root / 'earlier-synthetic.json').write_text(package.model_dump_json(), encoding='utf-8')
    result, _ = Orchestrator(tmp_path / 'other-state').investigate('Current case', [root])
    assert len(result.evidence) == 1
    assert len(result.coverage['exclusions']) == 2
    assert result.evidence[0].snippet == 'primary service evidence'
    with pytest.raises(PermissionError):
        PathPolicy([root / 'earlier-synthetic.json']).catalogue()


def test_bounded_sampling_covers_later_sources_and_blocks_model(tmp_path):
    root = tmp_path / 'snapshot'
    root.mkdir()
    (root / 'a.log').write_text('\n'.join(f'record {n}' for n in range(800)))
    (root / 'z.log').write_text('critical later-source evidence')
    class NeverCall:
        def __getattr__(self, name):
            raise AssertionError('Partial scans must not request model analysis')
    package, trace = Orchestrator(tmp_path / 'state').investigate('Large scan', [root], client=NeverCall())
    assert len(package.evidence) <= 600
    assert package.coverage['partial']
    assert package.status == 'manual_assessment_required'
    assert any(e.snippet == 'critical later-source evidence' for e in package.evidence)
    assert any(e.snippet == 'record 799' and e.record_reference == 'line 800' for e in package.evidence)
    assert sum(s['records_omitted'] for s in package.coverage['sources']) > 0
    assert any(e['operation'] == 'budget' for e in trace)


def test_export_has_persistent_visible_confirmation(qt, tmp_path, monkeypatch):
    log = tmp_path / 'input.log'
    log.write_text('failure event')
    package, trace = Orchestrator(tmp_path / 'state').investigate('Export case', [log])
    window = MainWindow(tmp_path / 'state')
    window.completed(package, trace)
    target = tmp_path / 'review-bundle'
    target.mkdir()
    monkeypatch.setattr(QFileDialog, 'getExistingDirectory', lambda *args: str(target))
    window.export_files()
    assert not window.notice.isHidden()
    assert 'EXPORT COMPLETE' in window.notice.text()
    assert str(target) in window.notice.text()
    assert (target / 'reports' / 'incident_report.md').exists()
    assert json.loads((target / 'approval_packages' / 'approval_package.json').read_text(encoding='utf-8'))['human_decision']['decision'] == 'pending'
    window.completed(package, trace)
    assert 'EXPORT COMPLETE' not in window.notice.text()
    window.close()
