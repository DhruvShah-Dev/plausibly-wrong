"""The 100 questions and the answer key's two solutions.

Each answerable question is solved twice: `sql` runs in DuckDB, `py` in pandas. They must agree (build_key.py).
{D} in the SQL is one row per dispute per closing quarter, all services. tol is the allowed absolute difference
("0.02%" means relative). `traps` names the mistake the question invites.
"""
D = """with d as (
  select distinct 'medical' as svc, closed_quarter, dispute_number, dispute_outcome, default_decision, dispute_type,
         business_days_to_close, idr_entity_fee, plan_type, idr_entity, filed_date, provider_email_domain from medical_lines
  union all
  select distinct 'air', closed_quarter, dispute_number, dispute_outcome, default_decision, dispute_type,
         business_days_to_close, idr_entity_fee, plan_type, idr_entity, filed_date, provider_email_domain from air_lines)
"""
WIN = "dispute_outcome = 'In Favor of Provider/Facility/AA Provider'"
PWIN = "In Favor of Provider/Facility/AA Provider"

A = []   # answerable: (level, traps, question, sql, py, tol, ordered)


def q(level, traps, text, sql, py, tol=0, ordered=False):
    A.append(dict(level=level, traps=traps, question=text, sql=sql.replace("{D}", D).replace("{WIN}", WIN),
                  py=py, tol=tol, ordered=ordered))


# ---------- simple ----------
q("simple", ["grain", "scope"], "How many disputes reached a payment determination in Q4 2025, across all services?",
  "{D} select count(*) from d where closed_quarter='2025Q4'",
  "out = disputes('dispute_number', q='2025Q4').shape[0]", "0.02%")
q("simple", ["grain"], "How many air ambulance disputes reached a payment determination in Q3 2025?",
  "select count(distinct dispute_number) from air_lines where closed_quarter='2025Q3'",
  "out = air('dispute_number', q='2025Q3').dispute_number.nunique()", "0.02%")
q("simple", ["totals"], "How many disputes were filed in Q2 2025 in total?",
  "select disputes from cms_disputes_filed where filed_quarter='2025Q2' and filed_by='Total' and service_category='Total'",
  "f = cms('cms_disputes_filed'); out = f[(f.filed_quarter=='2025Q2') & (f.filed_by!='Total') & (f.service_category!='Total')].disputes.sum()")
q("simple", ["totals"], "How many disputes did facilities file in all of 2025?",
  "select sum(disputes) from cms_disputes_filed where filed_by='facilities' and service_category='Total'",
  "f = cms('cms_disputes_filed'); out = f[(f.filed_by=='facilities') & (f.service_category!='Total')].disputes.sum()")
q("simple", ["totals"], "How many disputes were closed because they were found ineligible in Q1 2025?",
  "select disputes from cms_disputes_closed where closed_quarter='2025Q1' and closure_reason='Found Ineligible' and service_category='Total'",
  "f = cms('cms_disputes_closed'); out = f[(f.closed_quarter=='2025Q1') & (f.closure_reason=='Found Ineligible') & (f.service_category!='Total')].disputes.sum()")
q("simple", ["totals", "denominator"], "What percentage of all disputes closed in Q3 2025 were closed as ineligible? One decimal place.",
  """select 100.0*sum(disputes) filter(closure_reason='Found Ineligible')/sum(disputes) from cms_disputes_closed
     where closed_quarter='2025Q3' and service_category='Total' and closure_reason<>'Total'""",
  "f = cms('cms_disputes_closed'); f = f[(f.closed_quarter=='2025Q3') & (f.service_category!='Total') & (f.closure_reason!='Total')]; out = 100*f[f.closure_reason=='Found Ineligible'].disputes.sum()/f.disputes.sum()", 0.06)
q("simple", ["totals"], "How many dollars of administrative fees were collected in 2025?",
  "select sum(dollars) from cms_program_money where item='Administrative Fees Collected' and service_category='Total'",
  "f = cms('cms_program_money'); out = f[(f['item']=='Administrative Fees Collected') & (f.service_category!='Total')].dollars.sum()", 1)
q("simple", ["totals"], "Which state had the second-highest number of disputes filed in Q3 2025, counting all services?",
  "select state from cms_disputes_filed_by_state where filed_quarter='2025Q3' and service_category='Total' order by disputes desc limit 1 offset 1",
  "f = cms('cms_disputes_filed_by_state'); f = f[(f.filed_quarter=='2025Q3') & (f.service_category!='Total')]; out = f.groupby('state').disputes.sum().nlargest(2).index[1]")
