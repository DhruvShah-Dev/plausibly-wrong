"""Solve every answerable question twice (SQL and pandas), stop on any disagreement, split 40/60, and lock the hidden set."""
import hashlib
import json
import random
import runpy
import sys
import time
from functools import lru_cache

import duckdb
import pandas as pd

from . import DB, ROOT
from .grade import matches, rows_of

QDIR = ROOT / "questions"
con = duckdb.connect(str(DB), read_only=True)


@lru_cache(maxsize=60)
def column(table, col, quarter):
    s = con.execute(f"select {col} from {table} where closed_quarter=? order by rowid", [quarter]).df()[col]
    return s.astype("category") if s.dtype == object and s.nunique() < 50000 else s


def frame(table, cols, quarter):
    return pd.DataFrame({c: column(table, c, quarter) for c in cols})


def med(*cols, q):
    return frame("medical_lines", cols, q)


def air(*cols, q):
    return frame("air_lines", cols, q)


def offers(*cols, q):
    return frame("offer_lines", cols, q)


def disputes(*cols, q):
    x = [f(*cols, q=q).drop_duplicates("dispute_number") for f in (med, air)]
    return pd.concat([d.astype({c: object for c in d if isinstance(d[c].dtype, pd.CategoricalDtype)}) for d in x], ignore_index=True)


def cms(table):
    return con.execute(f"from {table}").df()


def solve_pandas(code, pwin):
    env = {"med": med, "air": air, "offers": offers, "disputes": disputes, "cms": cms, "pd": pd, "PWIN": pwin}
    exec(code, env)     # code comes from our own bank.py
    out = env["out"]
    return out if isinstance(out, list) else [[out]]


def clean(v):
    v = v.item() if hasattr(v, "item") else v
    return round(v, 6) if isinstance(v, float) else v


def main():
    bank = runpy.run_path(str(QDIR / "bank.py"))
    items, bad = [], 0
    for i, a in enumerate(bank["A"], 1):
        t = time.time()
        s = [[clean(v) for v in r] for r in rows_of(con, a["sql"])]
        p = [[clean(v) for v in r] for r in solve_pandas(a["py"], bank["PWIN"])]
        ok = matches(s, p, a["tol"], a["ordered"])
        bad += not ok
        print("ok " if ok else "BAD", i, a["question"][:70], "| sql", s[:5], "" if ok else f"| pandas {p[:5]}", round(time.time() - t, 1), flush=True)
        # Dropping the few rows CMS marks N/R is harmless, so large counts from the line files may differ by 0.02%.
        tol = "0.02%" if a["tol"] == 0 and len(s) == 1 and isinstance(s[0][0], int) and s[0][0] > 10000 and "_lines" in a["sql"] else a["tol"]
        items.append({**a, "tol": tol, "type": "answerable", "answer": s})
    if bad:
        sys.exit(f"{bad} questions where SQL and pandas disagree")
    items += [dict(type="ambiguous", level="-", traps=["ambiguous"], question=x, why=w) for x, w in bank["AMBIGUOUS"]]
    items += [dict(type="unanswerable", level="-", traps=["unsupported"], question=x, why=w) for x, w in bank["UNANSWERABLE"]]
    counts = [sum(x["type"] == t for x in items) for t in ("answerable", "ambiguous", "unanswerable")]
    assert counts == [60, 20, 20], counts

    # 40% of each type and level goes to development, the rest is hidden.
    rng, dev = random.Random(2025), set()
    for t, level, k in [("answerable", "simple", 8), ("answerable", "medium", 10), ("answerable", "hard", 6),
                        ("ambiguous", "-", 8), ("unanswerable", "-", 8)]:
        dev |= set(rng.sample([i for i, x in enumerate(items) if x["type"] == t and x["level"] == level], k))
    assert len(dev) == 40
    for name, keep in (("dev", True), ("hidden", False)):
        rows = [{"id": f"{x['type'][:2].upper()}{i + 1:03d}", **x} for i, x in enumerate(items) if (i in dev) == keep]
        blob = json.dumps(rows, indent=1, ensure_ascii=False) + "\n"
        (QDIR / f"{name}.json").write_bytes(blob.encode("utf-8"))
        print(name, len(rows), hashlib.sha256(blob.encode("utf-8")).hexdigest())


if __name__ == "__main__":
    main()
