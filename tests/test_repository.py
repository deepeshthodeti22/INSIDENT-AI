import hashlib
import pytest
from git import Repo
from safety.path_policy import PathPolicy
from tools.file_reader import FileReader
from tools.repository_reader import RepositoryReader


def snapshot(path):
    return {str(file.relative_to(path)): hashlib.sha256(file.read_bytes()).hexdigest() for file in path.rglob('*') if file.is_file()}


def test_repository_tools_do_not_modify_snapshot(tmp_path):
    root = tmp_path / 'repo'
    root.mkdir()
    repo = Repo.init(root)
    file = root / 'service.py'
    file.write_text('timeout = 1\n')
    repo.index.add(['service.py'])
    repo.index.commit('baseline')
    file.write_text('timeout = 30\n')
    repo.index.add(['service.py'])
    repo.index.commit('increase timeout')
    repo.close()
    before = snapshot(root)
    policy = PathPolicy([root])
    tools = RepositoryReader(policy, FileReader(policy))
    assert tools.inspect_repository(root)['head']
    assert len(tools.inspect_git_log(root)) == 2
    assert '+timeout = 30' in tools.inspect_git_diff(root)['diff']
    assert tools.search_repository('timeout', root)[0]['line'] == 1
    assert snapshot(root) == before


def test_external_git_configuration_is_rejected(tmp_path):
    root = tmp_path / 'repo'
    root.mkdir()
    repo = Repo.init(root)
    repo.close()
    with (root / '.git' / 'config').open('a') as stream:
        stream.write('\n[include]\n    path = ../../private.conf\n')
    policy = PathPolicy([root])
    with pytest.raises(PermissionError):
        RepositoryReader(policy, FileReader(policy)).inspect_repository(root)
