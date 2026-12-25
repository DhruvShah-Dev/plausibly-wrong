# Two-minute video script

**0:00 The problem.** On screen: the "total payout" example in the demo.
"A manager asks an AI what the total payout was in Q3. It says 21 million dollars. The query ran and the number looks fine. But that is what the government spent running the process. Nobody would notice."

**0:20 The question.** On screen: title of the results page.
"I wanted to know how often this happens, and whether automated checks can stop it before someone acts on it."

**0:35 The test.** On screen: the flow diagram in the README.
"I used 5.7 million lines of public payment-dispute data and wrote 100 questions. Some have an answer. Some are vague. Some can't be answered at all. I solved every answerable one twice, and hid 60 for one final test."

**0:55 The result.** On screen: the bar chart.
"With only the table layout, a small model showed a wrong number 12 percent of the time. Written definitions cut that to 3 percent. Checks cut it to under 1 percent, and blocked no correct answers."

**1:15 One catch, live.** On screen: demo, Haiku, version A, the halomd.com question.
"Here the AI says 89 percent. The right answer is 87. It counted line items instead of disputes. The rule spots that and sends it to an analyst."

**1:35 What I would not claim.** On screen: the "What this shows" section.
"The last step, from 3 percent to under 1, rests on only a few questions, so I call it promising, not proven. And a larger model barely needed the checks."

**1:50 The takeaway.**
"Write your definitions down first. Then add checks for what is left."
