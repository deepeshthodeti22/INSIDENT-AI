from pathlib import Path

MAX_FILE_BYTES = 1_048_576
EXTENSIONS = {'.log', '.txt', '.json', '.csv', '.yaml', '.yml', '.toml', '.ini', '.cfg', '.conf', '.py', '.js', '.ts', '.tsx', '.jsx', '.java', '.cs', '.cpp', '.c', '.h', '.sql', '.md', '.xml', '.properties'}
EXCLUDED = {'.git', '.venv', 'venv', 'node_modules', '__pycache__', 'build', 'dist', '.ssh', '.aws'}
GENERATED_DIRS = {'outputs', 'test-results', '.uv-cache', 'third_party_licenses'}
GENERATED_FILES = {'approval_package.json', 'incident_report.md', 'reasoning_trace.jsonl', 'usage_declaration.json'}


class PathPolicy:
    def __init__(self, inputs):
        self.files = set()
        self.roots = set()
        self.exclusions = []
        for item in inputs:
            raw = Path(item)
            if '..' in raw.parts or ':' in str(raw)[2:] or str(raw).startswith('\\\\'):
                raise PermissionError('Traversal, alternate streams and network paths are prohibited.')
            for component in (raw.absolute(), *raw.absolute().parents):
                if component.is_symlink() or component.is_junction():
                    raise PermissionError('Links and junctions are not supported.')
            path = raw.resolve(strict=True)
            if str(path).startswith('\\\\'):
                raise ValueError('Network paths are not supported. Supply a local snapshot.')
            (self.roots if path.is_dir() else self.files).add(path)

    def check(self, value, directory=False):
        raw = Path(value)
        if '..' in raw.parts or ':' in str(raw)[2:] or str(raw).startswith('\\\\'):
            raise PermissionError('Traversal, alternate streams and network paths are prohibited.')
        path = raw.resolve(strict=True)
        if path not in self.files and not any(path == root or root in path.parents for root in self.roots):
            raise PermissionError('Path is outside explicitly approved inputs.')
        # Reject links/junctions even when the resolved target is allowed.
        for component in (raw.absolute(), *raw.absolute().parents):
            if component.is_symlink() or component.is_junction():
                raise PermissionError('Links and junctions are not supported.')
        if directory:
            if not path.is_dir():
                raise ValueError('Expected a directory.')
        else:
            if not path.is_file() or path.suffix.lower() not in EXTENSIONS:
                raise ValueError('Unsupported input file type.')
            relative_parts = path.parts
            approved = [root for root in self.roots if root in path.parents]
            if approved:
                relative_parts = path.relative_to(max(approved, key=lambda p: len(p.parts))).parts
            elif path in self.files:
                relative_parts = (path.name,)
            if path.name.lower().startswith('.env') or any(part.lower() in (EXCLUDED - {'build', 'dist'}) | GENERATED_DIRS for part in path.parts) or any(part.lower() in EXCLUDED for part in relative_parts):
                raise PermissionError('Sensitive or generated directory is excluded.')
            if self.generated_file(path):
                raise PermissionError('IncidentAI output is not primary incident evidence.')
            if path.stat().st_size > MAX_FILE_BYTES:
                raise ValueError('File exceeds 1 MiB limit.')
        return path

    @staticmethod
    def generated_file(path):
        if path.name.lower() in GENERATED_FILES:
            return True
        if path.suffix.lower() not in {'.json', '.md', '.txt'} or path.stat().st_size > MAX_FILE_BYTES:
            return False
        # Identify renamed exports as well as standard filenames. Never execute content.
        try:
            with path.open('rb') as stream:
                data = stream.read(MAX_FILE_BYTES + 1)
            if len(data) > MAX_FILE_BYTES:
                return False
            text = data.decode('utf-8-sig')
            if text.startswith('# IncidentAI — Human approval package'):
                return True
            if path.suffix.lower() == '.json':
                import json
                data = json.loads(text)
                return isinstance(data, dict) and {'incident', 'diagnosis', 'evidence', 'human_decision'} <= data.keys()
        except (ValueError, OSError, RecursionError):
            pass
        return False

    def catalogue(self, limit=100):
        result = set(self.files)
        visited = 0
        import os
        for root in sorted(self.roots):
            if root.name.lower() in EXCLUDED | GENERATED_DIRS:
                raise PermissionError('Select a source snapshot inside this folder, not a generated or sensitive directory.')
            for base, dirs, files in os.walk(root, followlinks=False):
                visited += 1
                if visited > 1000:
                    raise ValueError('Directory traversal budget exceeded; select a smaller snapshot.')
                kept = []
                for d in sorted(dirs):
                    child = Path(base) / d
                    if d.lower() in EXCLUDED | GENERATED_DIRS or child.is_junction() or child.is_symlink():
                        self.exclusions.append({'path': str(child), 'reason': 'Excluded generated, sensitive or linked directory'})
                    else:
                        kept.append(d)
                dirs[:] = kept
                for name in sorted(files):
                    path = Path(base) / name
                    if path.is_symlink() or path.is_junction():
                        self.exclusions.append({'path': str(path), 'reason': 'Linked file'})
                        continue
                    if path.suffix.lower() in EXTENSIONS and not name.startswith('.env'):
                        if self.generated_file(path):
                            self.exclusions.append({'path': str(path), 'reason': 'IncidentAI generated export'})
                            continue
                        result.add(path)
                        if len(result) > limit:
                            raise ValueError('Maximum 100 input files; select a smaller snapshot.')
        if len(result) > limit:
            raise ValueError('Maximum 100 input files.')
        return [self.check(path) for path in sorted(result)]
