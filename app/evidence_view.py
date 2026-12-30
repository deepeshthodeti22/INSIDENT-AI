from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget, QVBoxLayout, QTableWidget, QTableWidgetItem, QPlainTextEdit, QHeaderView, QLineEdit, QLabel, QSplitter


class EvidenceView(QWidget):
    def __init__(self):
        super().__init__()
        self.items = []
        self.visible = []
        layout = QVBoxLayout(self)
        self.filter = QLineEdit()
        self.filter.setPlaceholderText('Filter evidence by ID, source or snippet…')
        layout.addWidget(self.filter)
        self.count = QLabel('No evidence loaded. Start an investigation or open a saved package.')
        layout.addWidget(self.count)
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(['Evidence ID', 'Source', 'Reference', 'Snippet'])
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().hide()
        self.table.setWordWrap(False)
        self.table.setColumnWidth(0, 190)
        self.table.setColumnWidth(1, 170)
        self.table.setColumnWidth(2, 100)
        split = QSplitter(Qt.Orientation.Vertical)
        split.addWidget(self.table)
        self.detail = QPlainTextEdit()
        self.detail.setReadOnly(True)
        self.detail.setObjectName('inspector')
        self.detail.setPlaceholderText('Select a row to inspect its source, timestamp and evidence snippet.')
        split.addWidget(self.detail)
        split.setSizes([320, 240])
        layout.addWidget(split)
        self.filter.textChanged.connect(self.render)
        self.table.itemSelectionChanged.connect(self.selected)

    def set_evidence(self, items):
        self.items = list(items)
        self.filter.blockSignals(True)
        self.filter.clear()
        self.filter.blockSignals(False)
        self.render()

    def render(self, *_):
        self.table.blockSignals(True)
        self.table.clearSelection()
        self.table.setCurrentCell(-1, -1)
        self.detail.clear()
        query = self.filter.text().lower()
        self.visible = [item for item in self.items if query in item.model_dump_json().lower()]
        self.table.setRowCount(len(self.visible))
        for row, item in enumerate(self.visible):
            for col, value in enumerate((item.evidence_id, item.source_name, item.record_reference, item.snippet[:130])):
                self.table.setItem(row, col, QTableWidgetItem(value))
        self.table.blockSignals(False)
        self.count.setText(f'{len(self.visible)} / {len(self.items)} records  ·  Select a row to inspect provenance' if self.visible else 'No matching evidence. Clear the filter or load another investigation.')

    def selected(self):
        row = self.table.currentRow()
        if 0 <= row < len(self.visible):
            item = self.visible[row]
            self.detail.setPlainText(f'{item.evidence_id}\nSOURCE     {item.source_name} / {item.record_reference}\nPATH       {item.file_path}\nOBSERVED   {item.timestamp or "Not supplied"}\nRETRIEVED  {item.retrieved_at}\nTOOL       {item.tool_name} / {item.redaction_status}\n\n{item.snippet}')
        else:
            self.detail.clear()
