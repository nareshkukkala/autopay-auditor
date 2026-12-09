import warnings

import pytest

import harness

THRESHOLDS = harness.load_thresholds()
SCORES = {s.folder: s for s in harness.grade_all()}


@pytest.mark.parametrize("folder", sorted(SCORES))
def test_okr1_parsing_accuracy(folder):  # E01-REQ-06, E01-REQ-07, INV-11
    s = SCORES[folder]
    fails = [f for f in harness.gate([s], THRESHOLDS) if "overall" not in f]
    assert not fails, "; ".join(fails)
    if s.graded and harness.band(s.accuracy, THRESHOLDS["okr1"]) == "warn":
        warnings.warn(f"OKR-1 for {folder} is below Good: {s.accuracy:.2%}")


def test_release_gate_overall():  # E01-REQ-07
    assert not [f for f in harness.gate(list(SCORES.values()), THRESHOLDS) if "overall" in f]


@pytest.mark.llm
def test_okr5_merchant_naming():  # E01-REQ-10
    pytest.skip("pending: needs the enrich module (E03)")


@pytest.mark.llm
def test_okr7_explanation_rating():  # E01-REQ-10
    pytest.skip("pending: needs the enrich module (E03)")
