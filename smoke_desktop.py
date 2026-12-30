"""Exercise the actual worker/UI/review flow offscreen and capture the result."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from pathlib import Path
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer
from PySide6.QtGui import QFontDatabase
from app.main_window import MainWindow


def main():
    root = Path(__file__).resolve().parent
    app = QApplication([])
    # Qt's offscreen platform does not automatically enumerate Windows fonts.
    for filename in ('segoeui.ttf', 'segoeuib.ttf', 'consola.ttf'):
        QFontDatabase.addApplicationFont(str(Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts' / filename))
    window = MainWindow(root / 'test-results' / 'desktop-state')
    window.form.summary.setPlainText('Orders started failing after the 10:02 schema migration. Investigate the database and API evidence.')
    window.form.add_paths([str(root / 'examples' / 'schema_change_incident')])
    window.show()
    result = {'passed': False}

    def completed(package, trace):
        assert package.evidence
        assert package.diagnosis.selected_root_cause is None
        window.decide('revision_requested', 'Offline demonstration: request owner-verified baseline and model-assisted review.')
        assert package.human_decision.decision == 'revision_requested'
        window.tabs.setCurrentWidget(window.results)
        def capture():
            target = root / 'docs' / 'desktop_demo.png'
            assert window.grab().save(str(target))
            for widget, name in ((window.form, 'intake'), (window.evidence, 'evidence'), (window.approval, 'review')):
                window.tabs.setCurrentWidget(widget)
                if widget is window.evidence:
                    window.evidence.table.selectRow(0)
                app.processEvents()
                assert window.grab().save(str(root / 'docs' / f'workbench_{name}.png'))
            result['passed'] = True
            print(f'Desktop worker, evidence display, review and screenshot passed: {target}')
            app.quit()
        QTimer.singleShot(500, capture)

    window.start()
    window.worker.completed.connect(completed)
    window.worker.failed.connect(lambda message: (print(message), app.quit()))
    QTimer.singleShot(30000, app.quit)
    app.exec()
    if window.worker.isRunning():
        window.worker.wait(5000)
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
