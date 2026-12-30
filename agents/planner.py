from schemas import Plan, Hypothesis


def plan(client, summary, catalogue):
    if not client.available:
        return Plan(hypotheses=[
            Hypothesis(hypothesis='Service or dependency failure (unverified)', query=summary[:500]),
            Hypothesis(hypothesis='Monitoring artifact or expected behavior (unverified)', query='health success normal expected synthetic alert error'),
        ])
    return client.run(Plan, 'Create 2–5 competing hypotheses and one search query per hypothesis. You see only the summary and data catalogue. Do not claim these hypotheses are established facts.',
                      {'summary': summary, 'catalogue': catalogue})
