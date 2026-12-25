# Answer key review

**Status: not yet reviewed.** This needs someone other than the author who can read SQL.

A random 15 of the 60 answerable questions. For each: read the question first and decide what it means, then check that the SQL
measures that. Mark it, and note any other reasonable reading.

Reviewer: ____________  Date: ____________

## AN004

How many disputes did facilities file in all of 2025?

Answer: **551970**

```sql
select sum(disputes) from cms_disputes_filed where filed_by='facilities' and service_category='Total'
```

- [ ] Right  - [ ] Wrong  - [ ] Question has another reasonable reading
- Notes:

## AN006

What percentage of all disputes closed in Q3 2025 were closed as ineligible? One decimal place.

Answer: **17.883835**

```sql
select 100.0*sum(disputes) filter(closure_reason='Found Ineligible')/sum(disputes) from cms_disputes_closed
     where closed_quarter='2025Q3' and service_category='Total' and closure_reason<>'Total'
```

- [ ] Right  - [ ] Wrong  - [ ] Question has another reasonable reading
- Notes:

## AN007

How many dollars of administrative fees were collected in 2025?

Answer: **513458105.0**

```sql
select sum(dollars) from cms_program_money where item='Administrative Fees Collected' and service_category='Total'
```

- [ ] Right  - [ ] Wrong  - [ ] Question has another reasonable reading
- Notes:

## AN010

How many payment determinations closed in Q1 2025 were default decisions, across all services?

Answer: **107081**

```sql
with d as (
  select distinct 'medical' as svc, closed_quarter, dispute_number, dispute_outcome, default_decision, dispute_type,
         business_days_to_close, idr_entity_fee, plan_type, idr_entity, filed_date, provider_email_domain from medical_lines
  union all
  select distinct 'air', closed_quarter, dispute_number, dispute_outcome, default_decision, dispute_type,
         business_days_to_close, idr_entity_fee, plan_type, idr_entity, filed_date, provider_email_domain from air_lines)
 select count(*) from d where closed_quarter='2025Q1' and default_decision='Yes'
```

- [ ] Right  - [ ] Wrong  - [ ] Question has another reasonable reading
- Notes:

## AN014

Across all services, what was the median number of business days from filing to closing for disputes that got a payment determination in Q4 2025? Count each dispute once.

Answer: **23.0**

```sql
with d as (
  select distinct 'medical' as svc, closed_quarter, dispute_number, dispute_outcome, default_decision, dispute_type,
         business_days_to_close, idr_entity_fee, plan_type, idr_entity, filed_date, provider_email_domain from medical_lines
  union all
  select distinct 'air', closed_quarter, dispute_number, dispute_outcome, default_decision, dispute_type,
         business_days_to_close, idr_entity_fee, plan_type, idr_entity, filed_date, provider_email_domain from air_lines)
 select median(business_days_to_close) from d where closed_quarter='2025Q4'
```

- [ ] Right  - [ ] Wrong  - [ ] Question has another reasonable reading
- Notes:

## AN017

How many dollars did the federal government spend running the dispute process in the second half of 2025?

Answer: **29459467.0**

```sql
select sum(dollars) from cms_program_money where item='Federal Expenditures' and quarter in ('2025Q3','2025Q4') and service_category='Total'
```

- [ ] Right  - [ ] Wrong  - [ ] Question has another reasonable reading
- Notes:

## AN019

How many disputes were filed for services in Texas during 2025, across all services?

Answer: **980792**

```sql
select sum(disputes) from cms_disputes_filed_by_state where state='Texas' and service_category='Total'
```

- [ ] Right  - [ ] Wrong  - [ ] Question has another reasonable reading
- Notes:

## AN023

What percentage of payment determinations closed in Q1 2025 were default decisions, across all services? One decimal place.

Answer: **22.967715**

```sql
with d as (
  select distinct 'medical' as svc, closed_quarter, dispute_number, dispute_outcome, default_decision, dispute_type,
         business_days_to_close, idr_entity_fee, plan_type, idr_entity, filed_date, provider_email_domain from medical_lines
  union all
  select distinct 'air', closed_quarter, dispute_number, dispute_outcome, default_decision, dispute_type,
         business_days_to_close, idr_entity_fee, plan_type, idr_entity, filed_date, provider_email_domain from air_lines)
 select 100.0*avg((default_decision='Yes')::int) from d where closed_quarter='2025Q1'
```

- [ ] Right  - [ ] Wrong  - [ ] Question has another reasonable reading
- Notes:

## AN025

What was the average IDR entity fee per dispute, in dollars, for payment determinations closed in Q4 2025, across all services?

Answer: **544.493276**

