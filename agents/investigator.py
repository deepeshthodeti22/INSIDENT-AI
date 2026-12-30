import json
import re
from pathlib import Path
from hashlib import sha256
from schemas import Evidence, utcnow
from tools.file_reader import FileReader
from tools.repository_reader import RepositoryReader
from tools.evidence_retrieval import EvidenceIndex
from tools.redaction import redact, redact_tree
from tools.timeline import build_timeline
from tools.dependency_graph import build_dependency_graph
from tools.anomaly_detection import detect_anomalies
from safety.read_only_guard import require_allowed


class Investigator:
    def __init__(self, policy, state, database, progress=lambda _: None):
        self.policy, self.state, self.database, self.progress = policy, state, database, progress
        self.reader = FileReader(policy)
        self.repo = RepositoryReader(policy, self.reader)
        self.index = EvidenceIndex([])

    def audit(self, operation, detail, **data):
        event = {'timestamp': utcnow(), 'operation': operation, 'detail': redact(detail), **redact_tree(data)}
        self.state.audit.append(event)
        self.database.save('reasoning_traces', self.state.incident_id, event)
        self.progress(f'{operation}: {event["detail"]}')

    def record(self, path, text, operation, source_type='file', reference=''):
        source = str(path)
        clean = redact(text)
        items = []
        lines = [(n, line) for n, line in enumerate(clean.splitlines(), 1) if line.strip()]
        capacity = min(self.state.max_evidence - len(self.state.evidence), self.state.source_limit or self.state.max_evidence)
        chosen = lines
        if len(lines) > capacity:
            indices = [round(i * (len(lines) - 1) / (capacity - 1)) for i in range(capacity)] if capacity > 1 else ([0] if capacity else [])
            chosen = [lines[i] for i in indices]
            self.audit('budget', f'{Path(source).name}: retained {len(chosen)} of {len(lines)} records using evenly spaced sampling. Narrow the input scope for complete coverage.')
        self.state.coverage.append({'source': redact(source), 'operation': operation, 'records_seen': len(lines), 'records_retained': len(chosen), 'records_omitted': len(lines) - len(chosen), 'shortened_snippets': sum(len(line) > 2000 for _, line in chosen)})
        for line_no, line in chosen:
            stamp = re.search(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})', line)
            item = Evidence(source_id='src_' + sha256(source.encode()).hexdigest()[:12], source_type=source_type,
                            source_name=redact(Path(source).name), file_path=redact(source), record_reference=reference or f'line {line_no}',
                            timestamp=stamp.group() if stamp else None, snippet=line[:2000], redaction_status='redacted' if clean != text else 'clean', tool_name=operation)
            self.state.evidence.append(item)
            items.append(item)
            self.database.save('evidence', self.state.incident_id, item)
            self.database.save('observations', self.state.incident_id, {'evidence_id': item.evidence_id, 'operation': operation})
        self.index = EvidenceIndex(self.state.evidence)
        return items

    def call(self, operation, **kwargs):
        require_allowed(operation)
        if self.state.tool_calls >= self.state.max_tool_calls:
            raise ValueError('Investigation tool-call budget exceeded.')
        self.state.tool_calls += 1
        audit_args = {key: {'item_count': len(value)} if isinstance(value, list) else value for key, value in kwargs.items()}
        self.audit(operation, 'Read-only tool requested', arguments=audit_args)
        if operation in ('retrieve_similar_evidence', 'search_logs'):
            results = self.index.search(kwargs['query'], source_id=kwargs.get('source_id'))
        elif operation in ('read_text_file', 'read_json_file', 'read_csv_file'):
            path = self.policy.check(kwargs['path'])
            self.state.bytes_read += path.stat().st_size
            if self.state.bytes_read > self.state.max_bytes:
                raise ValueError('Aggregate input exceeds 10 MiB budget.')
            data = getattr(self.reader, operation)(path)
            text = data if isinstance(data, str) else '\n'.join(json.dumps(row, ensure_ascii=False) for row in data) if isinstance(data, list) else json.dumps(data, ensure_ascii=False)
            results = self.record(path, text, operation)
        elif operation in ('inspect_repository', 'inspect_git_log', 'inspect_git_diff', 'search_repository'):
            data = getattr(self.repo, operation)(**kwargs)
            if isinstance(data, list):
                text = '\n'.join(json.dumps(item, ensure_ascii=False) for item in data)
            elif operation == 'inspect_git_diff':
                text = data['note'] + '\n' + data['diff']
            else:
                text = json.dumps(data, ensure_ascii=False)
            results = self.record(kwargs['path'], text[:24000], operation, 'repository', operation)
        elif operation == 'build_timeline':
            return build_timeline(kwargs['events'])
        elif operation == 'build_dependency_graph':
            return build_dependency_graph(kwargs['dependencies'])
        elif operation == 'detect_anomalies':
            data = detect_anomalies(kwargs['metrics'])
            results = self.record(kwargs.get('source', 'metric analysis'), json.dumps(data), operation, 'analysis')
        else:
            raise PermissionError('Unimplemented tool.')
        self.audit(operation, f'Returned {len(results)} evidence items.', evidence_ids=[item.evidence_id for item in results])
        return results
