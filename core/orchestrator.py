import json
from pathlib import Path
from schemas import Incident, ApprovalPackage, Recommendation, Decision, utcnow
from core.state import InvestigationState
from core.llm_client import LLMClient
from core.workflow import manual_diagnosis
from storage.database import Database
from safety.path_policy import PathPolicy
from safety.prompt_injection_guard import suspicious
from safety.evidence_validator import validate_package
from tools.redaction import redact, redact_tree
from agents.investigator import Investigator
from agents.planner import plan
from agents.diagnosis import diagnose
from agents.assessor import assess
from agents.recommendation import recommend


class Orchestrator:
    def __init__(self, data_dir, progress=lambda _: None):
        self.data_dir = Path(data_dir).resolve()
        self.progress = progress
        self.database = None

    def investigate(self, summary, inputs, use_llm=False, client=None):
        policy = PathPolicy(inputs)
        destinations = (self.data_dir / 'incidentai.sqlite3', self.data_dir / 'outputs')
        if any(root == dest or root in dest.parents or dest in root.parents for root in policy.roots for dest in destinations) or any(p == dest or dest in p.parents for p in policy.files for dest in destinations):
            raise ValueError('Application data directory must be separate from investigated inputs.')
        paths = policy.catalogue()
        if not paths:
            raise ValueError('Select at least one supported input file.')
        self.database = Database(self.data_dir / 'incidentai.sqlite3')
        incident = Incident(summary=redact(summary.strip()))
        self.database.save('incidents', incident.incident_id, incident)
        state = InvestigationState(incident.incident_id)
        tools = Investigator(policy, state, self.database, self.progress)
        tools.audit('loading', 'Loading approved files; external model use is ' + ('enabled.' if use_llm else 'disabled.'))
        dependencies, metrics = [], []
        for index, path in enumerate(paths):
            # Share the unchanged record budget across all selected sources.
            state.source_limit = max(1, (state.max_evidence - len(state.evidence)) // (len(paths) - index))
            operation = {'.json': 'read_json_file', '.csv': 'read_csv_file'}.get(path.suffix.lower(), 'read_text_file')
            try:
                items = tools.call(operation, path=str(path))
                self.database.save('files', incident.incident_id, {'path': str(path), 'source_id': items[0].source_id if items else None, 'size': path.stat().st_size})
                for item in items:
                    if suspicious(item.snippet):
                        tools.audit('safety', 'Potential instruction injection detected; retained as untrusted evidence.', evidence_ids=[item.evidence_id])
                    if path.suffix.lower() == '.json':
                        try:
                            data = json.loads(item.snippet)
                            if isinstance(data, dict):
                                for edge in data.get('dependencies', [])[:200]:
                                    dependencies.append({'source': str(edge['source']), 'target': str(edge['target']), 'evidence_id': item.evidence_id})
                        except (ValueError, KeyError, TypeError):
                            pass
                if path.suffix.lower() == '.csv':
                    numeric = []
                    for item in items:
                        try:
                            row = json.loads(item.snippet)
                            values = [float(value) for key, value in row.items() if key.lower() not in ('timestamp', 'time', 'date', 'id')]
                            if values:
                                numeric.append(values)
                        except (ValueError, TypeError):
                            continue
                    metrics.append((path, numeric))
            except (ValueError, OSError, UnicodeError) as exc:
                tools.audit('input_skipped', f'{path.name}: {type(exc).__name__}: {str(exc)[:300]}')
        state.source_limit = None
        for root in policy.roots:
            if (root / '.git').exists():
                for operation in ('inspect_repository', 'inspect_git_log', 'inspect_git_diff'):
                    try:
                        tools.call(operation, path=str(root))
                    except Exception as exc:
                        tools.audit('repository_skipped', f'{operation}: {type(exc).__name__}')
        for path, rows in metrics:
            try:
                tools.call('detect_anomalies', metrics=rows, source=str(path))
            except ValueError as exc:
                tools.audit('analysis_skipped', str(exc))
        if not state.evidence:
            raise ValueError('No readable evidence was loaded. Check file types, encoding and size.')
        timeline = tools.call('build_timeline', events=[{'timestamp': item.timestamp, 'event': item.snippet[:500], 'evidence_id': item.evidence_id} for item in state.evidence if item.timestamp])
        graph = tools.call('build_dependency_graph', dependencies=dependencies[:200])
        llm = client or LLMClient(enabled=use_llm)
        partial = any(row['records_omitted'] or row['shortened_snippets'] for row in state.coverage) or any(event['operation'] in ('input_skipped', 'repository_skipped', 'analysis_skipped') for event in state.audit)
        if partial:
            # Incomplete collection never gets promoted to a verified model diagnosis.
            llm = LLMClient(enabled=False)
            tools.audit('coverage', 'Partial evidence coverage: model diagnosis disabled; narrow sources and investigate again.')
        for excluded in policy.exclusions:
            tools.audit('input_excluded', excluded['reason'], path=excluded['path'])
        diagnosis = manual_diagnosis('LLM unavailable or disabled. No AI classification or root cause was fabricated.')
        recommendation = Recommendation()
        status = 'manual_assessment_required'
        llm_status = 'LLM unavailable' if not llm.available else 'LLM connected'
        planned = None
        try:
            tools.audit('planning', 'Creating competing hypotheses from summary and file catalogue.')
            planned = plan(llm, incident.summary, [{'source_id': item.source_id, 'name': item.source_name, 'type': item.source_type} for item in state.evidence if item.record_reference == 'line 1'][:100])
            self.database.save('hypotheses', incident.incident_id, planned)
            selected = {}
            for hypothesis in planned.hypotheses:
                for item in tools.call('retrieve_similar_evidence', query=hypothesis.query):
                    selected[item.evidence_id] = item
            # Include a small deterministic cross-section so zero lexical overlap is explicit.
            for item in state.evidence[:8]:
                selected.setdefault(item.evidence_id, item)
            if llm.available:
                tools.audit('investigating', 'Requesting typed diagnosis from retrieved evidence.')
                candidate = diagnose(llm, incident.summary, planned, list(selected.values())[:50], tools)
                tools.audit('assessing', 'Validating citations and checking claim support.')
                assessment = assess(llm, candidate, state.evidence)
                tools.audit('assessment', 'Claim support check completed.', assessment=assessment.model_dump())
                if not assessment.accepted or assessment.unsupported_claims:
                    diagnosis = manual_diagnosis('Assessor rejected unsupported conclusions. ' + '; '.join(assessment.unsupported_claims + assessment.missing_evidence)[:1500])
                else:
                    diagnosis = candidate
                    tools.audit('recommending', 'Preparing a non-executing proposal for human review.')
                    recommendation = recommend(llm, diagnosis)
                    status = 'awaiting_approval'
        except Exception as exc:
            # Provider exception bodies can echo credentials/source data: retain class only.
            tools.audit('agent_failure', f'Agent processing stopped ({type(exc).__name__}); manual assessment required.')
            llm_status = 'LLM unavailable or output rejected: ' + type(exc).__name__
            diagnosis = manual_diagnosis('Model request failed or model output did not pass validation.')
            recommendation = Recommendation()
        llm.usage.tool_call_total = state.tool_calls
        package = ApprovalPackage(incident=incident, status=status, llm_status=llm_status, diagnosis=diagnosis,
                                  recommendation=recommendation, investigation_plan=planned, timeline=timeline, dependency_graph=graph,
                                  evidence=state.evidence, usage=llm.usage, coverage=redact_tree({'partial': partial, 'limit': state.max_evidence, 'sources': state.coverage, 'exclusions': policy.exclusions}))
        warnings = [event['detail'] for event in state.audit if event['operation'] in ('budget', 'input_skipped', 'repository_skipped', 'analysis_skipped')]
        if warnings:
            package.diagnosis.missing_evidence = (package.diagnosis.missing_evidence + warnings)[:20]
        try:
            validate_package(package)
        except ValueError:
            package.diagnosis = manual_diagnosis('Output failed citation validation.')
            package.recommendation = Recommendation()
            package.status = 'manual_assessment_required'
            validate_package(package)
        self.database.save('diagnoses', incident.incident_id, package.diagnosis)
        self.database.save('recommendations', incident.incident_id, package.recommendation)
        self.database.save('usage_records', incident.incident_id, package.usage)
        tools.audit('awaiting_approval', 'Investigation completed. Human review required; approval cannot execute changes.')
        from reports.generator import export_package
        export_package(package, state.audit, self.data_dir / 'outputs')
        return package, state.audit

    def decide(self, package, decision, note='', trace=None):
        validate_package(package)
        result = Decision(decision=decision, note=redact(note))
        if result.decision == 'pending':
            raise ValueError('Choose a review decision.')
        # One durable write only. There is intentionally no remediation interface.
        database = self.database or Database(self.data_dir / 'incidentai.sqlite3')
        database.save('human_decisions', package.incident.incident_id, result)
        event = {'timestamp': utcnow(), 'operation': 'human_decision', 'detail': 'Review recorded; no remediation executed.', 'decision': result.model_dump()}
        database.save('reasoning_traces', package.incident.incident_id, event)
        if trace is not None:
            trace.append(event)
        package.human_decision = result
        return result
