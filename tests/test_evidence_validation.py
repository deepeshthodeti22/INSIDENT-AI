import pytest
from schemas import Claim, Diagnosis
from safety.evidence_validator import validate_diagnosis


def test_valid_and_invalid(evidence):
    valid = Diagnosis(selected_root_cause=Claim(text='possible schema mismatch', evidence_ids=[evidence[0].evidence_id]), confidence=0.5)
    validate_diagnosis(valid, evidence)
    valid.selected_root_cause.evidence_ids = ['invented']
    with pytest.raises(ValueError):
        validate_diagnosis(valid, evidence)


def test_classification_requires_evidence():
    with pytest.raises(ValueError):
        validate_diagnosis(Diagnosis(incident_decision='false_alarm'), [])
