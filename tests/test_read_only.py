import pytest
from safety.path_policy import PathPolicy
from safety.read_only_guard import require_allowed
from tools.file_reader import FileReader


def test_read_and_exact_allowlist(tmp_path):
    allowed = tmp_path / 'input.log'
    allowed.write_text('error', encoding='utf-8')
    other = tmp_path / 'other.log'
    other.write_text('private', encoding='utf-8')
    reader = FileReader(PathPolicy([allowed]))
    assert reader.read_text_file(allowed) == 'error'
    with pytest.raises(PermissionError):
        reader.read_text_file(other)
    assert allowed.read_text() == 'error'


@pytest.mark.parametrize('operation', ['write', 'delete', 'shell', 'checkout', 'commit', 'reset', 'merge', 'push'])
def test_mutations_rejected(operation):
    with pytest.raises(PermissionError):
        require_allowed(operation)


def test_traversal(tmp_path):
    (tmp_path / 'data').mkdir()
    (tmp_path / 'secret.log').write_text('private')
    with pytest.raises(PermissionError):
        PathPolicy([tmp_path / 'data']).check(tmp_path / 'data' / '..' / 'secret.log')


def test_invalid_files(tmp_path):
    path = tmp_path / 'blob.log'
    path.write_bytes(b'abc\x00')
    reader = FileReader(PathPolicy([tmp_path]))
    with pytest.raises(ValueError):
        reader.read_text_file(path)
    path.write_bytes(b'x' * 1048577)
    with pytest.raises(ValueError):
        reader.read_text_file(path)


def test_json_csv(tmp_path):
    path = tmp_path / 'data.json'
    path.write_text('{broken')
    reader = FileReader(PathPolicy([tmp_path]))
    with pytest.raises(ValueError):
        reader.read_json_file(path)
    path.write_text('{"value": 7}')
    assert reader.read_json_file(path) == {'value': 7}
    csv = tmp_path / 'data.csv'
    csv.write_text('a,b\n1,2')
    assert reader.read_csv_file(csv) == [{'a': '1', 'b': '2'}]
