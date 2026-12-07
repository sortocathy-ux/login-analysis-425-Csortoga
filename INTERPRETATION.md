# Findings and Interpretation

**Course/NetID:** 425, csortoga

This file is entirely yours — `bot.py` never reads or writes it. `FACTS.md`, the CSVs, and the charts are the computed half of this lab; this file is the judgment half. Replace every bracketed placeholder below with your actual answer. A few sentences per item is normally enough.

## Part 2 — Logins by day of week

Total login attempts were 1,292,180; failed login attempts were 19.85%, and yes, it makes sense: it could mean more people log in during the business week (weekdays) vs. weekends, when people tend to work/not work. The average attempt per employee per active day is 19.68. The chart makes it easier to see the weekend drop at a glance and that weekdays are pretty level. 

## Part 3 — The failure-rate list

[What did you notice at the very top of the username failure-rate ranking, and why is it suspicious?]

**Post-termination logins:** [A sentence or two describing what you found.]

**Inactive accounts (30+ days, not terminated):** [A sentence or two describing what you found.]

**Non-employee logins:** [A sentence or two describing what you found.]

## Part 4 — Who deleted the records

Your candidate and one-sentence reasoning:

[Your answer and reasoning.]

The agent's take:
- Agent's answer:

  **Justification (two sentences):** Of all users in the log, DSketch54 is the only one with zero logins on all 13 dates that have missing LogEntry numbers, even though he is normally active on about 74% of weekdays, and on those dates the gaps start within minutes of his usual first login (about 11:50) and average about 34 missing entries a day, which matches his usual 32 to 35 attempts a day. Together, this shows the missing records are very likely his own logins, but it shows whose records were removed, not who removed them, so it is a lead that needs confirming rather than a conclusion.

  **One more test:** Check whether DSketch54 could actually delete records from the log. Look at the permissions on the log system and its own audit trail (database or admin activity) for delete actions at the times the gaps start. A regular employee usually can't delete log entries, so if he had no delete access, the person who removed his records is probably someone else, such as an administrator.

- Do you agree? [yes/no, and why or why not]

## Part 5 — Holidays

Your baseline/expectation and what the bot found:

[What did you expect, and what did the bot compute?]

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
- Agent's answer:

  **What separates a real flag from an explainable one**

  Worth investigating:

  * The locations are precise, not generic placeholders.
  * The implied speed is impossible, for example more than 200 mph over an overnight gap.
  * The same two places repeat over weeks or months, which rules out one-off travel.
  * The IP addresses in each place are stable, which points to real devices or people there, not a VPN that changes.
  * Failures or odd hours show up alongside the pattern.

  Probably explainable:

  * One end is the generic point (38.0, -97.0), which is the center of the U.S. This is a default location, not a real one.
  * The other end is the same IP block every time, and it looks like an office or campus network.
  * The other IP is a mobile carrier address, and the flag only appears across an overnight gap.
  * A long gap, such as a weekend, leaves enough time to travel.

  **Three calls**

  1. DGrose49, May 25 to 26: explainable. The first end is the placeholder (38.0, -97.0). The second end's coordinates are in Illinois even though the state says Kansas, which shows the location data is unreliable. The 104.145.127.x block shows up on all 20 of the Kansas-labeled flags, across five different users, and the other ends are mobile carrier addresses. The 492 miles is an artifact of the placeholder, so I'd close this, and the rest of the Kansas group (FTrask86, GSparsholt49, HGrimestone38, RCorbridge23) with it.
  2. MPiddlesden66, June 16 to 17: investigate. She logged in from Illinois at 23:46, then from California at 07:53 the next morning. That is 1,782 miles in 8 hours, an implied 219 mph with no time to sleep. The coordinates are precise, not placeholders. This also isn't a one-off, since her account flips between the two places in about 49 flagged pairs from May to November. The second login was also a failure. Someone is likely sharing or has stolen her credentials, unless HR can confirm she works from both places.
  3. MPiddlesden66, Nov 12 to 14: explainable on its own. The gap is 32.5 hours, from a Saturday night to a Monday morning, so a weekend flight is plausible. This shows why I'd judge the pattern and not each pair. Pairs like this one are fine alone, but they sit inside the same alternating pattern, so they don't clear her.

  Her Thanksgiving login (Nov 23 to 24, 19:14 from Illinois) is also worth a look, since only 124 users logged in that holiday.

  To close out the Piddlesden case, I'd check with HR whether she has two work locations or a remote arrangement, and compare device or browser details between the two sets of IPs.
- Do you agree? [yes/no, and why or why not]

## Part 7 — What we found on our own

[What did you look for? What (if anything) did you find? Do you think it's worth escalating? What's one additional check that would help you decide?]
