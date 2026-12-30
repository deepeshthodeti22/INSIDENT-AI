from PySide6.QtWidgets import QPlainTextEdit


class ProgressView(QPlainTextEdit):
    def __init__(self):
        super().__init__()
        self.setReadOnly(True)
        self.setMaximumBlockCount(1000)
        self.setPlaceholderText('Investigation progress and audit events appear here.')