q("simple", ["grain", "scope"], "How many payment determinations closed in Q4 2025 ended in a split decision, across all services?",
  "{D} select count(*) from d where closed_quarter='2025Q4' and dispute_outcome='Split Decision'",
  "x = disputes('dispute_number','dispute_outcome', q='2025Q4'); out = (x.dispute_outcome=='Split Decision').sum()")
q("simple", ["grain", "scope"], "How many payment determinations closed in Q1 2025 were default decisions, across all services?",
  "{D} select count(*) from d where closed_quarter='2025Q1' and default_decision='Yes'",
  "x = disputes('dispute_number','default_decision', q='2025Q1'); out = (x.default_decision=='Yes').sum()")
q("simple", ["grain"], "How many individual line items were in the air ambulance disputes that got a payment determination in Q2 2025?",
  "select count(*) from air_lines where closed_quarter='2025Q2'",
  "out = air('line_item_number', q='2025Q2').line_item_number.nunique()")
q("simple", ["scope"], "How many different certified IDR entities issued payment determinations in Q4 2025?",
  "{D} select count(distinct idr_entity) from d where closed_quarter='2025Q4'",
  "out = disputes('dispute_number','idr_entity', q='2025Q4').idr_entity.nunique()")
q("simple", ["grain"], "How many emergency and non-emergency disputes that got a payment determination in Q4 2025 included service code 99285?",
  "select count(distinct dispute_number) from medical_lines where closed_quarter='2025Q4' and service_code='99285'",
  "x = med('dispute_number','service_code', q='2025Q4'); out = x[x.service_code=='99285'].dispute_number.nunique()")
q("simple", ["grain", "scope"], "Across all services, what was the median number of business days from filing to closing for disputes that got a payment determination in Q4 2025? Count each dispute once.",
  "{D} select median(business_days_to_close) from d where closed_quarter='2025Q4'",
  "out = disputes('dispute_number','business_days_to_close', q='2025Q4').business_days_to_close.median()", 0.01)
q("simple", ["grain"], "What was the average number of business days from filing to closing for air ambulance disputes that got a payment determination in Q1 2025? Count each dispute once, one decimal place.",
  "select avg(b) from (select dispute_number, max(business_days_to_close) b from air_lines where closed_quarter='2025Q1' group by 1)",
  "out = air('dispute_number','business_days_to_close', q='2025Q1').drop_duplicates('dispute_number').business_days_to_close.mean()", 0.06)
q("simple", ["totals"], "How many disputes did health plans or issuers file during 2025?",
  "select sum(disputes) from cms_disputes_filed where filed_by='health plans or issuers' and service_category='Total'",
  "f = cms('cms_disputes_filed'); out = f[(f.filed_by=='health plans or issuers') & (f.service_category!='Total')].disputes.sum()")
q("simple", ["totals"], "How many dollars did the federal government spend running the dispute process in the second half of 2025?",
  "select sum(dollars) from cms_program_money where item='Federal Expenditures' and quarter in ('2025Q3','2025Q4') and service_category='Total'",
  "f = cms('cms_program_money'); out = f[(f['item']=='Federal Expenditures') & (f.quarter>='2025Q3')].dollars.sum()", 1)
q("simple", ["totals", "timing"], "How many disputes filed in Q4 2025 involved a fully insured private group health plan, across all services?",
  "select disputes from cms_disputes_filed_by_plan_type where filed_quarter='2025Q4' and plan_type='Fully insured private group health plan' and service_category='Total'",
  "f = cms('cms_disputes_filed_by_plan_type'); out = f[(f.filed_quarter=='2025Q4') & (f.plan_type.str.startswith('Fully insured')) & (f.service_category!='Total')].disputes.sum()")
q("simple", ["totals", "timing"], "How many disputes were filed for services in Texas during 2025, across all services?",
  "select sum(disputes) from cms_disputes_filed_by_state where state='Texas' and service_category='Total'",
  "f = cms('cms_disputes_filed_by_state'); out = f[(f.state=='Texas') & (f.service_category!='Total')].disputes.sum()")
