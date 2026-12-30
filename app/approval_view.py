from PySide6.QtCore import Signal, Qt
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QTextEdit, QPushButton, QHBoxLayout


class ApprovalView(QWidget):
    decision = Signal(str, str)

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        self.status = QLabel('A human decision is required after every investigation.')
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setObjectName('context')
        layout.addWidget(self.status)
        layout.addWidget(QLabel('Approval records your review only. It never executes a fix.'))
        self.note = QTextEdit()
        self.note.setPlaceholderText('Review notes, concerns or requested revisions…')
        layout.addWidget(self.note)
        row = QHBoxLayout()
        for text, decision in [('Record approval', 'approved'), ('Record rejection', 'rejected'), ('Request revision', 'revision_requested')]:
            button = QPushButton(text)
            button.clicked.connect(lambda _checked=False, value=decision: self.decision.emit(value, self.note.toPlainText()))
            row.addWidget(button)
        layout.addLayout(row)
        layout.addStretch()
        self.setEnabled(False)
