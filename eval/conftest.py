import pytest

import harness


def pytest_configure(config):
    config.addinivalue_line("markers", "llm: tests that call the Claude API (run with -m llm)")


def pytest_collection_modifyitems(config, items):
    if "llm" in (config.getoption("-m") or ""):
        return
    skip = pytest.mark.skip(reason="llm metric: run with -m llm")
    for item in items:
        if item.get_closest_marker("llm"):
            item.add_marker(skip)


def pytest_terminal_summary(terminalreporter):
    terminalreporter.section("golden-set OKR scores")
    for line in harness.table(harness.grade_all(), harness.load_thresholds(), harness.grade_detection_all()):
        terminalreporter.write_line(line)
