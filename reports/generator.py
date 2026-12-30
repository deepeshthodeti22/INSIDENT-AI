import json
from pathlib import Path
from safety.evidence_validator import validate_package
from tools.redaction import redact_tree


def markdown(package):
    validate_package(package)
    data = redact_tree(package.model_dump(mode='json'))
    diagnosis = data['diagnosis']
    lines = ['# IncidentAI — Human approval package', '', data['incident']['summary'], '',
             f"**Status:** {data['status']} · {data['llm_status']}",
             f"**Decision:** {diagnosis['incident_decision']} · **Domain:** {diagnosis['failure_domain']} · **Severity:** {diagnosis['severity']}",
             f"**Root-cause confidence:** {diagnosis['confidence']:.0%}", '', diagnosis['confidence_rationale'], '',
             '**Approval records a decision only. No remediation is executed.**', '', '## Diagnosis']
    root = diagnosis['selected_root_cause']
    lines += [f"Root cause: {root['text']} [{', '.join(root['evidence_ids'])}]" if root else 'Root cause: inconclusive; manual assessment required.']
    for name in ('classification_claims', 'hypotheses_considered', 'causal_chain', 'contradictions'):
        lines += ['', '### ' + name.replace('_', ' ').title()]
        lines += [f"- {claim['text']} [{', '.join(claim['evidence_ids'])}]" for claim in diagnosis[name]] or ['- None established.']
    lines += ['', '### Missing evidence'] + [f'- {item}' for item in diagnosis['missing_evidence']]
    for name, value in data['recommendation'].items():
        lines += ['', '## ' + name.replace('_', ' ').title()]
        lines += [f'- {item}' for item in value] if isinstance(value, list) else [value]
    for name in ('coverage', 'investigation_plan', 'timeline', 'dependency_graph', 'human_decision', 'usage'):
        lines += ['', '## ' + name.replace('_', ' ').title(), '```json', json.dumps(data[name], indent=2, ensure_ascii=False), '```']
    lines += ['', '## Evidence registry']
    for item in data['evidence']:
        lines += ['', f"### {item['evidence_id']} — {item['source_name']}", f"Source: {item['file_path']} ({item['record_reference']}); retrieved {item['retrieved_at']}; {item['tool_name']}", '', '    ' + item['snippet'].replace('\n', '\n    ')]
    return '\n'.join(lines) + '\n'


def export_package(package, trace, output_dir):
    validate_package(package)
    root = Path(output_dir)
    clean = redact_tree(package.model_dump(mode='json'))
    files = {
        'approval_packages/approval_package.json': json.dumps(clean, indent=2, ensure_ascii=False),
        'reports/incident_report.md': markdown(package),
        'traces/reasoning_trace.jsonl': '\n'.join(json.dumps(redact_tree(event), ensure_ascii=False) for event in trace) + '\n',
        'usage/usage_declaration.json': json.dumps({**clean['usage'], 'read_only': True, 'remediation_executed': False,
            'trace_scope': 'Observable workflow events, tool operations, evidence IDs and concise assessment findings. No private chain-of-thought.',
            'limitations': 'Redaction is best effort. Citation existence does not establish causality. Human review is mandatory.'}, indent=2),
    }
    # Keep both requested latest paths and per-incident archives to prevent history loss.
    for relative, content in files.items():
        for base in (root, root / 'incidents' / package.incident.incident_id):
            destination = base / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            temporary = destination.with_suffix(destination.suffix + '.tmp')
            temporary.write_text(content, encoding='utf-8')
            temporary.replace(destination)
    return root / 'approval_packages' / 'approval_package.json'
