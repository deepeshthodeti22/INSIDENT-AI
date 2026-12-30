import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pytest
from schemas import Evidence


@pytest.fixture
def evidence():
    return [Evidence(source_id='src1', source_type='log', source_name='app.log', file_path='app.log', snippet=text, tool_name='read_text_file') for text in ['database schema column missing after migration', 'gateway upstream timeout HTTP 503', 'authentication token expired HTTP 401']]
