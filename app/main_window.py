import os
from pathlib import Path
from PySide6.QtCore import QThread, Signal, Qt
from PySide6.QtGui import QKeySequence, QShortcut, QIcon, QPixmap
from PySide6.QtWidgets import QMainWindow, QWidget, QVBoxLayout, QLabel, QTabWidget, QPushButton, QHBoxLayout, QMessageBox, QFileDialog, QSplitter, QProgressBar, QDialog, QPlainTextEdit, QListWidget, QFrame
from app.incident_form import IncidentForm
from app.progress_view import ProgressView
from app.evidence_view import EvidenceView
from app.results_view import ResultsView
from app.approval_view import ApprovalView
from core.orchestrator import Orchestrator
from reports.generator import export_package
from tools.redaction import redact


class InvestigationWorker(QThread):
    progress = Signal(str)
    completed = Signal(object, object)
    failed = Signal(str)

    def __init__(self, data_dir, summary, inputs, use_llm):
        super().__init__()
        self.arguments = (summary, list(inputs), use_llm)
        self.manager = Orchestrator(data_dir, self.progress.emit)

    def run(self):
        try:
            package, trace = self.manager.investigate(*self.arguments)
            self.completed.emit(package, trace)
        except Exception as exc:
            self.failed.emit(redact(f'{type(exc).__name__}: {str(exc)[:500]}'))


