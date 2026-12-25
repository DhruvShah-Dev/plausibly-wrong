"""Decide whether each drafted answer may be shown.

Version C is these checks on version B's own drafts, so any difference between B and C comes from the checks and not
from luck in the drafting. The same checks also run on version A's drafts (called A+checks), where more mistakes exist.
"""
import sys

from . import ROOT
from .analyst import MODEL, ask, obj, schema_text
from .checks import run_checks
from .run import load, pool, questions
from .score import empty

REVIEW = obj(verdict={"type": "string", "enum": ["show", "clarify", "analyst"]}, reason={"type": "string"})


def review(question, rec, model=MODEL):
    """Rules first, then one AI review that sees the rule warnings."""
    flags = run_checks(question, rec["sql"], rec["rows"])
    system = (ROOT / "prompts" / "reviewer.md").read_text(encoding="utf-8") + schema_text() + "\n\n" + \
             (ROOT / "questions" / "definitions.md").read_text(encoding="utf-8")
    warn = "\n".join("- " + f["warning"] for f in flags) or "None"
    out, use = ask(system, f"Question: {question}\n\nSQL:\n{rec['sql']}\n\nResult (first rows): {rec['rows'][:20]}\n\nRule warnings:\n{warn}", REVIEW, model)
    return {"flags": flags, **out, "review_usd": use["usd"], "review_seconds": use["seconds"]}


def main(split, model=MODEL, budget_s=None):
    tag = "" if model == MODEL else "_" + model.split("-")[1]
    qs = {q["id"]: q["question"] for q in questions(split)}
    path = ROOT / "results" / f"{split}{tag}_reviews.jsonl"
    done = {(r["id"], r["version"], r["run"]) for r in load(path)}
    jobs = [r for r in load(ROOT / "results" / f"{split}{tag}_drafts.jsonl")
            if r["action"] == "answer" and not r["error"] and not empty(r["rows"]) and (r["id"], r["version"], r["run"]) not in done]
    schema_text()
    pool(jobs, lambda r: {"id": r["id"], "version": r["version"], "run": r["run"], **review(qs[r["id"]], r, model)}, path, budget_s)


if __name__ == "__main__":
    main(*sys.argv[1:3])
