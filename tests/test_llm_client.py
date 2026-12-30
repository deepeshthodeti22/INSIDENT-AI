from pydantic_ai.models.test import TestModel
from core.llm_client import LLMClient
from schemas import Plan


def test_real_pydantic_ai_structured_output_offline():
    model = TestModel(custom_output_args={'hypotheses': [
        {'hypothesis': 'Dependency failure', 'query': 'timeout'},
        {'hypothesis': 'Expected synthetic traffic', 'query': 'synthetic'},
    ]})
    client = LLMClient(enabled=True, model=model)
    result = client.run(Plan, 'Create competing hypotheses.', {'summary':'test incident'})
    assert len(result.hypotheses) == 2
    assert client.usage.input_tokens is not None


def test_disabled_never_uses_configured_endpoint(monkeypatch):
    monkeypatch.setenv('LLM_API_KEY', 'not-a-real-key')
    monkeypatch.setenv('LLM_MODEL', 'example')
    assert not LLMClient(enabled=False).available


def test_real_tool_calling_with_registered_evidence(tmp_path):
    from agents.investigator import Investigator
    from core.state import InvestigationState
    from storage.database import Database
    from safety.path_policy import PathPolicy
    from schemas import Diagnosis
    source = tmp_path / 'service.log'
    source.write_text('database schema column missing')
    state = InvestigationState('test-case')
    investigator = Investigator(PathPolicy([source]), state, Database(tmp_path / 'state.sqlite3'))
    evidence = investigator.call('read_text_file', path=str(source))
    model = TestModel(custom_output_args={
        'incident_decision': 'incident', 'failure_domain': 'database', 'severity': 'high',
        'classification_claims': [{'text': 'Missing database column observed', 'evidence_ids': [evidence[0].evidence_id]}],
    })
    client = LLMClient(enabled=True, model=model)
    diagnosis = client.run(Diagnosis, 'Investigate cited evidence.', {'evidence': [evidence[0].model_dump()]}, investigator)
    assert diagnosis.incident_decision == 'incident'
    assert state.tool_calls >= 3  # initial read and both registered TestModel tool calls
