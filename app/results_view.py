from PySide6.QtWidgets import QPlainTextEdit
from safety.evidence_validator import validate_package


class ResultsView(QPlainTextEdit):
    """Readable inert text; source markup and URLs never execute."""
    def __init__(self):
        super().__init__()
        self.setReadOnly(True)
        self.setPlaceholderText('NO INVESTIGATION LOADED\n\nChoose sources in Intake, then start a read-only investigation.\nFindings, uncertainties and proposals will appear here.')

    def set_package(self, package):
        validate_package(package)
        d = package.diagnosis
        lines = ['ASSESSMENT', '─' * 64, package.incident.summary, '',
                 f'{d.incident_decision.upper()} / Domain: {d.failure_domain} / Severity: {d.severity}',
                 f'Root-cause confidence: {d.confidence:.0%} / {package.llm_status}', '', d.confidence_rationale]
        if package.coverage.get('partial'):
            lines += ['', 'PARTIAL COVERAGE — Records were sampled, shortened or skipped.', 'Narrow the sources and rerun. Model diagnosis is disabled for this scan.']
        def section(title, values):
            lines.extend(['', title.upper(), '─' * 64])
            lines.extend(values or ['None established.'])
        def claim(c):
            return c.text + '\n  Evidence: ' + ', '.join(c.evidence_ids)
        section('Root cause', [claim(d.selected_root_cause)] if d.selected_root_cause else ['inconclusive — manual assessment required.'])
        for name in ('classification_claims', 'hypotheses_considered', 'causal_chain', 'contradictions'):
            section(name.replace('_', ' '), [claim(c) for c in getattr(d, name)])
        section('Missing evidence', d.missing_evidence)
        if package.investigation_plan:
            section('Investigation plan / unverified hypotheses', [h.hypothesis + '\n  Search: ' + h.query for h in package.investigation_plan.hypotheses])
        for name, value in package.recommendation.model_dump().items():
            section(name.replace('_', ' '), value if isinstance(value, list) else [value])
        section('Timeline', [f'{e["timestamp"]}  {e["event"]}\n  Evidence: {e["evidence_id"]}' for e in package.timeline])
        section('Dependencies / relationships, not proven causes', [f'{e["source"]} → {e["target"]}  [{e["evidence_id"]}]' for e in package.dependency_graph.get('edges', [])])
        section('Source coverage', [f'{s["source"]}\n  {s["records_retained"]} / {s["records_seen"]} records; {s["records_omitted"]} omitted; {s["shortened_snippets"]} shortened' for s in package.coverage.get('sources', [])])
        section('Excluded from scan', [f'{e["path"]} — {e["reason"]}' for e in package.coverage.get('exclusions', [])])
        section('Review record', [package.human_decision.decision, package.human_decision.note, 'Approval records a decision only. No remediation is executed.'])
        section('Usage', [f'{key}: {value}' for key, value in package.usage.model_dump().items()])
        self.setPlainText('\n'.join(lines))
