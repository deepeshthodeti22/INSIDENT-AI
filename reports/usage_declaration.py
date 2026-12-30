from schemas import Usage


def declaration(usage: Usage):
    return {**usage.model_dump(), 'read_only': True, 'remediation_executed': False,
            'trace_scope': 'Observable audit events only; no private chain-of-thought.'}