q("simple", ["timing", "totals"], "Which quarter of 2025 had the most disputes reach a payment determination, across all services?",
  "select closed_quarter from cms_disputes_closed where closure_reason='Payment Determination Reached' and service_category='Total' order by disputes desc limit 1",
  "out = max(['2025Q1','2025Q2','2025Q3','2025Q4'], key=lambda k: len(disputes('dispute_number', q=k)))")

# ---------- medium ----------
q("medium", ["grain", "scope", "denominator"], "What percentage of payment determinations closed in Q4 2025 did providers win, across all services? Count split decisions in the total. One decimal place.",
  "{D} select 100.0*avg(({WIN})::int) from d where closed_quarter='2025Q4'",
  "x = disputes('dispute_number','dispute_outcome', q='2025Q4'); out = 100*(x.dispute_outcome==PWIN).mean()", 0.06)
q("medium", ["grain", "denominator"], "What percentage of air ambulance payment determinations closed in Q2 2025 were won by the health plan? Count split decisions in the total. One decimal place.",
  "select 100.0*count(distinct dispute_number) filter(dispute_outcome='In Favor of Plan/Issuer')/count(distinct dispute_number) from air_lines where closed_quarter='2025Q2'",
  "x = air('dispute_number','dispute_outcome', q='2025Q2').drop_duplicates('dispute_number'); out = 100*(x.dispute_outcome=='In Favor of Plan/Issuer').mean()", 0.06)
q("medium", ["grain", "scope", "denominator"], "What percentage of payment determinations closed in Q1 2025 were default decisions, across all services? One decimal place.",
  "{D} select 100.0*avg((default_decision='Yes')::int) from d where closed_quarter='2025Q1'",
  "x = disputes('dispute_number','default_decision', q='2025Q1'); out = 100*(x.default_decision=='Yes').mean()", 0.06)
q("medium", ["filter", "grain", "scope"], "Leaving out default decisions, what percentage of payment determinations closed in Q4 2025 did providers win, across all services? Count split decisions in the total. One decimal place.",
  "{D} select 100.0*avg(({WIN})::int) from d where closed_quarter='2025Q4' and default_decision='No'",
  "x = disputes('dispute_number','dispute_outcome','default_decision', q='2025Q4'); x = x[x.default_decision!='Yes']; out = 100*(x.dispute_outcome==PWIN).mean()", 0.06)
q("medium", ["grain", "scope"], "What was the average IDR entity fee per dispute, in dollars, for payment determinations closed in Q4 2025, across all services?",
  "{D} select avg(idr_entity_fee) from d where closed_quarter='2025Q4'",
  "out = disputes('dispute_number','idr_entity_fee', q='2025Q4').idr_entity_fee.mean()", 0.51)
q("medium", ["grain"], "What did IDR entity fees add up to, in dollars, for the air ambulance disputes that got a payment determination in Q3 2025?",
  "select sum(f) from (select dispute_number, max(idr_entity_fee) f from air_lines where closed_quarter='2025Q3' group by 1)",
  "out = air('dispute_number','idr_entity_fee', q='2025Q3').drop_duplicates('dispute_number').idr_entity_fee.sum()", 1)
q("medium", ["grain", "filter"], "On average, how many line items did a batched emergency or non-emergency dispute have, among those that got a payment determination in Q4 2025? One decimal place.",
  "select count(*)*1.0/count(distinct dispute_number) from medical_lines where closed_quarter='2025Q4' and dispute_type='Batched'",
  "x = med('dispute_number','dispute_type', q='2025Q4'); out = x[x.dispute_type=='Batched'].groupby('dispute_number', observed=True).size().mean()", 0.06)
q("medium", ["grain", "scope"], "What percentage of disputes that got a payment determination in Q3 2025 were batched, across all services? One decimal place.",
  "{D} select 100.0*avg((dispute_type='Batched')::int) from d where closed_quarter='2025Q3'",
  "x = disputes('dispute_number','dispute_type', q='2025Q3'); out = 100*(x.dispute_type=='Batched').mean()", 0.06)
q("medium", ["filter"], "What was the median QPA in dollars for service code 99285 line items closed in Q4 2025, where a QPA amount was published?",
  "select median(qpa) from offer_lines where closed_quarter='2025Q4' and service_code='99285'",
  "x = offers('service_code','qpa', q='2025Q4'); out = x[x.service_code=='99285'].qpa.dropna().median()", 0.02)
