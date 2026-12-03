# Findings and Interpretation

**Course/NetID:** [fill in, e.g. "ACC 625, jsmith22"]

This file is entirely yours — `bot.py` never reads or writes it. `FACTS.md`, the CSVs, and the charts are the computed half of this lab; this file is the judgment half. Replace every bracketed placeholder below with your actual answer. A few sentences per item is normally enough.

## Part 2 — Logins by day of week

Total login attempts were 1,292,180; failed login attempts were 19.85%, and yes, it makes sense: it could mean more people log in during the business week (weekdays) vs. weekends, when people tend to work/not work. The average attempt per employee per active day is 19.68. The chart makes it easier to see the weekend drop at a glance and that weekdays are pretty level. 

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

Because the company is closed on these four holidays, I expected far fewer logins than on an ordinary working day. My baseline was the average number of login attempts on the same weekday from May to November 2022, leaving out the holidays themselves (ordinary Mondays for Memorial Day, Independence Day and Labor Day; ordinary Thursdays for Thanksgiving).

The bot found Memorial Day 164 logins, Labor Day 169 and Thanksgiving 180, each about 2% of a baseline of roughly 8,000–8,100. Independence Day had 8,533 logins, 105.41% of its baseline of 8,095, and 8,458 of them failed. The breakdown showed 8,444 of those failures were against one account, `EJeanneau51`, from 100 IP addresses in North Korea (175.45.176.x) between 04:11 and 06:31. None of those IPs ever logged in successfully, but `EJeanneau51` itself logged in successfully at 08:24 that morning from Illinois. There were no missing LogEntry numbers on July 4.

The agent's take:
- Agent's answer:

  Independence Day (July 4, 2022) is the odd one. It had 8,533 logins, about 105% of the baseline of roughly 8,095 a day, while the other three holidays sat near 2% of baseline (164 to 180 logins).

  The strange part is that almost all of them failed: 8,458 failures against only 75 successes, from just 73 unique users. The 75 successes and 73 users look like a normal holiday. So the extra volume is a flood of failed attempts, not people working.

  What I'd investigate:

  1. Who and where the failures came from. Check the IP addresses, countries and states. A handful of IPs, or foreign locations, would point to an outside attack.
  2. Which usernames were targeted. One account hit thousands of times suggests a password-guessing attack. Many different usernames, each tried a few times, suggests password spraying. Also check whether the names were real employees, former employees (using EndDate) or made-up names.
  3. The timing. Look at failures by hour. A steady stream or a short burst points to a script, not people.
  4. Any success after the failures. See whether any of the 75 successes came from the same IPs or accounts that had many failures. That would mean someone got in.
  5. Missing LogEntry numbers. Check for gaps on that date, since this ties back to your deletion question.
  6. Non-attack explanations. Look for a system issue, such as a broken single sign-on or a locked-out service account retrying over and over.

- Do you agree? [yes/no, and why or why not]

## Part 6 — Travel distance

Your threshold and what the bot flagged:

[What threshold or rule did you use, and how many pairs did it flag?]

The agent's take:
- Agent's answer: [paste it]
- Do you agree? [yes/no, and why or why not]

## Part 7 — What we found on our own

[What did you look for? What (if anything) did you find? Do you think it's worth escalating? What's one additional check that would help you decide?]
