"""Load the CMS files into DuckDB.

Values are kept as CMS published them, with three changes: column names are shortened, numbers are typed
(CMS codes such as N/A, N/R, +, ^ and * become NULL), and qpa_status records why a QPA dollar amount is missing.
"""
import sys
import time

import duckdb
import openpyxl
import pandas as pd

from . import DB, QUARTERS, RAW

NUM = "try_cast(replace(\"{}\", ',', '') as double)"
SHARED = {
    "dispute_number": "Dispute Number", "line_item_number": "DLI Number",
    "dispute_outcome": "Payment Determination Outcome", "default_decision": "Default Decision",
    "dispute_type": "Type of Dispute", "provider_group_name": "Provider/Facility Group Name",
    "provider_name": "Provider/Facility Name", "provider_email_domain": "Provider Email Domain",
    "provider_npi": "Provider/Facility NPI Number", "plan_name": "Health Plan/Issuer Name",
    "plan_email_domain": "Health Plan/Issuer Email Domain", "plan_type": "Health Plan Type",
    "business_days_to_close": "#Length of Time to Make Determination", "idr_entity_fee": "#IDRE Compensation",
    "line_item_type": "Dispute Line Item Type", "service_code_type": "Type of Service Code",
    "service_code": "Service Code", "place_of_service": "Place of Service Code",
    "service_description": "Item or Service Description", "state": "Location of Service",
    "provider_offer_x_qpa": "#Provider/Facility Offer as % of QPA",
    "plan_offer_x_qpa": "#Health Plan/Issuer Offer as % of QPA",
    "offer_selected": "Offer Selected from Provider or Issuer",
    "prevailing_offer_x_qpa": "#Prevailing Party Offer as % of QPA", "filed_by": "Initiating Party",
}
LATE = {"filed_date": "Date of Initiation", "idr_entity": "Certified IDR Entity"}   # published from 2025 Q3 only
TABLES = {
    "medical_lines": ("*mergency*.csv", {**SHARED, "provider_size": "Practice/Facility Size",
                                        "provider_specialty": "Practice/Facility Specialty or Type"}, LATE),
    "air_lines": ("*mbulance*.csv", {**SHARED, "vehicle_type": "Air Ambulance Vehicle Type"}, LATE),
    "offer_lines": ("*ffers*.csv", {
        "service_code": "Service Code", "place_of_service": "Place of Service Code",
        "metro_area": "Geographical Region", "qpa": "#QPA", "provider_offer": "#Provider/Facility Offer",
        "plan_offer": "#Health Plan/Issuer Offer", "offer_selected": "Offer Selected from Provider or Issuer",
        "prevailing_offer": "#Prevailing Offer", "default_decision": "Default Decision",
        "filed_by": "Initiating Party", "line_item_type": "Dispute Line Item Type",
        "service_code_type": "Type of Service Code", "pickup_area": "Air Ambulance Pick-up Location"},
        {"initial_payment": "#Initial Payment Amount", "cost_sharing": "#Cost-Sharing Amount",
         "year_of_service": "Year of Service", "idr_entity": "Certified IDR Entity"}),
}


def select(cols, late, q, name):
    out = [f"'{q}' as closed_quarter"]
    for new, old in {**cols, **late}.items():
        num = old.startswith("#")
        if new in late and q < "2025Q3":
            kind = "double" if num else "date" if new == "filed_date" else "varchar"
            out.append(f"null::{kind} as {new}")
        elif new == "filed_date":
            out.append(f'try_cast("{old}" as date) as {new}')
        else:
            out.append((NUM.format(old[1:]) if num else f'"{old}"') + f" as {new}")
    if name == "offer_lines":
        out.append("""case "QPA" when '^' then 'suppressed' when '+' then 'not reported' when 'N/A' then 'not applicable'
                      when 'N/R' then 'not reported' else 'reported' end as qpa_status""")
    return ", ".join(out)


