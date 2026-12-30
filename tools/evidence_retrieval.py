from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class EvidenceIndex:
    def __init__(self, evidence):
        self.evidence = list(evidence)
        self.vectorizer = TfidfVectorizer(max_features=20000, sublinear_tf=True)
        self.matrix = None
        if self.evidence:
            try:
                self.matrix = self.vectorizer.fit_transform([e.snippet for e in self.evidence])
            except ValueError:
                pass

    def search(self, query, limit=12, source_id=None):
        if self.matrix is None:
            return []
        scores = cosine_similarity(self.vectorizer.transform([query[:2000]]), self.matrix).ravel()
        order = scores.argsort()[::-1]
        return [self.evidence[i].model_copy(update={'relevance_score': float(scores[i])})
                for i in order if scores[i] > 0 and (source_id is None or self.evidence[i].source_id == source_id)][:min(limit, 30)]
