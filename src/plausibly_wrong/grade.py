"""Run SQL safely and compare a result with the answer key."""
import datetime as dt
import math
import re
import threading
from decimal import Decimal

MAX_ROWS = 200


def rows_of(con, sql, timeout=60):
    """Rows as lists, stopping a query that runs too long."""
    cur = con.cursor()
    timer = threading.Timer(timeout, cur.interrupt)
    timer.start()
    try:
        return [list(r) for r in cur.execute(sql).fetchmany(MAX_ROWS)]
    finally:
        timer.cancel()
        cur.close()


def norm(v):
    if isinstance(v, bool) or v is None:
        return v
    if isinstance(v, (int, float, Decimal)):
        return float(v)
    if isinstance(v, (dt.date, dt.datetime)):
        return v.isoformat()
    s = re.sub(r"[^a-z0-9.]+", " ", str(v).lower()).strip()
    if re.fullmatch(r"(2025 ?q[1-4]|q[1-4] ?2025)", s):           # 2025Q4, Q4 2025
        return "2025q" + re.search(r"q([1-4])", s)[1]
    if s.startswith("in favor of "):                               # labels a person would read as the same
        return "provider" if "provider" in s else "plan"
    if s in ("provider", "provider s offer", "provider offer selected", "provider offer", "provider selected"):
        return "provider"
    if s in ("plan", "plan issuer", "plan s offer", "plan offer selected", "plan offer", "plan selected", "health plan"):
        return "plan"
    return s


def same(key, got, tol):
    a, b = norm(key), norm(got)
    if isinstance(a, float):
        if isinstance(b, str):
            try:
                b = float(b)
            except ValueError:
                return False
        if not isinstance(b, float) or math.isnan(b):
            return False
        t = abs(a) * float(tol[:-1]) / 100 if isinstance(tol, str) else tol
        return abs(a - b) <= t + 1e-9
    return a == b


def matches(key, got, tol=0, ordered=False):
    """True when some set of result columns reproduces the key. Extra columns are allowed, extra rows are not."""
    if len(key) != len(got) or not got:
        return False
    ncol = len(key[0])

    def fits(cols):
        rows = [[r[c] for c in cols] for r in got]
        if ordered:
            return all(same(k, v, tol) for kr, r in zip(key, rows) for k, v in zip(kr, r))
        left = rows[:]
        for kr in key:
            hit = next((r for r in left if all(same(k, v, tol) for k, v in zip(kr, r))), None)
            if hit is None:
                return False
            left.remove(hit)
        return True

    def pick(chosen):
        if len(chosen) == ncol:
            return fits(chosen)
        return any(pick(chosen + [c]) for c in range(len(got[0])) if c not in chosen)
    return pick([])


def matches_loosely(key, got, tol, ordered):
    """Also accept 0.838 for 83.8%, and one wide row in place of one row per group."""
    if matches(key, got, tol, ordered):
        return True
    if isinstance(tol, float) and tol >= 0.06 and all(isinstance(r[-1], float) and 0 < r[-1] <= 100 for r in key):
        scaled = [[(v * 100 if isinstance(v, (float, Decimal)) and 0 <= v <= 1 else v) for v in map(_num, r)] for r in got]
        if tol == 0.06 and matches(key, scaled, tol, ordered):
            return True
    if len(got) == 1 and len(key) > 1 and len(key[0]) == 2 and len(got[0]) >= len(key):
        return all(any(same(k[1], v, tol) for v in got[0]) for k in key)
    return False


def _num(v):
    return float(v) if isinstance(v, Decimal) else v
