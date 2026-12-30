STAGES = ('loading', 'planning', 'investigating', 'assessing', 'recommending', 'awaiting_approval')


def manual_diagnosis(reason):
    from schemas import Diagnosis
    return Diagnosis(confidence_rationale='Manual assessment required. No verified AI root-cause diagnosis is available.', missing_evidence=[reason, 'Owner-verified baseline, affected scope and corroborating change history.'])
