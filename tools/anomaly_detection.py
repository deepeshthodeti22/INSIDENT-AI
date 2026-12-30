import numpy as np
from sklearn.ensemble import IsolationForest


def detect_anomalies(metrics):
    if len(metrics) < 30:
        return {'status': 'anomaly detection skipped: insufficient baseline data', 'rows': []}
    if len(metrics) > 5000:
        raise ValueError('Metric row budget exceeded.')
    values = np.asarray(metrics, dtype=float)
    if values.ndim != 2 or not 1 <= values.shape[1] <= 32 or not np.isfinite(values).all():
        raise ValueError('Metrics must be finite rectangular numeric rows with 1–32 columns.')
    model = IsolationForest(n_estimators=100, contamination='auto', random_state=42, n_jobs=1)
    predictions = model.fit_predict(values)
    scores = model.decision_function(values)
    return {'status': 'candidate anomalies; not proof of root cause', 'rows': [{'row': i + 1, 'score': float(scores[i])} for i, value in enumerate(predictions) if value == -1][:50]}
