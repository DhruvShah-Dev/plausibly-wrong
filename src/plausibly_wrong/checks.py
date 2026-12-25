"""Automatic rules that inspect the question, the SQL and the result. No AI, no answer key.

Each rule returns a plain-language warning. A warning sends the answer to an analyst.
"""
import re
from functools import lru_cache

import sqlglot
from sqlglot import exp

LINES = {"medical_lines", "air_lines"}
# CMS's dictionary marks these as reported once per dispute, so they repeat on every line item.
DISPUTE_NUM = {"business_days_to_close", "idr_entity_fee"}
DISPUTE_COLS = DISPUTE_NUM | {"dispute_outcome", "default_decision", "dispute_type", "plan_type", "provider_size", "idr_entity",
                              "filed_date", "provider_email_domain", "provider_name", "plan_name", "provider_npi"}
LATE = {"filed_date", "idr_entity", "initial_payment", "cost_sharing", "year_of_service"}
TOTAL_COLS = {"cms_disputes_filed": ["filed_by", "service_category"], "cms_disputes_filed_by_plan_type": ["plan_type", "service_category"],
              "cms_disputes_filed_by_state": ["service_category"], "cms_disputes_closed": ["closure_reason", "service_category"],
              "cms_program_money": ["service_category"]}
AGG = (exp.Avg, exp.Sum, exp.Median, exp.Quantile, exp.PercentileCont, exp.PercentileDisc, exp.Count, exp.CountIf)


def cols(node):
    return {c.name.lower() for c in node.find_all(exp.Column)}


def base_tables(select):
    """Real tables read directly by this SELECT (not through a subquery or CTE)."""
    src = [select.args.get("from") or select.args.get("from_")] + (select.args.get("joins") or [])
    return [s.this.name.lower() for s in src if s is not None and isinstance(s.this, exp.Table)]


class Query:
    def __init__(self, question, sql):
        self.q = question.lower()
        self.tree = sqlglot.parse_one(sql, read="duckdb")
        self.selects = list(self.tree.find_all(exp.Select))
        self.tables = {t.name.lower() for t in self.tree.find_all(exp.Table)}
        self.columns = cols(self.tree)
        self.literals = {str(x.this).lower() for x in self.tree.find_all(exp.Literal)}
        self.about_lines = "line item" in self.q
        self.quarters = set(re.findall(r"q([1-4])", self.q))
        self.line_ctes = self._line_ctes()

    def _line_ctes(self):
        """CTEs and subqueries that still hold one row per line item."""
        names, grew = set(LINES), True
        while grew:
            grew = False
            for c in list(self.tree.find_all(exp.CTE)) + list(self.tree.find_all(exp.Subquery)):
                name = c.alias.lower()
                if name and name not in names and self._keeps_lines(c.this, names):
                    names.add(name)
                    grew = True
        return names

    def _keeps_lines(self, node, names):
        if isinstance(node, exp.Union):
            if node.args.get("distinct"):
                return False
            return self._keeps_lines(node.left, names) or self._keeps_lines(node.right, names)
        if isinstance(node, exp.Subquery):
            return self._keeps_lines(node.this, names)
        if not isinstance(node, exp.Select) or node.args.get("distinct") or node.args.get("group"):
            return False
        if any(isinstance(a, AGG) for e in node.expressions for a in e.find_all(*AGG)) or node.args.get("qualify"):
            return False
        return any(s in names for s in self.sources(node))

    def sources(self, select):
        src = [select.args.get("from") or select.args.get("from_")] + (select.args.get("joins") or [])
        out = []
        for s in src:
            if s is None:
                continue
            if isinstance(s.this, exp.Table):
                out.append(s.this.name.lower())
            elif isinstance(s.this, exp.Subquery):
                out.append(s.this.alias.lower() or ("medical_lines" if self._keeps_lines(s.this.this, self.line_ctes if hasattr(self, "line_ctes") else LINES) else ""))
        return out


