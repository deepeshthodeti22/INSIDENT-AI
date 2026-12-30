import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtWidgets import QApplication
from app.main_window import MainWindow
from core.orchestrator import Orchestrator


def test_ui_displays_evidence_and_records_review(tmp_path):
    app = QApplication.instance() or QApplication([])
    file = tmp_path / 'app.log'
    file.write_text('2025-01-01T00:00:00Z ERROR database unavailable')
    manager = Orchestrator(tmp_path / 'state')
    package, trace = manager.investigate('Database failure', [file])
    window = MainWindow(tmp_path / 'state')
    window.completed(package, trace)
    assert window.evidence.table.rowCount() == 1
    assert window.approval.isEnabled()
    assert 'inconclusive' in window.results.toPlainText()
    window.decide('approved', 'Evidence reviewed; diagnosis remains inconclusive.')
    assert package.human_decision.decision == 'approved'
    assert 'No remediation executed' in window.approval.status.text()
    window.close()
    app.processEvents()