```sql
with d as (
  select distinct 'medical' as svc, closed_quarter, dispute_number, dispute_outcome, default_decision, dispute_type,
         business_days_to_close, idr_entity_fee, plan_type, idr_entity, filed_date, provider_email_domain from medical_lines
  union all
  select distinct 'air', closed_quarter, dispute_number, dispute_outcome, default_decision, dispute_type,
         business_days_to_close, idr_entity_fee, plan_type, idr_entity, filed_date, provider_email_domain from air_lines)
 select avg(idr_entity_fee) from d where closed_quarter='2025Q4'
```

- [ ] Right  - [ ] Wrong  - [ ] Question has another reasonable reading
- Notes:

## AN031

For emergency and non-emergency line items closed in Q4 2025, what was the median prevailing offer as a multiple of the QPA? Two decimal places.

Answer: **3.98**

```sql
select median(prevailing_offer_x_qpa) from medical_lines where closed_quarter='2025Q4'
```

- [ ] Right  - [ ] Wrong  - [ ] Question has another reasonable reading
- Notes:

## AN033

Of the disputes that got a payment determination in Q4 2025, how many had been filed before October 1, 2025, across all services?

Answer: **247746**

```sql
with d as (
  select distinct 'medical' as svc, closed_quarter, dispute_number, dispute_outcome, default_decision, dispute_type,
         business_days_to_close, idr_entity_fee, plan_type, idr_entity, filed_date, provider_email_domain from medical_lines
  union all
  select distinct 'air', closed_quarter, dispute_number, dispute_outcome, default_decision, dispute_type,
         business_days_to_close, idr_entity_fee, plan_type, idr_entity, filed_date, provider_email_domain from air_lines)
 select count(*) from d where closed_quarter='2025Q4' and filed_date < date '2025-10-01'
```

- [ ] Right  - [ ] Wrong  - [ ] Question has another reasonable reading
- Notes:

## AN048

What percentage of emergency and non-emergency payment determinations closed in Q4 2025 involved a provider represented through the halomd.com email domain? One decimal place.

Answer: **19.971383**

```sql
select 100.0*count(distinct dispute_number) filter(lower(provider_email_domain)='halomd.com')/count(distinct dispute_number) from medical_lines where closed_quarter='2025Q4'
```

- [ ] Right  - [ ] Wrong  - [ ] Question has another reasonable reading
- Notes:

## AN051

How many different disputes got a payment determination at any point in 2025, across all services? Count a dispute once even if it was reopened and closed again in a later quarter.

Answer: **2225185**

```sql
with d as (
  select distinct 'medical' as svc, closed_quarter, dispute_number, dispute_outcome, default_decision, dispute_type,
         business_days_to_close, idr_entity_fee, plan_type, idr_entity, filed_date, provider_email_domain from medical_lines
  union all
  select distinct 'air', closed_quarter, dispute_number, dispute_outcome, default_decision, dispute_type,
         business_days_to_close, idr_entity_fee, plan_type, idr_entity, filed_date, provider_email_domain from air_lines)
 select count(distinct dispute_number) from d
```

- [ ] Right  - [ ] Wrong  - [ ] Question has another reasonable reading
- Notes:

## AN054

Across all services, how many business days did the slowest 10% of disputes take at minimum, that is, the 90th percentile of business days from filing to closing, for payment determinations closed in Q4 2025? Count each dispute once.

Answer: **68.0**

```sql
with d as (
  select distinct 'medical' as svc, closed_quarter, dispute_number, dispute_outcome, default_decision, dispute_type,
         business_days_to_close, idr_entity_fee, plan_type, idr_entity, filed_date, provider_email_domain from medical_lines
  union all
  select distinct 'air', closed_quarter, dispute_number, dispute_outcome, default_decision, dispute_type,
         business_days_to_close, idr_entity_fee, plan_type, idr_entity, filed_date, provider_email_domain from air_lines)
 select quantile_cont(business_days_to_close, 0.9) from d where closed_quarter='2025Q4'
```

- [ ] Right  - [ ] Wrong  - [ ] Question has another reasonable reading
- Notes:

## AN059

In Q4 2025, how many disputes were closed for any reason for every 100 disputes filed in the same quarter? One decimal place.

Answer: **96.235666**

```sql
select 100.0*(select disputes from cms_disputes_closed where closed_quarter='2025Q4' and closure_reason='Total' and service_category='Total')/(select disputes from cms_disputes_filed where filed_quarter='2025Q4' and filed_by='Total' and service_category='Total')
```

- [ ] Right  - [ ] Wrong  - [ ] Question has another reasonable reading
- Notes:
