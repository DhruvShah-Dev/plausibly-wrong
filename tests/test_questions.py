"""The question set must match its published fingerprint and design."""
import hashlib
import json

import pytest

from plausibly_wrong import DB, ROOT

SETS = {n: (ROOT / "questions" / f"{n}.json") for n in ("dev", "hidden")}


@pytest.mark.parametrize("name", SETS)
def test_fingerprint(name):
    raw = SETS[name].read_bytes().replace(b"\r\n", b"\n")
    assert f"{name} {len(json.loads(raw))} {hashlib.sha256(raw).hexdigest()}" in (ROOT / "questions" / "LOCK.txt").read_text()


def test_design():
    q = [x for p in SETS.values() for x in json.loads(p.read_text(encoding="utf-8"))]
    assert len(q) == 100 == len({x["question"] for x in q})
    assert [sum(x["type"] == t for x in q) for t in ("answerable", "ambiguous", "unanswerable")] == [60, 20, 20]
    assert all(x["answer"] and x["sql"] and x["py"] for x in q if x["type"] == "answerable")


@pytest.mark.skipif(not DB.exists(), reason="needs the CMS data")
def test_matches_cms_table_12():
    """Wins, losses, splits and defaults must equal CMS's own table; totals may differ by the few disputes CMS leaves out."""
    from plausibly_wrong.analyst import connect
    con = connect().cursor()
    for table, svc in (("medical_lines", "Emergency and non-emergency"), ("air_lines", "Air ambulance")):
        ours = con.execute(f"""select closed_quarter, count(distinct dispute_number),
            count(distinct dispute_number) filter(dispute_outcome like '%Provider%'), count(distinct dispute_number) filter(dispute_outcome like '%Plan%'),
            count(distinct dispute_number) filter(dispute_outcome like 'Split%'), count(distinct dispute_number) filter(default_decision='Yes')
            from {table} group by 1""").fetchall()
        for q, total, *parts in ours:
            cms = dict(con.execute("select measure, disputes from control.table12 where closed_quarter=? and service_category=?", [q, svc]).fetchall())
            find = lambda s: next(v for k, v in cms.items() if s in k)  # noqa: E731
            assert abs(total - find("Total Payment")) <= 6
            assert parts == [find("Air Ambulance Provider is the Prevailing"), find("Health Plan or Issuer is the Prevailing"), find("Split"), find("Only One Party")]


@pytest.mark.skipif(not DB.exists(), reason="needs the CMS data")
@pytest.mark.parametrize("sql", ["drop table air_lines", "select 1; select 2", "select * from read_csv('x.csv')", "select * from control.table12"])
def test_only_safe_sql_runs(sql):
    from plausibly_wrong.analyst import run_sql
    with pytest.raises(Exception):
        run_sql(sql)
