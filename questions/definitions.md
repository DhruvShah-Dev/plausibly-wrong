# Metric definitions

Based on the CMS data dictionary and general information documents for the 2025 Federal IDR files.

## What each table holds
- `medical_lines` (emergency and non-emergency services) and `air_lines` (air ambulance): one row per **line item** in a dispute that got a payment determination. "All services" means both tables.
- `offer_lines`: dollar amounts, one row per line item, both services. CMS publishes it **without** a dispute number, provider name or plan name, so it cannot be joined to the other line tables.
- `cms_...` tables: official CMS counts and dollars. They include `Total` rows. Never add a `Total` row to its parts.

## Counting
- **Payment determination** (a "decided" dispute): one per `dispute_number`, not per row. A batched dispute has many rows.
- A dispute that was reopened can appear in more than one `closed_quarter`. Within a single quarter, count it once. For a longer period, count it once overall.
- **Dispute-level columns** repeat on every row of the dispute: outcome, default decision, dispute type, days to close, IDR entity fee, plan type, provider size, names, IDR entity, filing date. Reduce to one row per dispute before counting, adding or averaging them.
- **Line-level columns**: service code, state, offer selected, offers relative to QPA.

## Metrics
- **Provider win rate**: disputes with `dispute_outcome` in favor of the provider, divided by all payment determinations, including split and default decisions.
- **Default decision rate**: disputes with `default_decision = 'Yes'` divided by all payment determinations.
- **Ineligible rate**: disputes closed as `Found Ineligible` divided by all closed disputes.
- **Line-item selection rate**: line items where the provider's offer was selected, divided by line items where any offer was selected. Component items have no selection (`N/A`).
- **Offer relative to QPA**: a multiple. 1.5 means 150% of the QPA.

## Timing
- **Filed** counts use the quarter the dispute was started: `cms_disputes_filed...` tables, or `filed_date`.
- **Closed** and **decided** counts use the quarter the dispute was closed: `closed_quarter`. Closed also includes ineligible and other closures; decided does not.
- The line tables hold only decided disputes, so they cannot give the number of disputes filed.
- `filed_date`, `idr_entity`, `initial_payment`, `cost_sharing` and `year_of_service` are published only from 2025Q3. They are NULL for 2025Q1 and 2025Q2.

## Missing values
- `N/R` means not reported and `N/A` means not applicable. Missing amounts are NULL. `qpa_status` says why a QPA is missing.

## Unclear questions
Several everyday words have more than one accepted meaning here, and the numbers differ a lot. "Disputes" may mean filed, closed or decided. "Cost", "award" and "success" have no single definition. If a question leaves the measure or the period open, ask.
