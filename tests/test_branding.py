import struct
from pathlib import Path
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QImage
from PySide6.QtSvg import QSvgRenderer
from app.main_window import MainWindow


def test_logo_assets_and_navigation(tmp_path):
    app = QApplication.instance() or QApplication([])
    assets = Path(__file__).resolve().parents[1] / 'app' / 'assets'
    for name in ('dark', 'light', 'mint', 'mark'):
        assert QSvgRenderer(str(assets / f'panda-{name}.svg')).isValid()
        image = QImage(str(assets / f'panda-{name}-1024.png'))
        assert not image.isNull() and image.width() == 1024
    assert struct.unpack('<HHH', (assets / 'incidentai-panda.ico').read_bytes()[:6]) == (0, 1, 7)
    window = MainWindow(tmp_path / 'state')
    assert not window.windowIcon().isNull()
    window.navigation.setCurrentRow(1)
    assert window.tabs.currentWidget() is window.evidence
    window.tabs.setCurrentWidget(window.approval)
    assert window.navigation.currentRow() == 3
    assert not window.form.use_llm.isChecked()
    assert not window.approval.isEnabled()
    window.close()
