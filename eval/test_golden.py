import os
import warnings

import pytest

import harness

THRESHOLDS = harness.load_thresholds()
SCORES = {s.folder: s for s in harness.grade_all()}
DETECTIONS = {d.folder: d for d in harness.grade_detection_all()}


@pytest.mark.parametrize("folder", sorted(SCORES))
def test_okr1_parsing_accuracy(folder):  # E01-REQ-06, E01-REQ-07, INV-11
    s = SCORES[folder]
    fails = [f for f in harness.gate([s], THRESHOLDS) if "overall" not in f]
    assert not fails, "; ".join(fails)
    if s.graded and harness.band(s.accuracy, THRESHOLDS["okr1"]) == "warn":
        warnings.warn(f"OKR-1 for {folder} is below Good: {s.accuracy:.2%}")


def test_release_gate_overall():  # E01-REQ-07
    assert not [f for f in harness.gate(list(SCORES.values()), THRESHOLDS) if "overall" in f]


@pytest.mark.parametrize("folder", sorted(DETECTIONS))
def test_okr2_3_4_detection(folder):  # E03-REQ-09, INV-11
    fails = harness.detection_gate([DETECTIONS[folder]], THRESHOLDS)
    assert not [f for f in fails if "overall" not in f], "; ".join(fails)
    d = DETECTIONS[folder]
    for key, attr, label in harness.METRICS:
        if d.graded and harness.band(getattr(d, attr), THRESHOLDS[key]) == "warn":
            warnings.warn(f"{label} for {folder} is below Good: {getattr(d, attr):.2%}")


def test_detection_gate_overall():  # E03-REQ-09
    assert not [f for f in harness.detection_gate(list(DETECTIONS.values()), THRESHOLDS) if "overall" in f]


def _client():
    from autopay.enrich import AnthropicClient, ClaudeCliClient
    if os.environ.get("ANTHROPIC_API_KEY"):
        return AnthropicClient()
    if os.environ.get("CLAUDE_BACKEND") == "cli":  # claude.ai subscription through the Claude Code CLI
        return ClaudeCliClient()
    pytest.skip("set ANTHROPIC_API_KEY, or CLAUDE_BACKEND=cli after `claude auth login`")


@pytest.fixture(scope="module")
def naming():
    client = _client()
    return [harness.grade_naming(harness.GOLDEN / f, client) for f in ("hdfc", "sbi")]  # two folders keep the paid run small


@pytest.mark.llm
def test_okr5_merchant_naming(naming):  # E03-REQ-20
    score = sum(n.named for n in naming) / sum(n.items for n in naming)
    assert score >= THRESHOLDS["okr5"]["passable"], f"OKR-5 {score:.2%}"


@pytest.mark.llm
def test_okr6_unrecognised_is_raised(naming):  # E03-REQ-18, OKR-6
    assert all(n.unrecognised_ok == n.unrecognised for n in naming)
    assert sum(n.flag_ok for n in naming) / sum(n.flag_total for n in naming) >= THRESHOLDS["okr6"]["passable"]


@pytest.mark.llm
def test_okr7_explanations_are_collected_for_reviewers(naming):  # E03-REQ-21
    path = harness.write_explanations(naming, harness.ROOT / "out" / "explanations.md")
    assert path.read_text().count("\n- ") >= sum(n.items for n in naming) - len(naming)