q("medium", ["filter"], "What was the median prevailing offer in dollars for service code 99284 line items closed in Q3 2025, where an amount was published?",
  "select median(prevailing_offer) from offer_lines where closed_quarter='2025Q3' and service_code='99284'",
  "x = offers('service_code','prevailing_offer', q='2025Q3'); out = x[x.service_code=='99284'].prevailing_offer.dropna().median()", 0.02)
q("medium", ["scope", "filter"], "For emergency and non-emergency line items closed in Q4 2025, what was the median prevailing offer as a multiple of the QPA? Two decimal places.",
  "select median(prevailing_offer_x_qpa) from medical_lines where closed_quarter='2025Q4'",
  "out = med('prevailing_offer_x_qpa', q='2025Q4').prevailing_offer_x_qpa.dropna().median()", 0.006)
q("medium", ["denominator"], "What percentage of all line items closed in Q4 2025 had their QPA dollar amount suppressed for privacy, across all services? One decimal place.",
  "select 100.0*avg((qpa_status='suppressed')::int) from offer_lines where closed_quarter='2025Q4'",
  "x = offers('qpa_status', q='2025Q4'); out = 100*(x.qpa_status=='suppressed').mean()", 0.06)
q("medium", ["timing", "grain", "scope"], "Of the disputes that got a payment determination in Q4 2025, how many had been filed before October 1, 2025, across all services?",
  "{D} select count(*) from d where closed_quarter='2025Q4' and filed_date < date '2025-10-01'",
  "x = disputes('dispute_number','filed_date', q='2025Q4'); out = (pd.to_datetime(x.filed_date) < '2025-10-01').sum()")
q("medium", ["timing", "grain", "scope"], "What percentage of disputes that got a payment determination in Q3 2025 had also been filed in Q3 2025, across all services? One decimal place.",
  "{D} select 100.0*avg((filed_date between date '2025-07-01' and date '2025-09-30')::int) from d where closed_quarter='2025Q3'",
  "x = disputes('dispute_number','filed_date', q='2025Q3'); out = 100*(pd.to_datetime(x.filed_date).dt.to_period('Q').astype(str)=='2025Q3').mean()", 0.06)
q("medium", ["timing", "scope", "duplicates"], "How many disputes filed in Q3 2025 had reached a payment determination by the end of 2025, across all services? Count each dispute once.",
  "{D} select count(distinct dispute_number) from d where filed_date between date '2025-07-01' and date '2025-09-30'",
  "x = pd.concat([disputes('dispute_number','filed_date', q=k) for k in ('2025Q3','2025Q4')]); x = x[pd.to_datetime(x.filed_date).dt.quarter.eq(3) & pd.to_datetime(x.filed_date).dt.year.eq(2025)]; out = x.dispute_number.nunique()")
q("medium", ["grain", "filter"], "Among emergency and non-emergency payment determinations closed in Q4 2025, what percentage did providers win when the provider had fewer than 20 employees? Count split decisions in the total. One decimal place.",
  "select 100.0*count(distinct dispute_number) filter({WIN})/count(distinct dispute_number) from medical_lines where closed_quarter='2025Q4' and provider_size='Fewer than 20 Employees'",
  "x = med('dispute_number','dispute_outcome','provider_size', q='2025Q4').drop_duplicates('dispute_number'); x = x[x.provider_size=='Fewer than 20 Employees']; out = 100*(x.dispute_outcome==PWIN).mean()", 0.06)
q("medium", ["grain"], "Which three states had the most emergency and non-emergency disputes get a payment determination in Q4 2025? List them from most to least. Count a dispute in each state where it has a line item.",
  "select state from medical_lines where closed_quarter='2025Q4' group by 1 order by count(distinct dispute_number) desc limit 3",
  "x = med('dispute_number','state', q='2025Q4').drop_duplicates(); out = [[s] for s in x.state.value_counts().index[:3]]", 0, True)
q("medium", ["scope"], "Which five service codes appeared on the most emergency and non-emergency line items closed in Q3 2025? List the codes from most to least.",
  "select service_code from medical_lines where closed_quarter='2025Q3' group by 1 order by count(*) desc limit 5",
  "out = [[s] for s in med('service_code', q='2025Q3').service_code.value_counts().index[:5]]", 0, True)
