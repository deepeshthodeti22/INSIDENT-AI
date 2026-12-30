"""Read Git object data only. Never invokes checkout, git diff or external filters."""
import difflib
import os
os.environ.setdefault('GIT_PYTHON_REFRESH', 'quiet')
from git import Repo, GitDB
from safety.path_policy import MAX_FILE_BYTES, EXTENSIONS


class SnapshotRepo(Repo):
    def config_reader(self, config_level=None):
        # Do not inspect unrelated machine/user Git configuration.
        return super().config_reader(config_level='repository')


class RepositoryReader:
    def __init__(self, policy, reader):
        self.policy, self.reader = policy, reader

    def _repo(self, path):
        root = self.policy.check(path, directory=True)
        metadata = root / '.git'
        if not metadata.is_dir() or metadata.is_symlink() or metadata.is_junction():
            raise ValueError('Only self-contained local repositories are supported (no worktrees).')
        # Object alternates can escape the approved snapshot. Reject them.
        if (metadata / 'objects' / 'info' / 'alternates').exists():
            raise PermissionError('Git object alternates are not supported.')
        if (metadata / 'commondir').exists():
            raise PermissionError('Shared Git metadata is not supported.')
        total_bytes = 0
        for index, part in enumerate(metadata.rglob('*')):
            if index >= 5000:
                raise ValueError('Git metadata traversal budget exceeded.')
            if part.is_symlink() or part.is_junction():
                raise PermissionError('Linked Git metadata is prohibited.')
            if part.is_file():
                size = part.stat().st_size
                total_bytes += size
                if size > 20 * 1024 * 1024 or total_bytes > 100 * 1024 * 1024:
                    raise ValueError('Git metadata size budget exceeded; supply a smaller snapshot.')
        config = metadata / 'config'
        if config.exists():
            if config.stat().st_size > 65536:
                raise ValueError('Git configuration is too large.')
            import re
            if re.search(r'(?im)^\s*\[\s*include', config.read_text(encoding='utf-8', errors='replace')):
                raise PermissionError('Git configuration includes are not supported.')
        return SnapshotRepo(root, odbt=GitDB, search_parent_directories=False)

    def inspect_repository(self, path):
        with self._repo(path) as repo:
            return {'head': repo.head.commit.hexsha, 'bare': repo.bare, 'note': 'Object database only; working tree files indexed separately.'}

    def inspect_git_log(self, path):
        result = []
        with self._repo(path) as repo:
            commit = repo.head.commit
            for _ in range(20):
                result.append({'commit': commit.hexsha, 'timestamp': commit.committed_datetime.isoformat(), 'message': commit.message[:1200]})
                if not commit.parents:
                    break
                commit = commit.parents[0]
        return result

    def inspect_git_diff(self, path):
        with self._repo(path) as repo:
            head = repo.head.commit
            if not head.parents:
                return {'diff': '', 'note': 'No parent commit.'}
            def blobs(tree):
                result = {}
                for index, obj in enumerate(tree.traverse()):
                    if index >= 2000:
                        break
                    if obj.type == 'blob' and obj.mode != 0o120000 and obj.size <= MAX_FILE_BYTES and __import__('pathlib').Path(obj.path).suffix.lower() in EXTENSIONS:
                        result[obj.path] = obj
                return result
            before, after = blobs(head.parents[0].tree), blobs(head.tree)
            patches = []
            for name in sorted(set(before) | set(after)):
                a, b = before.get(name), after.get(name)
                if a and b and a.hexsha == b.hexsha:
                    continue
                old = a.data_stream.read(MAX_FILE_BYTES).decode('utf-8', errors='replace') if a else ''
                new = b.data_stream.read(MAX_FILE_BYTES).decode('utf-8', errors='replace') if b else ''
                patches.extend(list(difflib.unified_diff(old.splitlines(), new.splitlines(), fromfile=name, tofile=name))[:60])
                if len(patches) >= 120:
                    break
            return {'diff': '\n'.join(patches)[:12000], 'note': 'Bounded HEAD versus first parent; no external diff driver.'}

    def search_repository(self, query, path):
        root = self.policy.check(path, directory=True)
        matches = []
        for file in self.policy.catalogue():
            if root not in file.parents:
                continue
            for line_no, line in enumerate(self.reader.read_text_file(file).splitlines(), 1):
                if query.lower() in line.lower():
                    matches.append({'path': str(file), 'line': line_no, 'snippet': line[:1000]})
                    if len(matches) >= 30:
                        return matches
        return matches
