from schemas import Diagnosis


def diagnose(client, summary, plan, evidence, investigator):
    return client.run(Diagnosis,
        'Investigate each competing hypothesis. Use retrieval tools if needed. Every substantive finding including classification, hypotheses, contradictions, root cause and causal links needs evidence IDs. '
        'A valid ID is necessary but does not alone prove a claim. Distinguish false alarms from recovery after real failures. '
        'Use a null selected_root_cause and confidence 0 when inconclusive. Confidence measures root-cause confidence; explain limitations concisely. Do not invent timestamps or dependencies.',
        {'summary': summary, 'plan': plan.model_dump(), 'evidence': [item.model_dump() for item in evidence]}, investigator)
