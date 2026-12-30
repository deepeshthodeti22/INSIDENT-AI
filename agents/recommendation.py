from schemas import Recommendation


def recommend(client, diagnosis):
    return client.run(Recommendation,
        'Prepare a PROPOSAL only. Include remediation, supporting evidence IDs from diagnosis, risks, impact, validation and rollback. When diagnosis is inconclusive, recommend evidence collection and human assessment. Never claim or initiate execution.',
        {'diagnosis': diagnosis.model_dump()})