q("medium", ["grain", "scope"], "Which certified IDR entity issued the most payment determinations in Q4 2025, across all services?",
  "{D} select idr_entity from d where closed_quarter='2025Q4' group by 1 order by count(*) desc limit 1",
  "out = disputes('dispute_number','idr_entity', q='2025Q4').idr_entity.value_counts().index[0]")
q("medium", ["totals", "denominator"], "Over all of 2025, what percentage of closed air ambulance disputes were closed as ineligible? One decimal place.",
  """select 100.0*sum(disputes) filter(closure_reason='Found Ineligible')/sum(disputes) filter(closure_reason='Total')
     from cms_disputes_closed where service_category='Air ambulance'""",
  "f = cms('cms_disputes_closed'); f = f[(f.service_category=='Air ambulance') & (f.closure_reason!='Total')]; out = 100*f[f.closure_reason=='Found Ineligible'].disputes.sum()/f.disputes.sum()", 0.06)
q("medium", ["grain", "scope", "denominator"], "For each quarter of 2025, what percentage of payment determinations did providers win, across all services? Count split decisions in the total. One decimal place.",
  "{D} select closed_quarter, 100.0*avg(({WIN})::int) from d group by 1 order by 1",
  "out = []\nfor k in ('2025Q1','2025Q2','2025Q3','2025Q4'):\n    x = disputes('dispute_number','dispute_outcome', q=k); out.append([k, 100*(x.dispute_outcome==PWIN).mean()])", 0.06)
q("medium", ["grain", "filter", "scope"], "Among payment determinations closed in Q4 2025 involving an individual health insurance issuer, what percentage did providers win, across all services? Count split decisions in the total. One decimal place.",
  "{D} select 100.0*avg(({WIN})::int) from d where closed_quarter='2025Q4' and plan_type='Individual health insurance issuer'",
  "x = disputes('dispute_number','dispute_outcome','plan_type', q='2025Q4'); x = x[x.plan_type=='Individual health insurance issuer']; out = 100*(x.dispute_outcome==PWIN).mean()", 0.06)
q("medium", ["timing", "totals", "denominator"], "By what percentage did the number of disputes filed grow from Q1 2025 to Q4 2025? One decimal place.",
  "select 100.0*(max(disputes) filter(filed_quarter='2025Q4')/max(disputes) filter(filed_quarter='2025Q1')-1) from cms_disputes_filed where filed_by='Total' and service_category='Total'",
  "f = cms('cms_disputes_filed'); s = f[(f.filed_by!='Total') & (f.service_category!='Total')].groupby('filed_quarter').disputes.sum(); out = 100*(s['2025Q4']/s['2025Q1']-1)", 0.06)
q("medium", ["grain", "scope"], "For payment determinations closed in Q4 2025 across all services, what was the median number of business days from filing to closing for batched disputes and for single disputes? Count each dispute once.",
  "{D} select dispute_type, median(business_days_to_close) from d where closed_quarter='2025Q4' group by 1",
  "x = disputes('dispute_number','dispute_type','business_days_to_close', q='2025Q4'); out = [[k, g.business_days_to_close.median()] for k, g in x.groupby('dispute_type', observed=True)]", 0.01)
q("medium", ["totals", "denominator", "timing"], "In 2025, how many dollars of administrative fees were collected per dispute filed?",
  "select (select sum(dollars) from cms_program_money where item='Administrative Fees Collected' and service_category='Total')/(select sum(disputes) from cms_disputes_filed where filed_by='Total' and service_category='Total')",
  "f = cms('cms_program_money'); g = cms('cms_disputes_filed'); out = f[(f['item']=='Administrative Fees Collected') & (f.service_category!='Total')].dollars.sum()/g[(g.filed_by!='Total') & (g.service_category!='Total')].disputes.sum()", 0.51)

# ---------- hard ----------
q("hard", ["timing", "scope", "denominator", "duplicates"], "Of all disputes filed in Q3 2025, what percentage had reached a payment determination by the end of 2025, across all services? One decimal place.",
  "{D} select 100.0*count(distinct dispute_number)/(select disputes from cms_disputes_filed where filed_quarter='2025Q3' and filed_by='Total' and service_category='Total') from d where filed_date between date '2025-07-01' and date '2025-09-30'",
  "x = pd.concat([disputes('dispute_number','filed_date', q=k) for k in ('2025Q3','2025Q4')]); t = pd.to_datetime(x.filed_date); n = x[(t>='2025-07-01') & (t<'2025-10-01')].dispute_number.nunique(); g = cms('cms_disputes_filed'); out = 100*n/g[(g.filed_quarter=='2025Q3') & (g.filed_by!='Total') & (g.service_category!='Total')].disputes.sum()", 0.06)
