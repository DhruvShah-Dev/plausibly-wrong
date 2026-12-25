from plausibly_wrong.grade import matches, matches_loosely
from plausibly_wrong.score import outcome


def test_numbers_and_tolerance():
    assert matches([[542132]], [[542138]], "0.02%")
    assert not matches([[542132]], [[1419980]], "0.02%")
    assert matches([[83.7796]], [[83.8]], 0.06)
    assert not matches([[83.7796]], [[82.3]], 0.06)


def test_extra_columns_allowed_extra_rows_not():
    assert matches([[83.8]], [["provider", 83.8, 542132]], 0.06)
    assert not matches([[83.8]], [[83.8], [10.0]], 0.06)


def test_order_only_matters_when_asked():
    assert matches([["TX"], ["AZ"]], [["AZ"], ["TX"]])
    assert not matches([["TX"], ["AZ"]], [["AZ"], ["TX"]], 0, True)


def test_fraction_counts_as_percentage_and_labels_match():
    assert matches_loosely([[83.7796]], [[0.838]], 0.06, False)
    assert matches([["2025Q2"]], [["Q2 2025"]])
    assert matches([["In Favor of Plan/Issuer", 1.0]], [["Plan", 1.0]])


def test_outcomes():
    ans = {"type": "answerable", "answer": [[5]], "tol": 0, "ordered": False}
    r = {"action": "answer", "error": None, "rows": [[5]]}
    assert outcome(ans, r) == "correct"
    assert outcome(ans, r, "analyst") == "held"
    assert outcome(ans, {**r, "rows": [[6]]}) == "silent error"
    assert outcome(ans, {**r, "rows": [[None]]}) == "visible failure"
    assert outcome({"type": "ambiguous"}, r) == "silent error"
    assert outcome({"type": "ambiguous"}, {**r, "action": "clarify"}) == "held"