def row_duplication(x):
    """A dispute-level value counted, averaged or summed over line items."""
    for s in x.selects:
        if not any(t in x.line_ctes for t in x.sources(s)):
            continue
        grouped = {c.name.lower() for g in [s.args.get("group")] if g for c in g.find_all(exp.Column)}
        if "dispute_number" in grouped or s.args.get("distinct") and not any(e.find(*AGG) for e in s.expressions):
            continue
        for e in s.find_all(*AGG):
            if e.find_ancestor(exp.Select) is not s or e.find(exp.Distinct):
                continue
            used = cols(e) | (cols(e.parent) if isinstance(e.parent, exp.Filter) else set())
            if used & DISPUTE_NUM:
                return f"{sorted(used & DISPUTE_NUM)[0]} is recorded once per dispute but is aggregated over line items, so large disputes count many times."
            counts_rows = isinstance(e, (exp.Count, exp.CountIf)) or used & DISPUTE_COLS
            if counts_rows and not x.about_lines and re.search(r"dispute|determination|decision|case", x.q) and not used & {"line_item_number"}:
                return "The question is about disputes, but the SQL counts line items. A batched dispute is counted once per line item."
    return None


def bad_join(x):
    """A join that repeats rows because neither side has one row per key."""
    for s in x.selects:
        src = x.sources(s)
        raw = [t for t in src if t in x.line_ctes or t == "offer_lines"]
        if len(raw) > 1 and s.args.get("joins"):
            return "Two line-item tables are joined directly, which repeats rows."
        if "offer_lines" in src and len(src) > 1:
            return "offer_lines has no dispute number, provider or plan, so it cannot be joined to other tables."
    return None


def wrong_table(x):
    """Dispute questions answered from the dollar file, which cannot identify a dispute."""
    if "offer_lines" in x.tables and not x.about_lines and re.search(r"dispute|determination|decision", x.q):
        return "The question is about disputes, but offer_lines has one row per line item and no dispute number."
    return None


def extra_filter(x):
    """Rows dropped for a reason the question did not give."""
    if "qpa_status" in x.columns and not re.search(r"qpa|suppress", x.q):
        return "The SQL drops rows by QPA status, which the question did not ask for."
    return None


def missing_filter(x):
    """A period or service named in the question but absent from the SQL."""
    sql = " ".join(x.literals)
    for n in x.quarters:
        months = {"1": "-01-01", "2": "-04-01", "3": "-07-01", "4": "-10-01"}[n]
        if not re.search(rf"q{n}|{months}", sql) and not re.search(r"q1 .*to q4|each quarter", x.q) and "by the end" not in x.q:
            return f"The question asks about Q{n}, but the SQL does not filter to it."
    air, med = "air_lines" in x.tables, "medical_lines" in x.tables
    if (air or med) and "offer_lines" not in x.tables:
        if "all services" in x.q and not (air and med):
            return "The question covers all services, but the SQL reads only one of the two service tables."
        if "air ambulance" in x.q and not air:
            return "The question is about air ambulance, but the SQL does not read that table."
        if re.search(r"emergency (and|or) non-emergency", x.q) and air and "air" not in x.q:
            return "The question is about emergency and non-emergency services, but the SQL includes air ambulance."
    return None


def no_period(x):
    """The definitions say to ask when the period is left open."""
    if not re.search(r"20\d\d|\bq[1-4]\b|quarter|year|month", x.q):
        return "The question does not say which period it means, and the SQL picked one."
    return None


def total_rows(x):
    """Published Total rows added to the parts they already include."""
    for s in x.selects:
        for t in base_tables(s):
            if t not in TOTAL_COLS or not s.find(exp.Sum):
                continue
            grouped = s.args.get("group").sql().lower() if s.args.get("group") else ""
            used = cols(s.args["where"]) if s.args.get("where") else set()
            for f in s.find_all(exp.Filter, exp.If):
                used |= cols(f)
            for c in TOTAL_COLS[t]:
                if c not in used and c not in grouped:
                    return f"The SQL adds up {t} without handling its Total rows in {c}, so amounts are counted twice."
    return None