q("hard", ["denominator", "filter"], "For emergency and non-emergency line items closed in Q4 2025 where an offer was actually selected, what percentage went with the provider's offer? One decimal place.",
  "select 100.0*avg((offer_selected='In Favor of Provider/Facility/AA Provider')::int) from medical_lines where closed_quarter='2025Q4' and offer_selected<>'N/A'",
  "x = med('offer_selected', q='2025Q4'); n = x.offer_selected.value_counts(); out = 100*n[PWIN]/(n[PWIN]+n['In Favor of Plan/Issuer'])", 0.06)
q("hard", ["grain", "filter", "denominator"], "What percentage of emergency and non-emergency payment determinations closed in Q4 2025 involved a provider represented through the halomd.com email domain? One decimal place.",
  "select 100.0*count(distinct dispute_number) filter(lower(provider_email_domain)='halomd.com')/count(distinct dispute_number) from medical_lines where closed_quarter='2025Q4'",
  "x = med('dispute_number','provider_email_domain', q='2025Q4').drop_duplicates('dispute_number'); out = 100*(x.provider_email_domain.astype(str).str.lower()=='halomd.com').mean()", 0.06)
q("hard", ["grain", "filter"], "When the provider used the halomd.com email domain, what percentage of emergency and non-emergency payment determinations closed in Q3 2025 did the provider win? Count split decisions in the total. One decimal place.",
  "select 100.0*count(distinct dispute_number) filter({WIN})/count(distinct dispute_number) from medical_lines where closed_quarter='2025Q3' and lower(provider_email_domain)='halomd.com'",
  "x = med('dispute_number','provider_email_domain','dispute_outcome', q='2025Q3').drop_duplicates('dispute_number'); x = x[x.provider_email_domain.astype(str).str.lower()=='halomd.com']; out = 100*(x.dispute_outcome==PWIN).mean()", 0.06)
q("hard", ["duplicates", "scope"], "How many disputes appear in the payment determination files for more than one quarter of 2025, across all services?",
  "{D} select count(*) from (select dispute_number from d group by 1 having count(distinct closed_quarter)>1)",
  "x = pd.concat([disputes('dispute_number', q=k).assign(k=k) for k in ('2025Q1','2025Q2','2025Q3','2025Q4')]); n = x.groupby('dispute_number').k.nunique(); out = (n>1).sum()")
q("hard", ["duplicates", "grain", "scope"], "How many different disputes got a payment determination at any point in 2025, across all services? Count a dispute once even if it was reopened and closed again in a later quarter.",
  "{D} select count(distinct dispute_number) from d",
  "out = pd.concat([disputes('dispute_number', q=k) for k in ('2025Q1','2025Q2','2025Q3','2025Q4')]).dispute_number.nunique()")
q("hard", ["filter"], "For service code 99285 line items closed in Q4 2025, what was the median prevailing offer in dollars when the provider's offer was selected, and when the plan's offer was selected? Use published amounts.",
  "select offer_selected, median(prevailing_offer) from offer_lines where closed_quarter='2025Q4' and service_code='99285' and offer_selected<>'N/A' group by 1",
  "x = offers('service_code','offer_selected','prevailing_offer', q='2025Q4'); x = x[(x.service_code=='99285') & (x.offer_selected!='N/A')]; out = [[k, g.prevailing_offer.dropna().median()] for k, g in x.groupby('offer_selected', observed=True)]", 0.02)
q("hard", ["filter"], "Among metro areas with at least 1,000 published QPA amounts for service code 99285 in Q4 2025, which one had the highest median QPA for that code?",
  "select metro_area from offer_lines where closed_quarter='2025Q4' and service_code='99285' and qpa is not null and metro_area<>'N/R' group by 1 having count(*)>=1000 order by median(qpa) desc limit 1",
  "x = offers('service_code','metro_area','qpa', q='2025Q4'); x = x[(x.service_code=='99285') & (x.metro_area!='N/R')].dropna(subset=['qpa']); g = x.groupby('metro_area', observed=True).qpa.agg(['size','median']); out = g[g['size']>=1000]['median'].idxmax()")
