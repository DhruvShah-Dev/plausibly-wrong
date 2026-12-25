"""Demo: see what a manager would be shown by each version. Works from saved results, so it needs no data and no AI."""
import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT / "src"))
from plausibly_wrong import DB  # noqa: E402
from plausibly_wrong.page import spread  # noqa: E402
from plausibly_wrong.score import outcome  # noqa: E402

MODELS = {"Claude Haiku 5.5 (small)": "_haiku", "Claude Opus 5.6 (large)": ""}
VERSIONS = {"A": "Table schema only", "B": "Schema + metric definitions"}
st.set_page_config(page_title="Plausibly Wrong", layout="wide")


@st.cache_data
def load(tag):
    read = lambda n: [json.loads(x) for x in (ROOT / "results" / n).read_text(encoding="utf-8").splitlines()]  # noqa: E731
    key = lambda r: (r["id"], r["version"], r["run"])  # noqa: E731
    return ({key(r): r for r in read(f"hidden{tag}_drafts.jsonl")}, {key(r): r for r in read(f"hidden{tag}_reviews.jsonl")},
            {q["id"]: q for q in json.loads((ROOT / "questions" / "hidden.json").read_text(encoding="utf-8"))},
            json.loads((ROOT / "results" / f"hidden{tag}_summary.json").read_text(encoding="utf-8")))


def table(rows):
    df = pd.DataFrame(rows)
    df.columns = [f"Result {i + 1}" for i in range(df.shape[1])]
    return df


def decide(q, d, rv):
    """What the rules and reviewer did with a drafted number."""
    if d["action"] == "clarify":
        return "Asks a question back", d["message"], []
    if d["action"] == "unsupported":
        return "Says the data cannot answer", d["message"], []
    if d["error"] or not rv:
        return "No answer", "The query failed or came back empty.", []
    flags = rv["flags"]
    if flags:
        return "Sent to an analyst", flags[0]["warning"], flags
    if rv["verdict"] != "show":
        return {"clarify": "Asks a question back", "analyst": "Sent to an analyst"}[rv["verdict"]], rv["reason"], []
    return "Shown", "Both checks passed.", []


st.title("Plausibly Wrong")
st.write("Can automated checks catch an AI analyst's convincing mistakes before a person acts on them?")
tab_demo, tab_results, tab_live = st.tabs(["See the answers", "Results", "Ask your own"])

with tab_demo:
    c1, c2, c3 = st.columns(3)
    drafts, reviews, qs, summary = load(MODELS[c1.selectbox("AI model", list(MODELS))])
    version = c2.selectbox("What the AI was given", list(VERSIONS), format_func=lambda v: f"{v}: {VERSIONS[v]}")
    run = c3.selectbox("Run", [1, 2, 3])
    keys = [i for i in qs if (i, version, run) in drafts]
    res = {i: outcome(qs[i], drafts[(i, version, run)]) for i in keys}
    only = st.checkbox("Only questions where the unchecked answer was wrong", value=any(v == "silent error" for v in res.values()))
    keys = [i for i in keys if not only or res[i] == "silent error"]
    if not keys:
        st.info("No wrong answers for this choice.")
    else:
        i = st.selectbox("Question", keys, format_func=lambda k: qs[k]["question"])
        q, d = qs[i], drafts[(i, version, run)]
        left, right = st.columns(2)
        with left:
            st.subheader("Without checks")
            if d["action"] == "answer" and d["rows"]:
                st.dataframe(table(d["rows"]), hide_index=True)
            st.write(d["message"])
        with right:
            st.subheader("With checks")
            head, why, _ = decide(q, d, reviews.get((i, version, run)))
            st.markdown(f"**{head}**")
            st.write(why)
        st.divider()
        if q["type"] == "answerable":
            st.write("**Correct answer** (solved in SQL and again in pandas)")
            st.dataframe(table(q["answer"]), hide_index=True)
        else:
            st.write(f"**This question is {q['type']}.** {q['why']}.")
        if d["sql"]:
            with st.expander("SQL the AI wrote"):
                st.code(d["sql"], language="sql")

with tab_results:
    for name, tag in MODELS.items():
        s = load(tag)[3]
        st.subheader(name)
        st.dataframe(pd.DataFrame([{
            "Version": v, "Silent errors": f"{m['silent_error_rate']['k']} of {m['silent_error_rate']['n']} ({m['silent_error_rate']['value']:.1%})",
            "95% range": spread(m["silent_error_rate"]),
            "Right answers shown (answerable)": f"{m['accuracy_answerable']['value']:.0%}",
            "Median seconds": m["median_seconds"], "Cost per question": f"${m['usd_per_question']:.4f}"} for v, m in s["systems"].items()]), hide_index=True)
    st.caption("60 hidden questions, three runs each. C is the checks applied to B. A+checks is the checks applied to A. Cost is at API list price.")

with tab_live:
    st.write("This sends your question to Claude through Claude Code on this computer, then runs the SQL on the local copy of the CMS data.")
    if not DB.exists():
        st.info("The CMS data is not on this computer. The README explains how to load it.")
    else:
        text = st.text_input("Question about the 2025 dispute data", max_chars=300)
        if st.button("Ask", disabled=not text):
            from plausibly_wrong.analyst import draft
            from plausibly_wrong.review import review
            try:
                with st.spinner("Writing SQL and checking it"):
                    d = draft(text, "B", "claude-haiku-5-5")
                    ok = d["action"] == "answer" and d["rows"] and not d["error"]
                    rv = review(text, d, "claude-haiku-5-5") if ok else None
                head, why, _ = decide(None, d, rv)
                st.markdown(f"**{head}**")
                st.write(d["message"] if head == "Shown" else why)
                if head == "Shown":
                    st.dataframe(table(d["rows"]), hide_index=True)
                if d["sql"]:
                    with st.expander("SQL the AI wrote"):
                        st.code(d["sql"], language="sql")
            except Exception as e:  # noqa: BLE001
                st.error(f"That did not work: {e}")
