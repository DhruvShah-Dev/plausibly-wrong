"""Build docs/index.html from the result files. Every number on the page is read from them."""
import html
import json

from . import ROOT

NAMES = {"A": "A: schema only", "B": "B: schema + definitions", "C": "C: B with checks", "A+checks": "A with checks"}
ORDER = ["A", "A+checks", "B", "C"]
KINDS = [("correct", "Right answer shown", "ok"), ("held", "No number shown", "held"), ("silent error", "Wrong number shown", "bad")]


def pct(x, d=1):
    return f"{100 * x:.{d}f}%"


def total(m, kind):
    """A query that failed or came back empty also shows no number."""
    kinds = ("held", "visible failure") if kind == "held" else (kind,)
    return sum(t.get(k, 0) for t in m["by_type"].values() for k in kinds)


def spread(e, questions=60):
    """Resampling cannot show doubt when nothing went wrong, so use the rule of three: 3 divided by the number of questions."""
    return f"0% to about {300 / questions:.0f}%" if e["k"] == 0 else "{:.1%} to {:.1%}".format(*e["range95"])


def bars(s):
    out = []
    for v in ORDER:
        m = s["systems"][v]
        n = m["answers"]
        segs = "".join(f'<i class="{c}" style="width:{100 * total(m, k) / n:.3f}%" tabindex="0" data-tip="{NAMES[v]}: {label.lower()}, {total(m, k)} of {n} ({pct(total(m, k) / n)})"></i>'
                       for k, label, c in KINDS if total(m, k))
        e = m["silent_error_rate"]
        out.append(f'<div class="row"><span>{NAMES[v]}</span><div class="bar">{segs}</div><b>{pct(e["value"])}</b></div>')
    return "".join(out)


def table(s):
    rows = "".join(
        f"<tr><td class=name>{NAMES[v]}</td><td>{m['silent_error_rate']['k']} of {m['silent_error_rate']['n']}</td>"
        f"<td>{spread(m['silent_error_rate'])}</td>"
        f"<td>{m['accuracy_answerable']['k']} of {m['accuracy_answerable']['n']}</td><td>{m['median_seconds']}</td><td>${1000 * m['usd_per_question']:.2f}</td></tr>"
        for v, m in ((v, s["systems"][v]) for v in ORDER))
    return f"<div class=scroll><table><thead><tr><th>Version</th><th>Wrong numbers shown</th><th>95% range</th><th>Answerable questions right</th><th>Median seconds</th><th>Cost per 1,000 questions</th></tr></thead><tbody>{rows}</tbody></table></div>"


def main():
    load = lambda t: json.loads((ROOT / "results" / f"hidden{t}_summary.json").read_text(encoding="utf-8"))  # noqa: E731
    text = json.loads((ROOT / "docs" / "page_text.json").read_text(encoding="utf-8"))
    small, large = load("_haiku"), load("")
    ex = "".join(f"<tr><td>{html.escape(a)}</td><td>{html.escape(b)}</td><td>{html.escape(c)}</td><td>{html.escape(d)}</td></tr>" for a, b, c, d in text["examples"])
    page = (ROOT / "docs" / "template.html").read_text(encoding="utf-8")
    for k, v in {"TITLE": html.escape(text["title"]), "LEAD": html.escape(text["lead"]), "BARS_SMALL": bars(small), "BARS_LARGE": bars(large),
                 "TABLE_SMALL": table(small), "TABLE_LARGE": table(large), "EXAMPLES": ex,
                 "FINDINGS": "".join(f"<div><h3>{html.escape(h)}</h3><p>{html.escape(p)}</p></div>" for h, p in text["findings"]),
                 "LIMITS": "".join(f"<li>{html.escape(x)}</li>" for x in text["limits"])}.items():
        page = page.replace("{{" + k + "}}", v)
    assert "{{" not in page
    (ROOT / "docs" / "index.html").write_text(page, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