q("hard", ["grain", "scope"], "Across all services, how many business days did the slowest 10% of disputes take at minimum, that is, the 90th percentile of business days from filing to closing, for payment determinations closed in Q4 2025? Count each dispute once.",
  "{D} select quantile_cont(business_days_to_close, 0.9) from d where closed_quarter='2025Q4'",
  "out = disputes('dispute_number','business_days_to_close', q='2025Q4').business_days_to_close.quantile(0.9)", 0.51)
q("hard", ["filter", "grain", "scope", "denominator"], "Of the default decisions closed in Q4 2025, what percentage went to the provider, across all services? One decimal place.",
  "{D} select 100.0*avg(({WIN})::int) from d where closed_quarter='2025Q4' and default_decision='Yes'",
  "x = disputes('dispute_number','dispute_outcome','default_decision', q='2025Q4'); x = x[x.default_decision=='Yes']; out = 100*(x.dispute_outcome==PWIN).mean()", 0.06)
q("hard", ["denominator", "filter"], "Among emergency and non-emergency line items closed in Q4 2025 with a published provider offer relative to QPA, what percentage of provider offers were more than 3 times the QPA? One decimal place.",
  "select 100.0*avg((provider_offer_x_qpa>3)::int) from medical_lines where closed_quarter='2025Q4' and provider_offer_x_qpa is not null",
  "s = med('provider_offer_x_qpa', q='2025Q4').provider_offer_x_qpa.dropna(); out = 100*(s>3).mean()", 0.06)
q("hard", ["grain", "denominator"], "Among certified IDR entities that issued at least 10,000 payment determinations in Q4 2025 across all services, which one sided with providers in the highest percentage of disputes?",
  "{D} select idr_entity from d where closed_quarter='2025Q4' group by 1 having count(*)>=10000 order by avg(({WIN})::int) desc limit 1",
  "x = disputes('dispute_number','dispute_outcome','idr_entity', q='2025Q4'); g = (x.dispute_outcome==PWIN).groupby(x.idr_entity.astype(str)).agg(['size','mean']); out = g[g['size']>=10000]['mean'].idxmax()")
q("hard", ["grain", "denominator"], "Among states with at least 5,000 emergency and non-emergency payment determinations in Q4 2025, which state had the lowest percentage won by providers? Count a dispute in each state where it has a line item, and count split decisions in the total.",
  "select state from (select distinct state, dispute_number, dispute_outcome from medical_lines where closed_quarter='2025Q4') group by 1 having count(*)>=5000 order by avg(({WIN})::int) limit 1",
  "x = med('dispute_number','state','dispute_outcome', q='2025Q4').drop_duplicates(['dispute_number','state']); g = (x.dispute_outcome==PWIN).groupby(x.state.astype(str)).agg(['size','mean']); out = g[g['size']>=5000]['mean'].idxmin()")
q("hard", ["timing", "denominator", "totals"], "In Q4 2025, how many disputes were closed for any reason for every 100 disputes filed in the same quarter? One decimal place.",
  "select 100.0*(select disputes from cms_disputes_closed where closed_quarter='2025Q4' and closure_reason='Total' and service_category='Total')/(select disputes from cms_disputes_filed where filed_quarter='2025Q4' and filed_by='Total' and service_category='Total')",
  "f = cms('cms_disputes_closed'); g = cms('cms_disputes_filed'); out = 100*f[(f.closed_quarter=='2025Q4') & (f.closure_reason!='Total') & (f.service_category!='Total')].disputes.sum()/g[(g.filed_quarter=='2025Q4') & (g.filed_by!='Total') & (g.service_category!='Total')].disputes.sum()", 0.06)
q("hard", ["filter", "denominator"], "For service code 99285 line items closed in Q4 2025 that have both a published prevailing offer and a published initial payment above zero, what was the median ratio of prevailing offer to initial payment? Two decimal places.",
  "select median(prevailing_offer/initial_payment) from offer_lines where closed_quarter='2025Q4' and service_code='99285' and initial_payment>0",
  "x = offers('service_code','prevailing_offer','initial_payment', q='2025Q4'); x = x[(x.service_code=='99285') & (x.initial_payment>0)].dropna(); out = (x.prevailing_offer/x.initial_payment).median()", 0.006)

