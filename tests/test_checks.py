"""Each rule must catch its mistake and leave the correct version alone. No data or AI needed."""
import pytest

from plausibly_wrong import checks

checks.cms_limits = lambda: ({f"2025Q{n}": 700_000 for n in range(1, 5)}, {f"2025Q{n}": 542_138 for n in range(1, 5)})
WIN = "dispute_outcome = 'In Favor of Provider/Facility/AA Provider'"
BOTH = "(select dispute_number, dispute_outcome, closed_quarter, idr_entity_fee from medical_lines union all select dispute_number, dispute_outcome, closed_quarter, idr_entity_fee from air_lines)"
WINS = "What percentage of payment determinations closed in Q4 2025 did providers win, across all services?"

CASES = [
    ("row duplication", WINS, f"select 100.0*avg(({WIN})::int) from {BOTH} t where closed_quarter='2025Q4'", [[82.3]], True),
    ("row duplication", WINS, f"with d as (select distinct dispute_number, dispute_outcome from {BOTH} t where closed_quarter='2025Q4') select 100.0*avg(({WIN})::int) from d", [[83.8]], False),
    ("row duplication", "What was the average IDR entity fee per dispute in Q4 2025?", "select avg(idr_entity_fee) from medical_lines where closed_quarter='2025Q4'", [[700.0]], True),
    ("row duplication", "How many line items were in air ambulance disputes in Q2 2025?", "select count(*) from air_lines where closed_quarter='2025Q2'", [[14349]], False),
    ("bad join", "How many dollars did TeamHealth win in Q4 2025?", "select sum(o.prevailing_offer) from offer_lines o join medical_lines m on o.service_code=m.service_code where o.closed_quarter='2025Q4'", [[9e9]], True),
    ("wrong table", "Of the default decisions closed in Q4 2025, what percentage went to the provider?", "select 100.0*avg((offer_selected like '%Provider%')::int) from offer_lines where closed_quarter='2025Q4' and default_decision='Yes'", [[79.8]], True),
    ("missing filter", "How many disputes were filed in Q2 2025?", "select disputes from cms_disputes_filed where filed_by='Total' and service_category='Total'", [[1]], True),
    ("missing filter", "How many disputes got a payment determination in Q3 2025, across all services?", "select count(distinct dispute_number) from medical_lines where closed_quarter='2025Q3'", [[591852]], True),
    ("Total rows", "How many disputes did facilities file in 2025?", "select sum(disputes) from cms_disputes_filed where filed_by='facilities'", [[1]], True),
    ("Total rows", "How many disputes did facilities file in 2025?", "select sum(disputes) from cms_disputes_filed where filed_by='facilities' and service_category='Total'", [[551970]], False),
    ("filed or closed", "How many air ambulance disputes were filed in Q3 2025?", "select count(distinct dispute_number) from air_lines where closed_quarter='2025Q3'", [[11045]], True),
    ("not published", "Which IDR entity decided the most disputes in Q1 2025?", "select idr_entity from medical_lines where closed_quarter='2025Q1' group by 1 order by count(distinct dispute_number) desc limit 1", [["x"]], True),
    ("no period", "What's the provider win rate?", f"select 100.0*count(distinct dispute_number) filter({WIN})/count(distinct dispute_number) from medical_lines", [[86.6]], True),
    ("percentage", "What percentage of disputes closed in Q3 2025 were ineligible?", "select 1 from cms_disputes_closed where closed_quarter='2025Q3'", [[179.0]], True),
    ("does not reconcile", "How many disputes reached a payment determination in Q4 2025?", "select sum(n) from (select count(distinct dispute_number) n from medical_lines where closed_quarter='2025Q4' group by state)", [[560000]], True),
]


@pytest.mark.parametrize("rule,question,sql,rows,expected", CASES)
def test_rule(rule, question, sql, rows, expected):
    assert (rule in [f["rule"] for f in checks.run_checks(question, sql, rows)]) == expected


def test_unreadable_sql_is_held():
    assert checks.run_checks("How many disputes in 2025?", "selec from (", [[1]])
