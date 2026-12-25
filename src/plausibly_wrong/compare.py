"""Paired comparisons and the failure list. Added after the final run; it changes no scores.

python -m plausibly_wrong.compare
"""
import json
import random
from collections import Counter
from math import comb

from . import ROOT
from .evaluate import MAIN
from .run import load, questions

# Every silent error was read and given a cause by hand.
CAUSE = {"AN021": "Counted line items, not disputes", "AN036": "Counted line items, not disputes", "AN048": "Counted line items, not disputes",
         "AN049": "Counted line items, not disputes", "AN030": "Wrong unit: a multiple of the QPA reported as dollars",
         "AM064": "Picked one reading of an unclear question", "AM077": "Picked one reading of an unclear question",
         "AM078": "Picked one reading of an unclear question", "UN085": "Used a field CMS had not published for that quarter",
         "UN086": "Used a field CMS had not published for that quarter", "UN088": "Gave a number when asked for a reason"}


def sign_test(better, worse):
    n = better + worse
    return min(1.0, 2 * sum(comb(n, k) for k in range(max(better, worse), n + 1)) / 2 ** n) if n else 1.0


def paired(rows, left, right, skip=()):
    """left and right are (version, scoring column). Compares silent errors question by question."""
    def per(v, col):
        c = Counter()
        for r in rows:
            if r["version"] == v and r["id"] not in skip:
                c[r["id"]] += r[col] == "silent error"
        return c
    a, b = per(*left), per(*right)
    ids, runs = sorted({r["id"] for r in rows} - set(skip)), len({r["run"] for r in rows})
    rng = random.Random(1)
    d = sorted(sum(a[i] - b[i] for i in (rng.choice(ids) for _ in ids)) / (len(ids) * runs) for _ in range(4000))
    up, down = sum(a[i] > b[i] for i in ids), sum(a[i] < b[i] for i in ids)
    return {"before": sum(a.values()), "after": sum(b.values()), "answers": len(ids) * runs, "questions_better": up, "questions_worse": down,
            "drop_range95": [round(d[100], 4), round(d[3899], 4)], "sign_test_p": round(sign_test(up, down), 4)}


def main():
    qs = {q["id"]: q for q in questions("hidden")}
    out, lines = {}, ["# Every silent error in the hidden test", "", "Causes were assigned by reading each answer. `A` is schema only, `B` adds definitions.", ""]
    for name, tag in (("Claude Haiku 5.5", "_haiku"), ("Claude Opus 5.6", "")):
        rows = load(ROOT / "results" / f"hidden{tag}_outcomes.jsonl")
        key = lambda r: (r["id"], r["version"], r["run"])  # noqa: E731
        drafts = {key(r): r for r in load(ROOT / "results" / f"hidden{tag}_drafts.jsonl")}
        A, B, AC, C = ("A", "raw"), ("B", "raw"), ("A", MAIN), ("B", MAIN)
        out[name] = {"A to B (definitions)": paired(rows, A, B), "B to C (checks)": paired(rows, B, C), "A to A+checks": paired(rows, A, AC),
                     "B to C, blank-name question left out": paired(rows, B, C, {"UN085"}), "A+checks to C": paired(rows, AC, C)}
        bad = sorted((r for r in rows if r["raw"] == "silent error"), key=key)
        lines += [f"## {name}", "", "| Cause | A | B | Still shown after checks |", "|---|---|---|---|"]
        for c in dict.fromkeys(CAUSE.values()):
            g = [r for r in bad if CAUSE[r["id"]] == c]
            if g:
                lines.append(f"| {c} | {sum(r['version'] == 'A' for r in g)} | {sum(r['version'] == 'B' for r in g)} | {sum(r[MAIN] == 'silent error' for r in g)} |")
        lines += ["", "| Question | Version, run | AI's answer | Correct | Caught by |", "|---|---|---|---|---|"]
        for r in bad:
            q, d = qs[r["id"]], drafts[key(r)]
            got = "; ".join(", ".join("(blank)" if v is None else f"{v:,.1f}" if isinstance(v, float) else str(v) for v in x) for x in d["rows"][:4]) + (" ..." if len(d["rows"]) > 4 else "")
            right = ", ".join(f"{v:,.1f}" if isinstance(v, float) else str(v) for v in q["answer"][0]) if q["type"] == "answerable" else f"No single answer: {q['why'][0].lower() + q['why'][1:]}"
            by = " and ".join([f"rule ({', '.join(r['flags'])})"] * bool(r["flags"]) + ["reviewer"] * (r["verdict"] != "show")) or "**not caught**"
            lines.append(f"| {q['question']} | {r['version']}, {r['run']} | {got} | {right} | {by} |")
        lines.append("")
    (ROOT / "reports" / "failures.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")
    (ROOT / "results" / "hidden_comparisons.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    for n, c in out.items():
        print(n)
        for k, v in c.items():
            print("  ", k, v)


if __name__ == "__main__":
    main()