class MainWindow(QMainWindow):
    def __init__(self, data_dir):
        super().__init__()
        self.data_dir = Path(data_dir)
        self.worker = None
        self.package = None
        self.trace = []
        self.active_inputs = ()
        self.loaded_from_disk = False
        self.setWindowTitle('IncidentAI — Read-only Incident Intelligence')
        self.resize(1280, 900)
        self.setMinimumSize(900, 680)
        body = QWidget()
        shell = QHBoxLayout(body)
        shell.setContentsMargins(0, 0, 0, 0)
        shell.setSpacing(0)
        sidebar = QFrame()
        sidebar.setObjectName('sidebar')
        sidebar.setFixedWidth(204)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(16, 22, 16, 16)
        side.setSpacing(14)
        brand = QHBoxLayout()
        self.logo = QLabel()
        logo_path = Path(__file__).with_name('assets') / 'panda-256.png'
        self.setWindowIcon(QIcon(str(logo_path)))
        self.logo.setPixmap(QPixmap(str(logo_path)).scaled(42, 42, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        self.logo.setAccessibleName('IncidentAI panda logo')
        brand.addWidget(self.logo)
        brand_name = QLabel('IncidentAI')
        brand_name.setObjectName('brandName')
        brand.addWidget(brand_name)
        brand.addStretch()
        side.addLayout(brand)
        side.addWidget(QLabel('Local workspace'))
        self.navigation = QListWidget()
        self.navigation.setObjectName('navigation')
        self.navigation.addItems(['01   Intake', '02   Evidence', '03   Findings', '04   Human review'])
        self.navigation.setFixedHeight(194)
        self.navigation.setCurrentRow(0)
        side.addWidget(self.navigation)
        side.addStretch()
        sidebar_hint = QLabel('Read-only investigation\nNo automatic remediation\n\nCtrl+Enter  Start\nCtrl+F         Evidence search\nCtrl+O        Open package\nCtrl+E         Export')
        sidebar_hint.setObjectName('sidebarHint')
        side.addWidget(sidebar_hint)
        shell.addWidget(sidebar)
        workspace = QWidget()
        workspace.setObjectName('workspace')
        layout = QVBoxLayout(workspace)
        layout.setContentsMargins(22, 20, 22, 12)
        layout.setSpacing(12)
        shell.addWidget(workspace, 1)
        header = QLabel('Investigation')
        header.setObjectName('title')
        layout.addWidget(header)
        layout.addWidget(QLabel('Evidence, context and human decisions. Everything stays local unless you opt in.'))
        self.endpoint = QLabel('LLM unavailable — offline mode' if not os.getenv('LLM_API_KEY') else 'LLM configured — external access disabled until selected')
        self.endpoint.setObjectName('sidebarHint')
        self.endpoint.setWordWrap(True)
        side.addWidget(self.endpoint)
        self.context = QLabel('NO ACTIVE CASE   /   Select evidence in Intake to begin.')
        self.context.setObjectName('context')
        self.context.setTextFormat(Qt.TextFormat.PlainText)
        self.context.setWordWrap(True)
        layout.addWidget(self.context)
        self.notice = QLabel()
        self.notice.setObjectName('notice')
        self.notice.setTextFormat(Qt.TextFormat.PlainText)
        self.notice.setWordWrap(True)
        self.notice.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.notice.hide()
        layout.addWidget(self.notice)
        self.busy = QProgressBar()
        self.busy.hide()
        layout.addWidget(self.busy)
        self.tabs = QTabWidget()
        self.tabs.tabBar().hide()
        self.form, self.evidence, self.results, self.approval = IncidentForm(), EvidenceView(), ResultsView(), ApprovalView()
        for widget, title in [(self.form, '01  Intake'), (self.evidence, '02  Evidence'), (self.results, '03  Findings'), (self.approval, '04  Review')]:
            self.tabs.addTab(widget, title)
        self.navigation.currentRowChanged.connect(self.tabs.setCurrentIndex)
        self.tabs.currentChanged.connect(self.navigation.setCurrentRow)
        self.progress = ProgressView()
        console = QWidget()
        console_layout = QVBoxLayout(console)
        console_layout.setContentsMargins(0, 6, 0, 0)
        console_layout.addWidget(QLabel('EVENT LOG  /  Observable tool activity'))
        console_layout.addWidget(self.progress)
        split = QSplitter(Qt.Orientation.Vertical)
        split.addWidget(self.tabs)
        split.addWidget(console)
        split.setSizes([580, 140])
        layout.addWidget(split)
        row = QHBoxLayout()
        self.export = QPushButton('Export review bundle…')
        self.export.setToolTip('JSON package, Markdown report, audit JSONL and usage declaration. Ctrl+E')
        self.export.setEnabled(False)
        self.load = QPushButton('Open investigation…')
        self.load.setToolTip('Open a saved approval package · Ctrl+O')
        side.insertWidget(3, self.load)
        row.addWidget(QLabel('Review bundle  /  JSON · Markdown · Audit · Usage'), 1)
        row.addWidget(self.export)
        layout.addLayout(row)
        self.setCentralWidget(body)
        self.form.start.clicked.connect(self.start)
        self.form.preview.clicked.connect(self.preview_inputs)
        self.approval.decision.connect(self.decide)
        self.export.clicked.connect(self.export_files)
        self.load.clicked.connect(self.open_saved)
        self.statusBar().showMessage('Ready · Read-only · No remediation executor exists')
        style = Path(__file__).with_name('styles.qss')
        if style.exists():
            self.setStyleSheet(style.read_text(encoding='utf-8'))
        self.shortcuts = []
        for key, callback in [('Ctrl+Return', self.start), ('Ctrl+O', self.load.click), ('Ctrl+E', self.export.click), ('Ctrl+F', self.focus_evidence)]:
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.activated.connect(callback)
            self.shortcuts.append(shortcut)

    def notify(self, message, level='success'):
        self.notice.setProperty('level', level)
        self.notice.setText(message)
        self.notice.style().unpolish(self.notice)
        self.notice.style().polish(self.notice)
        self.notice.show()
        self.statusBar().showMessage(message.split('\n')[0])

    def focus_evidence(self):
        self.tabs.setCurrentWidget(self.evidence)
        self.evidence.filter.setFocus()

    def preview_inputs(self):
        from safety.path_policy import PathPolicy
        try:
            policy = PathPolicy(self.form.paths)
            paths = policy.catalogue()
            total = sum(p.stat().st_size for p in paths)
            self.form.inventory.setText(f'{len(paths)} eligible files · {total / 1024:.1f} KiB · {len(policy.exclusions)} exclusions. Record coverage is measured during collection.')
            dialog = QDialog(self)
            dialog.setWindowTitle('Read-only scan preview')
            dialog.resize(800, 500)
            box = QVBoxLayout(dialog)
            detail = QPlainTextEdit()
            detail.setReadOnly(True)
            detail.setPlainText('ELIGIBLE FILES\n' + '\n'.join(str(p) for p in paths) + '\n\nEXCLUDED\n' + '\n'.join(e['path'] + ' — ' + e['reason'] for e in policy.exclusions))
            box.addWidget(detail)
            close = QPushButton('Close preview')
            close.clicked.connect(dialog.accept)
            box.addWidget(close)
            dialog.exec()
        except Exception as exc:
            self.notify(redact(str(exc)), 'error')

    def start(self):
        if self.worker is not None and self.worker.isRunning():
            return
        if len(self.form.summary.toPlainText().strip()) < 3 or not self.form.paths:
            QMessageBox.warning(self, 'Missing incident data', 'Enter an incident description and select files or a local snapshot folder.')
            return
        self.package = None
        self.trace = []
        self.active_inputs = tuple(self.form.paths)
        self.loaded_from_disk = False
        self.notice.hide()
        self.context.setText('COLLECTING   /   Reading approved sources; no changes will be executed.')
        self.approval.status.setText('Waiting for this investigation to finish.')
        self.busy.setRange(0, 0)
        self.busy.show()
        self.progress.clear()
        self.evidence.set_evidence([])
        self.results.clear()
        self.approval.setEnabled(False)
        self.approval.note.clear()
        self.export.setEnabled(False)
        self.load.setEnabled(False)
        self.form.setEnabled(False)
        self.worker = InvestigationWorker(self.data_dir, self.form.summary.toPlainText(), self.form.paths, self.form.use_llm.isChecked())
        self.worker.progress.connect(self.progress.appendPlainText)
        self.worker.completed.connect(self.completed)
        self.worker.failed.connect(self.failed)
        self.worker.finished.connect(self.unbusy)
        self.worker.start()
        self.statusBar().showMessage('Investigation running — reading approved inputs only')

    def unbusy(self):
        self.busy.hide()
        self.form.setEnabled(True)
        self.load.setEnabled(True)

    def completed(self, package, trace):
        from safety.evidence_validator import validate_package
        validate_package(package)
        self.package, self.trace = package, trace
        self.evidence.set_evidence(package.evidence)
        self.results.set_package(package)
        self.approval.setEnabled(True)
        self.approval.note.setPlainText(package.human_decision.note)
        self.approval.status.setText(f'{package.status} · Human decision: {package.human_decision.decision}\nReview findings and uncertainty before recording a decision.')
        self.export.setEnabled(True)
        self.endpoint.setText(package.llm_status)
        self.context.setText(f'CASE {package.incident.incident_id[:8]}   /   {len(package.evidence)} evidence records   /   {len(package.timeline)} timeline events   /   Review: {package.human_decision.decision}\n{package.incident.summary[:240]}')
        if package.coverage.get('partial'):
            self.notify('PARTIAL COVERAGE — Some records were omitted, shortened or skipped. Review Source coverage in Findings and narrow the input scope before rerunning. No model diagnosis was requested.', 'warning')
        else:
            self.notify('Ready for human review. Inspect the evidence and findings, then record a decision. Approval never executes a change.')
        self.tabs.setCurrentWidget(self.results)
        self.statusBar().showMessage(f'Complete · {len(package.evidence)} evidence items · Human review required')

    def failed(self, message):
        self.progress.appendPlainText(message)
        self.statusBar().showMessage('Investigation stopped; review input and error details')
        self.context.setText('INVESTIGATION STOPPED   /   No review package is active.')
        self.notify(message, 'error')

    def decide(self, decision, note):
        if self.package is None:
            return
        try:
            Orchestrator(self.data_dir).decide(self.package, decision, note, self.trace)
            export_package(self.package, self.trace, self.data_dir / 'outputs')
            self.approval.status.setText(f'Recorded: {decision}. No remediation executed.\nRevision requests remain pending manual follow-up; start a new investigation with additional evidence.')
            self.results.set_package(self.package)
            self.context.setText(f'CASE {self.package.incident.incident_id[:8]}   /   {len(self.package.evidence)} evidence records   /   Review: {decision}')
            self.notify(f'Review recorded: {decision}. No remediation executed. Updated reports saved to {self.data_dir / "outputs"}.')
            self.statusBar().showMessage(f'Human decision recorded: {decision}')
        except Exception as exc:
            QMessageBox.warning(self, 'Could not record review', redact(str(exc)))

    def export_files(self):
        if not self.package:
            return
        directory = QFileDialog.getExistingDirectory(self, 'Choose export destination', str(self.data_dir))
        if directory:
            target = Path(directory).resolve()
            if self.loaded_from_disk and not target.is_relative_to((self.data_dir / 'outputs').resolve()):
                self.notify('For reopened packages, export into the application outputs folder. Original source permissions are not recoverable from redacted paths.', 'warning')
                return
            for value in self.active_inputs:
                source = Path(value).resolve()
                if source.is_dir() and (target == source or source in target.parents):
                    QMessageBox.warning(self, 'Read-only input', 'Choose an export directory outside investigated snapshots.')
                    return
            try:
                path = export_package(self.package, self.trace, target)
                self.notify(f'EXPORT COMPLETE — JSON, Markdown, audit and usage files saved.\nDestination: {path.parent.parent}\nArchived copy: incidents/{self.package.incident.incident_id}')
            except Exception as exc:
                QMessageBox.warning(self, 'Export failed', redact(str(exc)))

    def open_saved(self):
        import json
        from schemas import ApprovalPackage
        from safety.evidence_validator import validate_package
        filename, _ = QFileDialog.getOpenFileName(self, 'Open approval package', str(self.data_dir / 'outputs'), 'Approval package (*.json)')
        if filename:
            try:
                path = Path(filename)
                if path.stat().st_size > 5 * 1024 * 1024:
                    raise ValueError('Saved package exceeds 5 MiB.')
                from tools.redaction import redact_tree
                package = ApprovalPackage.model_validate(redact_tree(json.loads(path.read_text(encoding='utf-8'))))
                validate_package(package)
                # Load audit only from our known archive, never arbitrary sibling files.
                trace_file = self.data_dir / 'outputs' / 'incidents' / package.incident.incident_id / 'traces' / 'reasoning_trace.jsonl'
                trace = [json.loads(line) for line in trace_file.read_text(encoding='utf-8').splitlines() if line] if trace_file.is_file() else []
                self.loaded_from_disk = True
                self.active_inputs = ()
                self.progress.clear()
                for event in trace:
                    self.progress.appendPlainText(str(event.get('operation', 'event')) + ': ' + str(event.get('detail', '')))
                self.completed(package, trace)
            except Exception as exc:
                QMessageBox.warning(self, 'Invalid saved package', redact(str(exc)))

    def closeEvent(self, event):
        if self.worker is not None and self.worker.isRunning():
            QMessageBox.information(self, 'Investigation running', 'Wait for bounded investigation work to finish before closing.')
            event.ignore()
        else:
            event.accept()