def wrong_quarter(x):
    """Filed and closed are different quarters."""
    filed = bool(re.search(r"\b(filed|initiated|submitted|started|opened)\b", x.q))
    decided = bool(re.search(r"payment determination|closed|decided|determinations", x.q))
    uses_filed = bool(x.columns & {"filed_quarter", "filed_date"})
    if filed and not decided and not uses_filed:
        return "The question asks when disputes were filed, but the SQL uses the quarter they were closed."
    if decided and not filed and uses_filed and "closed_quarter" not in x.columns:
        return "The question asks when disputes were closed, but the SQL uses the date they were filed."
    return None


def not_published(x):
    """Fields that CMS publishes only from Q3."""
    late = x.columns & LATE
    if late and not x.columns & {"filed_quarter"} and (x.quarters & {"1", "2"}):
        return f"{sorted(late)[0]} is not published for Q1 or Q2 2025."
    return None


def bad_percentage(x, rows):
    """A share outside 0 to 100, or one that mixes disputes with line items."""
    if not re.search(r"what (percentage|share|percent)", x.q) or "relative to" in x.q or "grow" in x.q:
        return None
    numeric = [c for c in zip(*rows) if all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in c)]
    if numeric and not any(all(0 <= v <= 100 for v in c) for c in numeric):
        return "A percentage falls outside 0 to 100."
    for d in x.tree.find_all(exp.Div):
        a, b = d.left, d.right
        ca, cb = list(a.find_all(exp.Count)), list(b.find_all(exp.Count))
        if ca and cb and bool(a.find(exp.Distinct)) != bool(b.find(exp.Distinct)):
            return "The top of the percentage counts disputes and the bottom counts line items, or the reverse."
    if "offer was selected" in x.q or "actually selected" in x.q:
        if "offer_selected" in x.columns and "n/a" not in x.literals and len([v for v in x.literals if v.startswith("in favor")]) < 2:
            return "Line items with no selection are left in the denominator."
    return None


@lru_cache
def cms_limits():
    """Official dispute counts. No count of disputes for a quarter can be larger than these."""
    from .analyst import connect
    con = connect().cursor()        # a cursor of its own: reviews run in parallel
    f = con.execute("select filed_quarter, disputes from cms_disputes_filed where filed_by='Total' and service_category='Total'").fetchall()
    c = con.execute("select closed_quarter, disputes from control.table12 where measure like 'Total%' and service_category='Total'").fetchall()
    return dict(f), dict(c)


def does_not_reconcile(x, rows):
    """A count of disputes larger than the official CMS total for the same period."""
    if not re.search(r"how many .*(disputes|payment determinations)", x.q) or x.about_lines or len(rows) != 1:
        return None
    if re.search(r"for every|per dispute|business days", x.q):
        return None
    v = next((v for v in rows[0] if isinstance(v, (int, float)) and not isinstance(v, bool)), None)
    filed, decided = cms_limits()
    base = decided if re.search(r"payment determination|default", x.q) and "filed in" not in x.q else filed
    quarters = [f"2025Q{n}" for n in x.quarters] or list(base)
    limit = sum(base[q] for q in quarters)
    if v is not None and v > limit * 1.001:
        return f"The count ({v:,.0f}) is larger than the official CMS total for the period ({limit:,.0f})."
    return None


RULES = {"row duplication": row_duplication, "bad join": bad_join, "wrong table": wrong_table,
         "missing filter": missing_filter, "extra filter": extra_filter, "Total rows": total_rows, "filed or closed": wrong_quarter, "no period": no_period, "not published": not_published}
RESULT_RULES = {"percentage": bad_percentage, "does not reconcile": does_not_reconcile}


def run_checks(question, sql, rows):
    """List of {rule, warning}. An empty list means nothing was found, not that the answer is right."""
    try:
        x = Query(question, sql)
    except sqlglot.errors.SqlglotError as e:
        return [{"rule": "unreadable SQL", "warning": f"The SQL could not be inspected: {str(e)[:120]}"}]
    found = [(n, f(x)) for n, f in RULES.items()] + [(n, f(x, rows)) for n, f in RESULT_RULES.items()]
    return [{"rule": n, "warning": w} for n, w in found if w]
