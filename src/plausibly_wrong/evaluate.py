"""Score every version and write results/{split}_summary.json. python -m plausibly_wrong.evaluate hidden"""
import json
import random
import sys
from collections import Counter

from . import ROOT
from .analyst import MODEL
from .checks import run_checks
from .run import load, questions
from .score import outcome

SYSTEMS = ["A", "B", "C", "A+checks"]
POLICIES = {"rules only": lambda f, v: "analyst" if f else "show", "reviewer only": lambda f, v: v,
            "rules and reviewer": lambda f, v: "analyst" if f else v}
MAIN = "rules and reviewer"


def boot(ids, stat, n=4000, seed=1):
    """95% range by resampling whole questions, because the three runs of one question are not independent."""
    rng, ids = random.Random(seed), sorted(ids)
    v = sorted(x for x in (stat([rng.choice(ids) for _ in ids]) for _ in range(n)) if x is not None)
    return [round(v[int(len(v) * p)], 4) for p in (0.025, 0.975)] if v else None


def ratio(a, b):
    return a / b if b else None


def evaluate(split, model=MODEL):
    tag = "" if model == MODEL else "_" + model.split("-")[1]
    qs = {q["id"]: q for q in questions(split)}
    drafts = [r for r in load(ROOT / "results" / f"{split}{tag}_drafts.jsonl") if r["id"] in qs]
    revs = {(r["id"], r["version"], r["run"]): r for r in load(ROOT / "results" / f"{split}{tag}_reviews.jsonl")}
    rows = []
    for r in drafts:
        q, rv = qs[r["id"]], revs.get((r["id"], r["version"], r["run"]))
        raw = outcome(q, r)
        rec = {"id": r["id"], "type": q["type"], "level": q["level"], "run": r["run"], "version": r["version"], "raw": raw,
               "usd": r["usd"], "seconds": r["seconds"], "review_usd": rv["review_usd"] if rv else 0,
               "review_seconds": rv["review_seconds"] if rv else 0, "reviewed": bool(rv)}
        flags = [f["rule"] for f in run_checks(q["question"], r["sql"], r["rows"])] if raw in ("correct", "silent error") else []
        rec["flags"], rec["verdict"] = flags, rv["verdict"] if rv else None
        for name, rule in POLICIES.items():
            rec[name] = outcome(q, r, rule(flags, rv["verdict"] if rv else "show"))
        rows.append(rec)
    todo = sum(r["raw"] in ("correct", "silent error") and not r["reviewed"] for r in rows)
    if todo:
        sys.exit(f"{todo} answers have no review yet. Run: python -m plausibly_wrong.review {split} {model}")

    def metrics(sub, key):
        """Rates over all answers, with ranges."""
        by = {}
        for r in sub:
            by.setdefault(r["id"], []).append(r)

        def rate(test, pool=lambda r: True):
            def stat(ids):
                x = [r for i in ids for r in by[i] if pool(r)]
                return ratio(sum(map(test, x)), len(x))
            v = stat(list(by))
            return {"value": v, "n": sum(pool(r) for r in sub), "k": sum(test(r) for r in sub if pool(r)), "range95": boot(by, stat) if v is not None else None}
        ans = lambda r: r["type"] == "answerable"  # noqa: E731
        return {"answers": len(sub), "silent_error_rate": rate(lambda r: r[key] == "silent error"),
                "accuracy_answerable": rate(lambda r: r[key] == "correct", ans),
                "held_answerable": rate(lambda r: r[key] == "held", ans),
                "visible_failures": sum(r[key] == "visible failure" for r in sub)}

    out = {"model": model, "split": split, "questions": len(qs), "runs": len({r["run"] for r in rows}), "systems": {}, "checks": {}}
    for s in SYSTEMS:
        v = "A" if s.startswith("A") else "B"
        sub, checked = [r for r in rows if r["version"] == v], s in ("C", "A+checks")
        if not sub:
            continue
        m = metrics(sub, MAIN if checked else "raw")
        sec = sorted(r["seconds"] + (r["review_seconds"] if checked else 0) for r in sub)
        m["median_seconds"] = round(sec[len(sec) // 2], 1)
        m["usd_per_question"] = round(sum(r["usd"] + (r["review_usd"] if checked else 0) for r in sub) / len(sub), 5)
        m["by_type"] = {t: dict(Counter(r[MAIN if checked else "raw"] for r in sub if r["type"] == t)) for t in ("answerable", "ambiguous", "unanswerable")}
        out["systems"][s] = m
    for v in "AB":
        sub = [r for r in rows if r["version"] == v]
        out["checks"][v] = {}
        for name in POLICIES:
            wrong, right = [r for r in sub if r["raw"] == "silent error"], [r for r in sub if r["raw"] == "correct"]
            m = metrics(sub, name)["silent_error_rate"]
            out["checks"][v][name] = {"wrong": len(wrong), "caught": sum(r[name] == "held" for r in wrong), "correct": len(right),
                                      "false_alarms": sum(r[name] == "held" for r in right), "silent_error_rate": m["value"]}
    out["rule_hits"] = {v: {k: dict(Counter(f for r in rows if r["version"] == v and r["raw"] == k for f in r["flags"])) for k in ("silent error", "correct")} for v in "AB"}
    out["same_outcome_every_run"] = {v: ratio(sum(len({r["raw"] for r in rows if r["id"] == i and r["version"] == v}) == 1 for i in qs), len(qs)) for v in "AB"}
    dest = ROOT / "results" / f"{split}{tag}"
    dest.with_name(dest.name + "_summary.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    dest.with_name(dest.name + "_outcomes.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8", newline="\n")
    return out


def show(o):
    print(f"\n{o['model']} on {o['split']}: {o['questions']} questions x {o['runs']} runs")
    for s, m in o["systems"].items():
        e, a = m["silent_error_rate"], m["accuracy_answerable"]
        print(f"  {s:9} silent {e['k']}/{e['n']} = {e['value']:.1%} {e['range95']}  accuracy {a['k']}/{a['n']} = {a['value']:.1%}  held {m['held_answerable']['k']}  visible {m['visible_failures']}  {m['median_seconds']} s  ${m['usd_per_question']}  {m['by_type']}")
    for v, c in o["checks"].items():
        for name, x in c.items():
            print(f"  on {v}: {name:19} caught {x['caught']}/{x['wrong']}  false alarms {x['false_alarms']}/{x['correct']}")
    print("  rules", o["rule_hits"])


if __name__ == "__main__":
    for m in sys.argv[2:] or ["claude-haiku-5-5", MODEL]:
        show(evaluate(sys.argv[1], m))
