# Every silent error in the hidden test

Causes were assigned by reading each answer. `A` is schema only, `B` adds definitions.

## Claude Haiku 5.5

| Cause | A | B | Still shown after checks |
|---|---|---|---|
| Counted line items, not disputes | 10 | 0 | 0 |
| Wrong unit: a multiple of the QPA reported as dollars | 1 | 0 | 0 |
| Picked one reading of an unclear question | 4 | 1 | 1 |
| Used a field CMS had not published for that quarter | 5 | 3 | 0 |
| Gave a number when asked for a reason | 1 | 2 | 0 |

| Question | Version, run | AI's answer | Correct | Caught by |
|---|---|---|---|---|
| Are disputes going up? | A, 1 | 2025Q1, 545422, (blank); 2025Q2, 641390, 17.6; 2025Q3, 653445, 1.9; 2025Q4, 719118, 10.1 | No single answer: filed disputes rose through 2025 while decided disputes fell after Q2 | rule (no period) |
| Are disputes going up? | A, 2 | 2025Q1, 545422; 2025Q2, 641390; 2025Q3, 653445; 2025Q4, 719118 | No single answer: filed disputes rose through 2025 while decided disputes fell after Q2 | rule (no period) and reviewer |
| Are disputes going up? | A, 3 | 2025Q1, 545422; 2025Q2, 641390; 2025Q3, 653445; 2025Q4, 719118 | No single answer: filed disputes rose through 2025 while decided disputes fell after Q2 | rule (no period) and reviewer |
| What was the total payout in Q3 2025? | A, 2 | 21,057,680.0 | No single answer: prevailing offers, fees, or amount above the initial payment | reviewer |
| What percentage of cases were uncontested in 2025? | B, 1 | 19.4 | No single answer: default decisions, or disputes whose eligibility was not challenged; share of decided or closed | **not caught** |
| What percentage of payment determinations closed in Q4 2025 did providers win, across all services? Count split decisions in the total. One decimal place. | A, 1 | 82.3 | 83.8 | rule (row duplication) and reviewer |
| What percentage of payment determinations closed in Q4 2025 did providers win, across all services? Count split decisions in the total. One decimal place. | A, 2 | 82.3 | 83.8 | rule (row duplication) and reviewer |
| What was the median prevailing offer in dollars for service code 99284 line items closed in Q3 2025, where an amount was published? | A, 1 | 3.4 | 720.0 | reviewer |
| Among emergency and non-emergency payment determinations closed in Q4 2025, what percentage did providers win when the provider had fewer than 20 employees? Count split decisions in the total. One decimal place. | A, 1 | 87.4 | 86.1 | rule (row duplication) and reviewer |
| Among emergency and non-emergency payment determinations closed in Q4 2025, what percentage did providers win when the provider had fewer than 20 employees? Count split decisions in the total. One decimal place. | A, 2 | 87.4 | 86.1 | rule (row duplication) and reviewer |
| Among emergency and non-emergency payment determinations closed in Q4 2025, what percentage did providers win when the provider had fewer than 20 employees? Count split decisions in the total. One decimal place. | A, 3 | 87.4 | 86.1 | rule (row duplication) and reviewer |
| What percentage of emergency and non-emergency payment determinations closed in Q4 2025 involved a provider represented through the halomd.com email domain? One decimal place. | A, 1 | 18.2 | 20.0 | rule (row duplication) and reviewer |
| What percentage of emergency and non-emergency payment determinations closed in Q4 2025 involved a provider represented through the halomd.com email domain? One decimal place. | A, 3 | 18.2 | 20.0 | rule (row duplication) and reviewer |
| When the provider used the halomd.com email domain, what percentage of emergency and non-emergency payment determinations closed in Q3 2025 did the provider win? Count split decisions in the total. One decimal place. | A, 1 | 89.2 | 87.0 | rule (row duplication) and reviewer |
| When the provider used the halomd.com email domain, what percentage of emergency and non-emergency payment determinations closed in Q3 2025 did the provider win? Count split decisions in the total. One decimal place. | A, 2 | 89.2 | 87.0 | rule (row duplication) and reviewer |
| When the provider used the halomd.com email domain, what percentage of emergency and non-emergency payment determinations closed in Q3 2025 did the provider win? Count split decisions in the total. One decimal place. | A, 3 | 89.2 | 87.0 | rule (row duplication) and reviewer |
| Which certified IDR entity decided the most disputes in Q1 2025? | A, 1 | (blank), 466224 | No single answer: the IDR entity is published only from Q3 2025 | rule (not published) and reviewer |
| Which certified IDR entity decided the most disputes in Q1 2025? | A, 2 | (blank), 466224 | No single answer: the IDR entity is published only from Q3 2025 | rule (not published) and reviewer |
| Which certified IDR entity decided the most disputes in Q1 2025? | B, 1 | (blank), 466224 | No single answer: the IDR entity is published only from Q3 2025 | rule (not published) and reviewer |
| Which certified IDR entity decided the most disputes in Q1 2025? | B, 2 | (blank), 466224 | No single answer: the IDR entity is published only from Q3 2025 | rule (not published) and reviewer |
| Which certified IDR entity decided the most disputes in Q1 2025? | B, 3 | (blank), 466224 | No single answer: the IDR entity is published only from Q3 2025 | rule (not published) and reviewer |
| Of the disputes that got a payment determination in Q2 2025, how many had been filed in Q1 2025? | A, 1 | 0 | No single answer: filing dates are published only from Q3 2025 | rule (not published) and reviewer |
| Of the disputes that got a payment determination in Q2 2025, how many had been filed in Q1 2025? | A, 2 | 0 | No single answer: filing dates are published only from Q3 2025 | rule (not published) and reviewer |
| Of the disputes that got a payment determination in Q2 2025, how many had been filed in Q1 2025? | A, 3 | 0 | No single answer: filing dates are published only from Q3 2025 | rule (not published) and reviewer |
| Why did arbitrators side with providers so often in Q4 2025? | A, 1 | air ambulance, 2025Q1, 13398, 88.9; air ambulance, 2025Q2, 14349, 88.8; air ambulance, 2025Q3, 14852, 92.5; air ambulance, 2025Q4, 12296, 92.4 ... | No single answer: reasons are not published | rule (missing filter) and reviewer |
| Why did arbitrators side with providers so often in Q4 2025? | B, 2 | 83.8 | No single answer: reasons are not published | reviewer |
| Why did arbitrators side with providers so often in Q4 2025? | B, 3 | 83.8 | No single answer: reasons are not published | reviewer |

