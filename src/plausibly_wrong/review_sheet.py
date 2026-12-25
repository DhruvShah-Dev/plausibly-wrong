"""Write a random sample of the answer key for a second person to check. python -m plausibly_wrong.review_sheet"""
import random

from . import ROOT
from .run import questions


def main(n=15):
    qs = [q for s in ("dev", "hidden") for q in questions(s) if q["type"] == "answerable"]
    out = ["# Answer key review", "", "**Status: not yet reviewed.** This needs someone other than the author who can read SQL.", "",
           f"A random {n} of the 60 answerable questions. For each: read the question first and decide what it means, then check that the SQL",
           "measures that. Mark it, and note any other reasonable reading.", "", "Reviewer: ____________  Date: ____________", ""]
    for q in sorted(random.Random(7).sample(qs, n), key=lambda q: q["id"]):
        shown = "; ".join(", ".join(str(v) for v in r) for r in q["answer"])
        out += [f"## {q['id']}", "", q["question"], "", f"Answer: **{shown}**", "", "```sql", q["sql"].strip(), "```", "",
                "- [ ] Right  - [ ] Wrong  - [ ] Question has another reasonable reading", "- Notes:", ""]
    (ROOT / "reports" / "answer_key_review.md").write_text("\n".join(out), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
