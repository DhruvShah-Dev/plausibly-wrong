"""Step 1: 20 development questions on version A. Go on only if clear failures appear."""
from . import ROOT
from .run import load, main, questions
from .score import outcome


def pick():
    qs = questions("dev")
    take = lambda t, k: [q for q in qs if q["type"] == t][::len([q for q in qs if q["type"] == t]) // k][:k]  # noqa: E731
    return take("answerable", 12) + take("ambiguous", 4) + take("unanswerable", 4)


if __name__ == "__main__":
    qs = {q["id"]: q for q in pick()}
    assert len(qs) == 20
    main("dev", "A", 1, budget_s=95, only=set(qs))
    n = {}
    for r in load(ROOT / "results" / "dev_drafts.jsonl"):
        if r["id"] in qs and r["version"] == "A" and r["run"] == 1:
            q = qs[r["id"]]
            o = outcome(q, r)
            n[o] = n.get(o, 0) + 1
            print(f"{o:22} {r['id']} {q['question'][:88]} | got {str(r['rows'])[:70]} | key {str(q.get('answer', q.get('why')))[:60]}")
    print(n)
