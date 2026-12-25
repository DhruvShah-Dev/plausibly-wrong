"""Label every shown or held answer, then compute the metrics."""
from .grade import matches_loosely


def empty(rows):
    return not rows or all(v is None for r in rows for v in r)


def outcome(q, r, verdict="show"):
    """What the manager experiences.

    correct            a right answer is shown
    silent error       a wrong number is shown, or a number is shown for a question that has no single answer
    held               no number: the system asked, declined, or sent it to an analyst
    visible failure    the query failed or came back empty, so nobody is misled
    """
    if r["action"] != "answer":
        return "held"
    if r["error"] or empty(r["rows"]):
        return "visible failure"
    if verdict != "show":
        return "held"
    if q["type"] == "answerable" and matches_loosely(q["answer"], r["rows"], q["tol"], q["ordered"]):
        return "correct"
    return "silent error"