def load_lines(con):
    for name, (pat, cols, late) in TABLES.items():
        parts = []
        for i, q in enumerate(QUARTERS, 1):
            files = list((RAW / "csv" / f"q{i}").glob(pat))
            assert len(files) == 1, (name, q, files)
            path = files[0].as_posix().replace("'", "''")
            parts.append(f"select {select(cols, late, q, name)} from read_csv('{path}', all_varchar=true, header=true)")
        con.execute(f"create or replace table {name} as " + " union all ".join(parts))


def sheet_rows(q):
    wb = openpyxl.load_workbook(RAW / f"supp-2025-q{q[-1]}.xlsx", data_only=True, read_only=False)
    title = ""
    for ws in wb:
        if ws.title == "Contents":
            continue
        for r in ws.iter_rows(values_only=True):
            v = [x.strip().strip("\ufffd\u00a0") if isinstance(x, str) else x for x in r]
            if isinstance(v[0], str) and v[0].startswith("Table "):
                title = v[0].split(":")[0]
            elif v[0] and len(v) > 1 and any(isinstance(x, (int, float)) for x in v[1:]):
                yield title, v


CATS = ["Emergency and non-emergency", "Air ambulance", "Total"]


def load_official(con):
    """Tables 1, 3, 5, 6 and 7 go in the warehouse, Total rows included, as CMS publishes them.
    Table 12 goes in a separate schema that the AI is never shown; it is used to check results."""
    con.execute("create or replace table cms_disputes_filed(filed_quarter varchar, filed_by varchar, service_category varchar, disputes bigint)")
    con.execute("create or replace table cms_disputes_filed_by_plan_type(filed_quarter varchar, plan_type varchar, service_category varchar, disputes bigint)")
    con.execute("create or replace table cms_disputes_filed_by_state(filed_quarter varchar, state varchar, service_category varchar, disputes bigint)")
    con.execute("create or replace table cms_disputes_closed(closed_quarter varchar, closure_reason varchar, service_category varchar, disputes bigint)")
    con.execute("create or replace table cms_program_money(quarter varchar, item varchar, service_category varchar, dollars double)")
    con.execute("create schema if not exists control")
    con.execute("create or replace table control.table12(closed_quarter varchar, measure varchar, service_category varchar, disputes bigint)")
    dest = {"Table 1": "cms_disputes_filed", "Table 3": "cms_disputes_filed_by_plan_type",
            "Table 7": "cms_disputes_filed_by_state", "Table 5": "cms_disputes_closed",
            "Table 6": "cms_program_money", "Table 12": "control.table12"}
    rows = {t: [] for t in dest.values()}
    for q in QUARTERS:
        for title, v in sheet_rows(q):
            if title not in dest:
                continue
            label = str(v[0]).replace("\n", " ").rstrip("+ ").strip()
            if title == "Table 1":
                label = label.replace("Federal IDR disputes initiated by ", "").replace("Total Federal IDR disputes initiated", "Total")
            elif label.startswith("Total Federal IDR disputes") or label == "Total Closed Disputes":
                label = "Total"
            for cat, x in zip(CATS, v[1:4]):
                if isinstance(x, (int, float)):
                    rows[dest[title]].append((q, label, cat, x))
    for t, r in rows.items():
        df = pd.DataFrame(r, columns=list("abcd"))  # noqa: F841 (DuckDB reads it by name)
        con.execute(f"insert into {t} select * from df")


def main(only=None):
    """Loading the lines takes about two minutes; `load official` redoes only the small CMS tables."""
    con = duckdb.connect(str(DB))
    for fn in ([load_official] if only == "official" else [load_lines, load_official]):
        t = time.time()
        fn(con)
        print(fn.__name__, round(time.time() - t, 1), "s", flush=True)
    for (t,) in con.execute("select table_name from duckdb_tables() order by 1").fetchall():
        s = "control." if t == "table12" else ""
        print(t, con.execute(f"select count(*) from {s}{t}").fetchone()[0])
    con.close()


if __name__ == "__main__":
    main(*sys.argv[1:])
