import argparse
import os
import sys
from pathlib import Path
from dotenv import load_dotenv


def resource_root():
    return Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent))


def main():
    parser = argparse.ArgumentParser(description='IncidentAI: read-only incident intelligence')
    parser.add_argument('--headless', action='store_true', help='Run one investigation and export reports')
    parser.add_argument('--summary', default='Investigate incident evidence')
    parser.add_argument('--input', action='append', default=[])
    parser.add_argument('--use-llm', action='store_true', help='Explicitly permit sending redacted data to configured endpoint')
    parser.add_argument('--data-dir', type=Path)
    parser.add_argument('--smoke-test', action='store_true', help='Launch UI and exit automatically after two seconds')
    args = parser.parse_args()
    base = Path(sys.executable).parent if getattr(sys, 'frozen', False) else resource_root()
    load_dotenv(base / '.env', override=False)
    data_dir = args.data_dir or Path(os.getenv('INCIDENTAI_DATA_DIR', str(base)))
    if args.headless:
        from core.orchestrator import Orchestrator
        package, _ = Orchestrator(data_dir, print).investigate(args.summary, args.input, args.use_llm)
        print(f'Completed: {package.incident.incident_id}; {package.llm_status}; {package.status}')
        print(f'Reports: {data_dir.resolve() / "outputs"}')
        return 0
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import QTimer
    from app.main_window import MainWindow
    app = QApplication(sys.argv[:1])
    app.setApplicationName('IncidentAI')
    window = MainWindow(data_dir)
    window.show()
    if args.smoke_test:
        QTimer.singleShot(2000, app.quit)
    return app.exec()


if __name__ == '__main__':
    raise SystemExit(main())
