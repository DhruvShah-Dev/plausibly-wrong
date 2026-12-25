# Plausibly Wrong: testing checks for AI data analysts

[![tests](https://github.com/DhruvShah-Dev/plausibly-wrong/actions/workflows/tests.yml/badge.svg)](https://github.com/DhruvShah-Dev/plausibly-wrong/actions/workflows/tests.yml)
[![Python 3.11](https://img.shields.io/badge/python-3.11-blue.svg)](requirements.txt)
[![DuckDB](https://img.shields.io/badge/database-DuckDB-yellow.svg)](https://duckdb.org)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**Can automated checks catch an AI analyst's convincing mistakes before a person acts on them?**

Business teams increasingly ask AI questions about their data. When the AI misreads a metric, its SQL still runs and returns a believable number, so nobody notices. This project measures how often that happens on public healthcare payment-dispute data, and whether automated checks can stop it without blocking correct answers.

**[See the results page](https://dhruvshah-dev.github.io/plausibly-wrong/)** | [Every failure and its cause](reports/failures.md) | [Test protocol](PROTOCOL.md)

![Bar chart of what the manager was shown. Small model: wrong numbers in 11.7% of answers with the schema only, 0% with checks added, 3.3% with definitions, and 0.6% with definitions and checks. Large model: 2.2%, 0%, 1.1% and 1.1%.](docs/images/results.png)

- **5.7 million** disputed line items from public CMS files, checked against CMS's own published totals
- **100 questions**: 60 answerable, 20 ambiguous, 20 that the data cannot answer
- **60 kept hidden** until the checks were frozen, then tested once

## Results

60 hidden questions, three runs each. 24 of the 60 are ambiguous or cannot be answered, so the right response there is to show no number.

| | What the AI gets | Wrong numbers shown | 95% range | Answerable questions right |
|---|---|---|---|---|
| **Claude Haiku 5.5** (small, main system) | | | | |
| A | Table schema only | 21/180 (11.7%) | 5.0-19.4% | 84/108 (78%) |
| B | A + metric definitions | 6/180 (3.3%) | 0.0-7.8% | 108/108 (100%) |
| **C** | B + automated checks | **1/180 (0.6%)** | 0.0-1.7% | 108/108 (100%) |
| A+checks | A + automated checks | 0/180 (0.0%) | 0 to about 5% | 84/108 (78%) |
| **Claude Opus 5.6** (large, comparison) | | | | |
| A | Table schema only | 4/180 (2.2%) | 0.0-6.1% | 108/108 (100%) |
| B | A + metric definitions | 2/180 (1.1%) | 0.0-3.3% | 108/108 (100%) |
| C | B + automated checks | 2/180 (1.1%) | 0.0-3.3% | 108/108 (100%) |
| A+checks | A + automated checks | 0/180 (0.0%) | 0 to about 5% | 108/108 (100%) |

- **The target was met, but not proven.** C had to halve B's errors and block at most 10% of correct answers. It went from 6 to 1 and blocked none of 108. Those 6 errors came from only 3 questions, 2 of which improved, so this could be luck (sign test by question, p = 0.5). Leaving out one debatable question, where the AI showed a blank name beside a count, the change is 3 to 1.
- **The checks clearly work where mistakes are common.** On version A they held back 21 of 21 wrong answers and 0 of 84 correct ones. Ten questions improved and none got worse (p = 0.002).
- **Definitions did more than checks.** They also made right answers possible. Checks only turn a wrong number into no number: with checks alone, 22% of answerable questions still had no answer.
- **The checks caught nothing in the large model's version B.** Both of its errors were the question below.
- **What slipped through:** "What percentage of cases were uncontested in 2025?" was read as default decisions. The reviewer agreed, because it was using the same definitions.

Zero errors in 180 answers does not mean the true rate is zero. With 60 questions, a rate of up to about 5% could still go unseen (rule of three).

Checks added about 4 seconds for the small model and 2 for the large one. At API list price a checked answer cost about $0.001 with Haiku and $0.02 with Opus.

### Mistakes that looked right

| Question | AI said | Correct | What went wrong |
|---|---|---|---|
| What was the total payout in Q3 2025? | $21,057,680 | No single answer | That is what the government spent running the process |
| Median prevailing offer in dollars for code 99284, Q3 2025? | 3.44 | $720.00 | 3.44 is a multiple of the QPA (the plan's benchmark rate), not dollars |
| When the provider used the halomd.com domain, what percentage did it win in Q3 2025? | 89.2% | 87.0% | Counted line items, so big disputes counted many times |
| Of the disputes decided in Q2 2025, how many were filed in Q1? | 0 | Cannot be known | CMS publishes filing dates only from Q3 |

## How it works

```mermaid
flowchart LR
  Q[Question] --> S[AI writes SQL]
  S --> R[Fixed rules]
  R --> V[AI reviewer]
  V --> A[Show answer]
  V --> C[Ask for clarification]
  R --> H[Send to analyst]
  V --> H
```

1. **Rules** ([checks.py](src/plausibly_wrong/checks.py)) read the question, SQL and result. They look for row duplication, bad joins, missing filters, wrong denominators, double-counted totals, filed/closed mix-ups, unpublished fields, missing periods and counts above the official CMS total.
2. **A reviewer**, the same AI model in a separate call, judges the SQL and result against the definitions.
3. An answer is shown only if both let it through.

![Demo app. The AI's unchecked answer of 82.3 is on the left. On the right, the checks send it to an analyst because the SQL counts line items instead of disputes.](docs/images/demo.png)

*The demo: the AI said 82.3%, the right answer is 83.8%, and the checks stopped it.*

C uses B's own drafts, so the difference between them comes from the checks alone. On version A, rules alone caught 19 of 21 errors, and the reviewer alone caught 20.

## Can the answer key be trusted?

- Every answerable question is solved **twice**, in SQL and in pandas. The build stops if they disagree.
- The loaded data matches [CMS Table 12](https://www.cms.gov/nosurprises/policies-and-resources/reports) exactly for provider wins, plan wins, split decisions and defaults, in all four quarters and both service types. Total disputes differ by at most 6 a quarter. CMS says it leaves a very small number of disputes out of the files.
- **Not done yet:** a second person has not reviewed it. A random sample is ready in [answer_key_review.md](reports/answer_key_review.md).

## Limits

- One person wrote the questions, definitions and checks. The definitions describe the same traps the questions test, so expect less help from real documentation.
- An answer counts as a silent error even if the AI's note hints at the problem, such as "share of line items". A manager would probably miss it, but that is a judgment.
- Many questions spell out what to count ("count each dispute once"). Vaguer everyday questions could produce more mistakes.
- The plan was to go on only if version A clearly failed. Claude Opus 5.6 did not (1 error in 40 development questions), so the smaller model became the main system. This and other changes made before the hidden test are in the [protocol](PROTOCOL.md).
- One dataset, one model family, and one query per question. The AI could not explore the data first.
- No claims are made about medical care.

## Run it

The demo and tests need only this repository:

```bash
pip install -r requirements.txt
streamlit run app.py
python -m pytest -q
```

To rebuild everything (about 4 GB of downloads and 8 GB of disk space):

```bash
export PYTHONPATH=src                                   # PowerShell: $env:PYTHONPATH="src"
python -m plausibly_wrong.fetch                         # download the CMS files
python -m plausibly_wrong.load                          # build the DuckDB database
python -m plausibly_wrong.build_key                     # solve every question twice
python -m plausibly_wrong.run hidden AB 3 claude-haiku-5-5
python -m plausibly_wrong.review hidden claude-haiku-5-5
python -m plausibly_wrong.evaluate hidden claude-haiku-5-5
```

`run` skips answers already saved in `results/`, so move those files first to start fresh. AI calls go through a signed-in [Claude Code](https://claude.com/claude-code), with no API key. Machine-written SQL runs read-only, one SELECT at a time, with file and network access turned off.

## Related work

- [dbt Labs](https://docs.getdbt.com/blog/semantic-layer-vs-text-to-sql-2026) compared a semantic layer with text-to-SQL, so "definitions help" is not a new finding. The question here is what happens to the errors that remain.
- [TrustSQL](https://arxiv.org/abs/2403.15879) scores whether models hold back on questions they cannot answer.
- [Pervasive Annotation Errors Break Text-to-SQL Benchmarks](https://arxiv.org/abs/2601.08778) found errors in more than half of the examples it checked, which is why this key is solved twice.
- [ask-your-db-eval](https://github.com/bgunyel/ask-your-db-eval) counts silent wrong answers on e-commerce data.
- Not related to RavnLab's [Plausible-Wrong Benchmark](https://github.com/ravnlab/ravnlab-eval-harness), which has a similar name.

## Data and license

Code: [MIT](LICENSE). Data: Centers for Medicare & Medicaid Services (2025), Federal IDR Public Use File and Federal IDR Supplemental Tables, retrieved from [cms.gov](https://www.cms.gov/nosurprises/policies-and-resources/reports) and processed by the author. The CMS files are not included here. CMS does not guarantee their accuracy and does not endorse this project. Provider and plan names appear only as published by CMS, and a win rate says nothing about anyone's conduct. This is a demonstration, not legal, financial or medical advice.

**Keywords:** text-to-SQL evaluation, LLM evaluation, AI data analyst, silent errors, SQL guardrails, semantic layer, metric definitions, data quality, healthcare analytics, No Surprises Act, Independent Dispute Resolution (IDR), CMS open data.
