"""Negative and drop-in tests for the harness itself."""
import json
import shutil
from pathlib import Path

import harness
from autopay.ingest import parse

T = harness.load_thresholds()
HDFC = harness.GOLDEN / "hdfc"


def test_clean_parse_scores_full():  # E01-REQ-06
    s = harness.grade_folder(HDFC)
    assert s.graded and s.correct == s.total and s.accuracy == 1.0


def test_dropping_three_percent_fails_okr1():  # E01-REQ-07
    def lossy(data):
        rows = parse(data)
        return rows[: int(len(rows) * 0.97)]

    s = harness.grade_folder(HDFC, lossy)
    assert harness.band(s.accuracy, T["okr1"]) == "fail"


def test_right_date_wrong_amount_is_wrong():  # E01-REQ-06 accuracy rule
    def wrong_amount(data):
        rows = parse(data)
        rows[0] = rows[0].model_copy(update={"debit": rows[0].debit + 1})
        return rows

    s = harness.grade_folder(HDFC, wrong_amount)
    assert s.correct == s.total - 2  # one row each in the PDF and the CSV


def test_between_passable_and_good_warns():  # E01-REQ-07
    assert harness.band(0.985, T["okr1"]) == "warn"
    assert harness.band(0.995, T["okr1"]) == "ok"


def test_strict_threshold_fails():  # E01-REQ-08
    assert harness.band(0.999, {"passable": 1.0, "good": 1.0}) == "fail"


def test_new_folder_is_graded_without_code_change(tmp_path):  # E01-REQ-09
    shutil.copytree(HDFC, tmp_path / "hdfc-2")
    names = [s.folder for s in harness.grade_all(tmp_path)]
    assert names == ["hdfc-2"]
    assert harness.grade_all(tmp_path)[0].graded


def test_unparsed_layout_is_pending_not_failed(tmp_path):  # INV-11 for banks outside the required list
    shutil.copytree(HDFC, tmp_path / "other-1")
    (tmp_path / "other-1" / "statement.csv").write_text("unknown,layout\n1,2\n")
    (tmp_path / "other-1" / "statement.pdf").write_bytes(b"%PDF-1.4 junk")
    labels = tmp_path / "other-1" / "labels.json"
    data = json.loads(labels.read_text())
    data["bank"] = "otherbank"
    labels.write_text(json.dumps(data))
    s = harness.grade_folder(tmp_path / "other-1")
    assert not s.graded
    assert not harness.gate([s], T)
    assert any("pending (no parser)" in l for l in harness.table([s], T))


def test_unreadable_matching_file_counts_wrong():  # a broken parser must not pass silently
    from autopay.ingest import UnreadableStatement

    def broken(_):
        raise UnreadableStatement

    s = harness.grade_folder(HDFC, broken)
    assert s.graded and s.correct == 0


def test_gate_names_okr1_and_folder_when_rows_dropped():  # E01-REQ-07
    def lossy(data):
        rows = parse(data)
        return rows[: int(len(rows) * 0.97)]

    fails = harness.gate([harness.grade_folder(HDFC, lossy)], T)
    assert any("OKR-1" in f and "hdfc" in f for f in fails)


def test_gate_reads_bands_from_a_thresholds_file(tmp_path):  # E01-REQ-08
    strict = tmp_path / "t.toml"
    strict.write_text((harness.ROOT / "thresholds.toml").read_text().replace("passable = 0.98", "passable = 1.01"))
    assert harness.gate([harness.grade_folder(HDFC)], harness.load_thresholds(strict))
    assert not harness.gate([harness.grade_folder(HDFC)], T)


def test_required_parser_that_stops_matching_fails_the_gate():  # INV-11
    def no_match(_):
        raise harness.UnsupportedFormat

    fails = harness.gate([harness.grade_folder(HDFC, no_match)], T)
    assert any("no longer reads" in f for f in fails)


def test_extra_parsed_rows_count_wrong():  # OKR-1 accuracy rule
    def padded(data):
        rows = parse(data)
        return rows + rows[:3]

    s = harness.grade_folder(HDFC, padded)
    assert s.correct < s.total


def test_llm_tests_skipped_without_marker_and_selected_with_it(tmp_path):  # E01-REQ-10
    import subprocess
    import sys

    conftest = (harness.ROOT / "conftest.py").read_text().replace("import harness\n", "")
    conftest = conftest.replace("    terminalreporter.section", "    return\n    terminalreporter.section")
    (tmp_path / "conftest.py").write_text(conftest)
    (tmp_path / "test_x.py").write_text("import pytest\n@pytest.mark.llm\ndef test_x():\n    pass\ndef test_y():\n    pass\n")

    def run(*args):
        return subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *args], cwd=tmp_path, capture_output=True, text=True).stdout

    assert "1 passed, 1 skipped" in run()
    assert "1 passed" in run("-m", "llm") and "skipped" not in run("-m", "llm")


def test_clean_detection_scores_full():  # E03-REQ-09
    d = harness.grade_detection(HDFC)
    assert d.graded and (d.recall, d.precision, d.channel) == (1.0, 1.0, 1.0)


def test_dropping_a_mandate_item_fails_okr2():  # E03-REQ-09, INV-11
    d = harness.grade_detection(HDFC, detector=lambda tx: harness.detect(tx)[1:])
    assert d.recall < T["okr2"]["passable"]
    assert any("OKR-2" in f and "hdfc" in f for f in harness.detection_gate([d], T))


def test_invented_item_fails_okr3():  # E03-REQ-09
    def noisy(tx):
        items = harness.detect(tx)
        return items + [items[0].model_copy(update={"merchant": f"GHOST {n}"}) for n in range(5)]

    d = harness.grade_detection(HDFC, detector=noisy)
    assert d.precision < T["okr3"]["passable"] and any("OKR-3" in f for f in harness.detection_gate([d], T))


def test_wrong_channel_fails_okr4():  # E03-REQ-09
    d = harness.grade_detection(HDFC, detector=lambda tx: [i.model_copy(update={"channel": "other"}) for i in harness.detect(tx)])
    assert d.channel < T["okr4"]["passable"] and any("OKR-4" in f for f in harness.detection_gate([d], T))


def test_missing_date_is_not_found():  # every debit of an item must be present
    d = harness.grade_detection(HDFC, detector=lambda tx: [i.model_copy(update={"amounts": i.amounts[1:]}) for i in harness.detect(tx)])
    assert d.found == 0


def test_wrong_frequency_is_not_found():  # E03-REQ-01/02
    d = harness.grade_detection(HDFC, detector=lambda tx: [i.model_copy(update={"frequency": "weekly"}) for i in harness.detect(tx)])
    assert d.found < d.labelled


def test_gate_includes_detection_failures():  # INV-11
    d = harness.grade_detection(HDFC, detector=lambda tx: harness.detect(tx)[1:])
    assert any("OKR-2" in f for f in harness.gate([harness.grade_folder(HDFC)], T, [d]))


def test_dropping_flags_fails_okr6():  # E03-REQ-13, INV-11
    d = harness.grade_detection(HDFC, detector=lambda tx: [i.model_copy(update={"flags": []}) for i in harness.detect(tx)])
    assert d.flag < T["okr6"]["passable"] and any("OKR-6" in f for f in harness.detection_gate([d], T))


def test_extra_flag_fails_okr6():  # E03-REQ-13
    bogus = [{"type": "duplicate", "detail": "x"}]
    d = harness.grade_detection(HDFC, detector=lambda tx: [i.model_copy(update={"flags": bogus}) for i in harness.detect(tx)])
    assert d.flag < T["okr6"]["passable"]


MERCHANTS = [r["merchant"] for r in json.loads((HDFC / "labels.json").read_text())["recurring"]]


class _Namer:
    """Fake Claude: names each item after its narration's merchant, and says low confidence for the cryptic one."""

    def complete(self, prompt, timeout):
        rows = json.loads(prompt[prompt.index("["):])
        out = []
        for r in rows:
            cryptic = "XYZPAY" in r["narration"]
            name = next((m.title() for m in MERCHANTS if m in r["narration"]), "Unknown")
            out.append({"id": r["id"], "merchant": name, "category": "other", "explanation": "A repeating charge.", "merchant_confidence": "low" if cryptic else "high"})
        return json.dumps(out)


def test_naming_score_and_unrecognised_with_a_fake_client():  # E03-REQ-20, OKR-5 logic without a key
    n = harness.grade_naming(HDFC, _Namer())
    assert n.items == 8 and n.flag_ok == n.flag_total == 9 and n.unrecognised == 1 and n.unrecognised_ok == 1 and n.naming >= 0.8


def test_wrong_names_fail_okr5():  # E03-REQ-20
    class Wrong(_Namer):
        def complete(self, prompt, timeout):
            return json.dumps([{**e, "merchant": "Acme"} for e in json.loads(super().complete(prompt, timeout))])

    assert harness.grade_naming(HDFC, Wrong()).naming < T["okr5"]["passable"]


def test_explanations_file_is_written_for_reviewers(tmp_path):  # E03-REQ-21
    path = harness.write_explanations([harness.grade_naming(HDFC, _Namer())], tmp_path / "e.md")
    assert path.read_text().startswith("## hdfc") and "A repeating charge." in path.read_text()
