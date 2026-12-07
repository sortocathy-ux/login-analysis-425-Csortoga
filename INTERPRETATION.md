# Findings and Interpretation

**Course/NetID:** 425, csortoga

This file is entirely yours — `bot.py` never reads or writes it. `FACTS.md`, the CSVs, and the charts are the computed half of this lab; this file is the judgment half. Replace every bracketed placeholder below with your actual answer. A few sentences per item is normally enough.

## Part 2 — Logins by day of week

Yes, the pattern makes sense. Monday through Friday each have roughly 232,000–252,000 login attempts, while Saturday drops to about 60,000 and Sunday to about 22,000, so about 94% of all attempts happen on weekdays. That fits a company where most people work a normal business week, with a small amount of weekend work. (For context: 1,292,180 total attempts, 19.85% failed, and an average of 19.68 attempts per employee per active day.)

The chart makes two things easier to see than the numbers alone: the sharp drop on the weekend stands out at a glance, and the five weekday bars are almost the same height, which is hard to notice from a list of large six-digit numbers.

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

Using only U.S. logins, I paired each login with the same user's previous U.S. login, measured the straight-line (haversine) distance between the two locations in miles, and divided by the hours between them to get an implied travel speed. My expectation is that nobody can drive faster than about 50 mph averaged over many hours, so a pair is flagged when its implied speed is over 50 mph, meaning the user would have had to fly or the location is wrong.

Out of 1,281,988 consecutive U.S. pairs, the bot flagged **73 pairs across 6 users**, and **0 of them were on the same day** (no user's location ever changes within a single day). 49 of the flags belong to `MPiddlesden66`, who switches between Illinois and Santa Barbara, California (about 1,780 miles) overnight, with implied speeds up to 219 mph. The other 24 belong to five users where one end of the pair is the generic placeholder location (38.0, -97.0) in Kansas, about 490 miles from the other end. No pair would have been impossible by plane.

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

**What I looked for:** whether the system ever locks an account after repeated failed logins. I grouped each employee's back-to-back failed attempts into bursts (no success in between, at most 15 minutes apart) and checked what happened right after each burst, leaving out the `Admin` and North Korean attacks already covered in Parts 3 and 5. I also checked for U.S. logins between midnight and 5 a.m. and for logins dated before an employee's hire date, and found none of either.

**What I found:** 793 bursts of 5 or more failures in a row, across 187 employees, with the longest at 11 failures in a few minutes. 698 of those bursts (88%) ended with a successful login within 15 minutes, usually within about 20 seconds. Combined with Part 5, where `EJeanneau51` took 8,444 failed attempts and still logged in that day, this suggests no account lockout is being enforced. The ordinary bursts themselves look innocent: every one came from a single U.S. IP address, and the success came from the same IP, which looks like employees mistyping their own password rather than an attack.

**Worth escalating?** Yes, as a control weakness rather than an incident. A missing lockout is what let the July 4 attack run thousands of guesses unchecked.

**One additional check:** get the system's configured lockout setting (number of failures and lockout duration) and compare it with POLICY.md, to see whether lockout is turned off or set higher than 11 attempts.