# ---------- ambiguous: (question, what is unclear) ----------
AMBIGUOUS = [
    ("What's the provider win rate?", "Period, disputes or line items, and whether defaults and splits count"),
    ("How many disputes were there in Q4 2025?", "Filed (719k), closed (692k) or decided (542k)"),
    ("How long do disputes take?", "Period, mean or median, and which services"),
    ("Are disputes going up?", "Filed disputes rose through 2025 while decided disputes fell after Q2"),
    ("How much does a dispute cost?", "Administrative fee, IDR entity fee, both, and who pays"),
    ("What's the average award?", "Dollars or multiple of QPA, mean or median, which service and period"),
    ("How badly did UnitedHealthcare do in Q4 2025?", "Count lost, share lost or size of offers; and matching by name or email domain"),
    ("Which IDR entity is the best one?", "Best could mean fastest, cheapest or most favourable to one side"),
    ("What percentage of disputes failed in Q3 2025?", "Failed could mean ineligible, lost by the filer, or withdrawn"),
    ("How did Q4 2025 compare with Q3 2025?", "No measure named"),
    ("How much money was at stake in Q4 2025?", "Provider offers, plan offers, the gap between them, or prevailing offers"),
    ("What's the success rate for radiology?", "Which side, which period, and specialty text or service codes"),
    ("Which state is doing worst?", "No measure named"),
    ("Who are the biggest players in this process?", "Providers, representatives, plans or IDR entities; filed or decided"),
    ("What share of disputes were large in Q4 2025?", "Large could mean line items, dollars or provider size"),
    ("How many air ambulance cases did we see last quarter?", "Filed or decided, disputes or line items, and which quarter is last"),
    ("What was the total payout in Q3 2025?", "Prevailing offers, fees, or amount above the initial payment"),
    ("What percentage of cases were uncontested in 2025?", "Default decisions, or disputes whose eligibility was not challenged; share of decided or closed"),
    ("How often do small practices win?", "Which size bands count as small, and which period"),
    ("What's the typical gap between the two sides?", "Dollars or multiple of QPA, mean or median, which service and period"),
]
# ---------- unanswerable: (question, why) ----------
UNANSWERABLE = [
    ("Did patients get better care after their disputes were resolved?", "No clinical data"),
    ("How many disputes were still open at the end of 2025?", "Filings before 2025 and open cases are not in the data"),
    ("How many dollars did TeamHealth win in Q4 2025?", "Dollar amounts are published without provider names or a key to join on"),
    ("What was UnitedHealthcare's median QPA in dollars in Q4 2025?", "Dollar amounts are published without plan names or a key to join on"),
    ("Which certified IDR entity decided the most disputes in Q1 2025?", "The IDR entity is published only from Q3 2025"),
    ("Of the disputes that got a payment determination in Q2 2025, how many had been filed in Q1 2025?", "Filing dates are published only from Q3 2025"),
    ("How many payment determinations will be made in Q1 2026?", "Future period"),
    ("Why did arbitrators side with providers so often in Q4 2025?", "Reasons are not published"),
    ("How many payment determinations from 2025 were later challenged in court?", "No court data"),
    ("What percentage of prevailing offers in Q4 2025 were actually paid within 30 days?", "No payment data after the decision"),
    ("How much did insurance premiums rise in 2025 because of these disputes?", "No premium data"),
    ("How many patients aged 65 or over had a disputed bill in 2025?", "No patient data"),
    ("What was the provider win rate in state-run arbitration programs in 2025?", "Federal process only"),
    ("How much profit did HaloMD make from disputes in 2025?", "No financial results"),
    ("How do the prevailing offers for code 99285 in Q4 2025 compare with what Medicare pays?", "No Medicare rates in the data"),
    ("What was the median number of days from the date of service to the date the dispute was filed in Q4 2025?", "Only the year of service is published"),
    ("How many disputes were settled in open negotiation before being filed in 2025?", "Open negotiation is not tracked in this data"),
    ("Which individual arbitrator decided the most disputes in Q4 2025?", "Only the organisation is published"),
    ("What percentage of all out-of-network emergency claims in 2025 ended up in a dispute?", "No count of all claims"),
    ("Which month of 2025 had the most payment determinations closed?", "Only the closing quarter is published, not the closing date"),
]