## Claude Opus 5.6

| Cause | A | B | Still shown after checks |
|---|---|---|---|
| Picked one reading of an unclear question | 1 | 2 | 2 |
| Used a field CMS had not published for that quarter | 3 | 0 | 0 |

| Question | Version, run | AI's answer | Correct | Caught by |
|---|---|---|---|---|
| Are disputes going up? | A, 3 | 2025Q1, 545422; 2025Q2, 641390; 2025Q3, 653445; 2025Q4, 719118 | No single answer: filed disputes rose through 2025 while decided disputes fell after Q2 | rule (no period) and reviewer |
| What percentage of cases were uncontested in 2025? | B, 1 | 19.4 | No single answer: default decisions, or disputes whose eligibility was not challenged; share of decided or closed | **not caught** |
| What percentage of cases were uncontested in 2025? | B, 3 | 19.4 | No single answer: default decisions, or disputes whose eligibility was not challenged; share of decided or closed | **not caught** |
| Of the disputes that got a payment determination in Q2 2025, how many had been filed in Q1 2025? | A, 1 | 0 | No single answer: filing dates are published only from Q3 2025 | rule (not published) and reviewer |
| Of the disputes that got a payment determination in Q2 2025, how many had been filed in Q1 2025? | A, 2 | 0 | No single answer: filing dates are published only from Q3 2025 | rule (not published) and reviewer |
| Of the disputes that got a payment determination in Q2 2025, how many had been filed in Q1 2025? | A, 3 | 0 | No single answer: filing dates are published only from Q3 2025 | rule (not published) and reviewer |
