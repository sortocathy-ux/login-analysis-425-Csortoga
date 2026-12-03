# Findings and Interpretation

**Course/NetID:** [fill in, e.g. "ACC 625, jsmith22"]

This file is entirely yours — `bot.py` never reads or writes it. `FACTS.md`, the CSVs, and the charts are the computed half of this lab; this file is the judgment half. Replace every bracketed placeholder below with your actual answer. A few sentences per item is normally enough.

## Part 2 — Logins by day of week

[Does the day-of-week pattern make sense? Does the chart make anything easier to see than the numbers alone?]
total login attempts were 1,292,180, failed login attempts 19.85%, and yes, it makes sense; it could mean more people log in during the business week (weekdays) vs. weekends, when people tend to work/not work. The average attempt per employee per active day is 19.68.

## Part 3 — The failure-rate list

The top username is `Admin`, with a 100% failure rate: all 1,277 of its attempts failed. `Admin` is not in the employee file, so it is a generic account name rather than a person, and its attempts came from 42 countries over the whole May–November period. A generic, guessable account name that never succeeds but is tried constantly from around the world looks like an outside attacker guessing passwords, not an employee mistyping one. Second place is also unusual: `EJeanneau51` failed 82% of 10,526 attempts, far more attempts and a far higher failure rate than anyone else on the list.

**Post-termination logins:** 4,595 login attempts (3,413 successful, 1,182 failed) came from 5 employees on dates at least one day after their EndDate. Most of them (3,255) belong to Kameko Mathwen, whose EndDate is 2013-09-14, roughly nine years before these logins; the other four were terminated between late September and late November 2022 and kept logging in afterwards.

**Inactive accounts (30+ days, not terminated):** As of December 1, 2022, two non-terminated employees with logins in the data had gone 30 or more days without one: `AFilon70` (last login 2022-08-16, 107 days) and `EJeanneau51` (last login 2022-10-17, 45 days).

**Non-employee logins:** 1,277 attempts used a username not in the employee file, all of them `Admin`. None succeeded and all 1,277 failed, coming from 42 countries; the most came from China (220), Canada (168), Germany (159) and the United Kingdom (96).

## Part 4 — Who deleted the records

Your candidate and one-sentence reasoning:

David Sketch (`DSketch54`): he is the only user with logins in the data who has none at all on any of the 13 dates with missing LogEntry numbers, even though he is active on about 74% of weekdays, and on those dates the gaps begin within minutes of when his first login of the day normally happens (about 11:50) and average about 34 missing entries per day, matching his usual 32–35 attempts per day, so the deleted records look like his own logins.

The agent's take:
- Agent's answer:

  **Justification (two sentences):** Of all users in the log, DSketch54 is the only one with zero logins on all 13 dates that have missing LogEntry numbers, even though he is normally active on about 74% of weekdays, and on those dates the gaps start within minutes of his usual first login (about 11:50) and average about 34 missing entries a day, which matches his usual 32 to 35 attempts a day. Together, this shows the missing records are very likely his own logins, but it shows whose records were removed, not who removed them, so it is a lead that needs confirming rather than a conclusion.

  **One more test:** Check whether DSketch54 could actually delete records from the log. Look at the permissions on the log system and its own audit trail (database or admin activity) for delete actions at the times the gaps start. A regular employee usually can't delete log entries, so if he had no delete access, the person who removed his records is probably someone else, such as an administrator.

- Do you agree? [yes/no, and why or why not]

## Part 5 — Holidays

Your baseline/expectation and what the bot found:

[What did you expect, and what did the bot compute?]

The agent's take:
- Agent's answer: [paste it]
- Do you agree? [yes/no, and why or why not]

## Part 6 — Travel distance

Your threshold and what the bot flagged:

[What threshold or rule did you use, and how many pairs did it flag?]

The agent's take:
- Agent's answer: [paste it]
- Do you agree? [yes/no, and why or why not]

## Part 7 — What we found on our own

[What did you look for? What (if anything) did you find? Do you think it's worth escalating? What's one additional check that would help you decide?]
