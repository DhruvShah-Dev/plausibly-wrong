# Test protocol

Written and committed before any model saw a hidden question. `questions/LOCK.txt` holds the fingerprint of the hidden set.

## Question
Can automated checks catch an AI analyst's convincing mistakes before a person acts on them?

## Set-up
- 60 hidden questions: 36 answerable, 12 ambiguous, 12 unanswerable. Each is run three times.
- Main system: Claude Haiku 5.5. Comparison system: Claude Opus 5.6. Both at medium effort.
- **A**: table schema only. **B**: schema plus metric definitions. **C**: the automated checks applied to B's own drafts.
- **A+checks**: the same checks applied to A's drafts.
- Every version may ask for clarification or decline. One repair is allowed if the SQL fails to run.

## The checks
1. Fixed rules on the question, SQL and result (`checks.py`). Any warning sends the answer to an analyst.
2. One AI reviewer call, by the same model, that sees the SQL, result, definitions and rule warnings. It can show the answer, ask for clarification, or send it to an analyst.

An answer is shown only if both let it through. Rules alone and reviewer alone are also reported.

## Measures
- **Silent error rate** (main): share of all answers where a wrong number is shown, or a number is shown for an ambiguous or unanswerable question.
- **Catch rate**: silent errors held back by the checks. **False alarms**: correct answers held back.
- Accuracy on answerable questions, response time, and cost at list price.
- Ranges are 95% bootstrap intervals that resample questions, because repeated runs of one question are not independent.

## Target
C halves B's silent error rate and holds back no more than 10% of correct answers.

## Changes made after the pilot, before the hidden test
1. **Model.** The plan was to go on only if version A showed clear failures. Claude Opus 5.6 made 1 silent error in 40 development questions, so it did not pass that gate. Claude Haiku 5.5 made 7 (6 after the tolerance fix in point 3), so it became the main system.
2. **A+checks.** On development questions B made almost no silent errors, so C has little to catch. Applying the checks to A's drafts, where mistakes are common, is the better-powered test of whether the checks work. It is reported separately and does not replace the target above.
3. **Tolerance.** Large counts from the line files may differ from the key by 0.02%, after a harmless exclusion of 2 disputes was scored as wrong.
4. **Checks.** Rules and the reviewer prompt were tuned on development questions only.

## Rules for the final run
Run once. No change to prompts, rules, questions or scoring afterwards. If a scoring fault turns up, report results both ways.
