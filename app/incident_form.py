from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QTextEdit, QListWidget, QPushButton, QHBoxLayout, QFileDialog, QCheckBox, QScrollArea


class IncidentForm(QWidget):
    def __init__(self):
        super().__init__()
        self.paths = []
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        scroll.setWidget(content)
        outer.addWidget(scroll)
        layout = QVBoxLayout(content)
        title = QLabel('Incident intake')
        title.setObjectName('sectionTitle')
        layout.addWidget(title)
        layout.addWidget(QLabel('Describe the symptoms, affected services and approximate time.'))
        self.summary = QTextEdit()
        self.summary.setPlaceholderText('Example: Orders fail with HTTP 503 after the 10:02 schema deployment…')
        self.summary.setMaximumHeight(140)
        layout.addWidget(self.summary)
        self.files = QListWidget()
        self.files.setMinimumHeight(110)
        self.files.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)
        layout.addWidget(self.files)
        row = QHBoxLayout()
        self.add_files = QPushButton('Add files')
        self.add_folder = QPushButton('Add snapshot folder')
        self.clear = QPushButton('Clear inputs')
        self.remove = QPushButton('Remove selected')
        self.preview = QPushButton('Preview scan')
        for button in (self.add_files, self.add_folder, self.remove, self.clear, self.preview):
            row.addWidget(button)
        layout.addLayout(row)
        self.add_files.clicked.connect(self.choose_files)
        self.add_folder.clicked.connect(self.choose_folder)
        self.clear.clicked.connect(self.clear_inputs)
        self.remove.clicked.connect(self.remove_selected)
        self.inventory = QLabel('No sources selected. Add files or a focused snapshot folder.')
        self.inventory.setWordWrap(True)
        self.inventory.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.inventory)
        self.use_llm = QCheckBox('Send redacted incident data to the configured LLM endpoint')
        self.use_llm.setChecked(False)
        layout.addWidget(self.use_llm)
        notice = QLabel('LOCAL BY DEFAULT  /  No changes to investigated systems\nExternal analysis requires explicit opt-in and configured credentials. Redaction is best effort.\nLimits: 100 files · 1 MiB each · 10 MiB total · 600 evidence records. Large sources are sampled and flagged for manual review. Generated exports are excluded.')
        notice.setWordWrap(True)
        layout.addWidget(notice)
        self.start = QPushButton('Start Investigation')
        self.start.setObjectName('primary')
        layout.addWidget(self.start)

    def add_paths(self, paths):
        for path in paths:
            if path not in self.paths:
                self.paths.append(path)
                self.files.addItem(path)
        self.inventory.setText(f'{len(self.paths)} selected inputs. Preview the scan to check eligible files and exclusions.')

    def remove_selected(self):
        for item in self.files.selectedItems():
            self.paths.remove(item.text())
            self.files.takeItem(self.files.row(item))
        self.inventory.setText(f'{len(self.paths)} selected inputs. Preview again after changing scope.')

    def choose_files(self):
        paths, _ = QFileDialog.getOpenFileNames(self, 'Select local incident evidence', '', 'Text evidence (*.log *.txt *.json *.csv *.yaml *.yml *.toml *.ini *.cfg *.conf *.py *.js *.ts *.tsx *.jsx *.java *.cs *.cpp *.sql *.md *.xml *.properties)')
        self.add_paths(paths)

    def choose_folder(self):
        path = QFileDialog.getExistingDirectory(self, 'Select local repository or evidence snapshot')
        if path:
            self.add_paths([path])

    def clear_inputs(self):
        self.paths.clear()
        self.files.clear()
        self.inventory.setText('No sources selected.')
