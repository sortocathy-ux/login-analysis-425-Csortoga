# Findings and Interpretation

**Course/NetID:** 425, csortoga

This file is entirely yours — `bot.py` never reads or writes it. `FACTS.md`, the CSVs, and the charts are the computed half of this lab; this file is the judgment half. Replace every bracketed placeholder below with your actual answer. A few sentences per item is normally enough.

## Part 2 — Logins by day of week

Yes, the pattern makes sense. Weekdays each have about 232,000-252,000 login attempts, while Saturday has about 60,000 and Sunday 22,000. That fits a normal Monday-Friday work week. 

This chart makes the weekend drop obvious at a glance, and it shows the five weekdays are almost equal, which is hard to see from the numbers alone. 

## Part 3 — The failure-rate list

The top username is Admin, with a 100% failure rate (1,277 of 1,277 attempts failed). From what I could tell, it isn't a real employee since it never succeeded, and the attempts came from 42 countries. It's likely that the outsider was guessing passwords on a generic account name. 

The second most suspicious user name is EJeanneau51 since 82% of 10,526 attempts failed. 

**Post-termination logins:** As for post-termination logins: 5 former employees had 4,595 login attempts (3,413 successful) after their termination date. Most (3,255) belong to Kameko Mathwen, who left back in 2013. 

**Inactive accounts (30+ days, not terminated):** Two current employees had not logged in for 30+ days as of December 1, 2022: AFilon70 (107 days) and EJeanneau51 (45 days). 

**Non-employee logins:** 1,277 attempts used a username not in the employee file. All of them failed under the username Admin. They came from 42 countries, led by China (220), Canada (168) and Germany (159).

## Part 4 — Who deleted the records

Your candidate and one-sentence reasoning:

David Sketch (DSketch54) is my candidate because he is the only one with no logins on any of the 13 days with missing records, even though he normally logs in on most weekdays. On those days the gaps start around the same time he usually logs in, and about as many records are missing as he usually creates, all leading me to assume that the deleted records are his. 

The agent's take:
- Agent's answer:

  **Justification (two sentences):** Of all users in the log, DSketch54 is the only one with zero logins on all 13 dates that have missing LogEntry numbers, even though he is normally active on about 74% of weekdays, and on those dates the gaps start within minutes of his usual first login (about 11:50) and average about 34 missing entries a day, which matches his usual 32 to 35 attempts a day. Together, this shows the missing records are very likely his own logins, but it shows whose records were removed, not who removed them, so it is a lead that needs confirming rather than a conclusion.

  **One more test:** Check whether DSketch54 could actually delete records from the log. Look at the permissions on the log system and its own audit trail (database or admin activity) for delete actions at the times the gaps start. A regular employee usually can't delete log entries, so if he had no delete access, the person who removed his records is probably someone else, such as an administrator.

- Do you agree? I do agree because he is the strongest lead since his timing and volume match his normal activity. However, as the AI agent mentioned, this only shows whose records were deleted, not who deleted them, so the next steps would be to check who had permission to delete log records and then come up with the final verdict. 

## Part 5 — Holidays

Your baseline/expectation and what the bot found:

I expected far fewer logins on holidays because the company is closed. To do the analysis, I compared each holiday with the average for the same weekday. When doing this, I found that Memorial Day (164), Labor Day (169), and Thanksgiving (180) were each about 2% of normal. Independence Day, however, had 8,533 attempts, more than a normal Monday, and almost all attempts failed. The breakdown showed 8,444 failed attempts on one account (EJeanneau51) from North Korea between 4 and 6:30 a.m. That account then logged in successfully at 8:24 a.m. from Illinois. 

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

- Do you agree? I do agree with the agent because it is clear that Independence Day ( July 4th) is an outlier and doesn't fit into the regular pattern that holidays correlate with fewer login attempts. I could also confirm that the attack targeted one account and that that one account eventually logged in a few hours after, so it would be helpful to confirm with the employee as to whether the 8:24 a.m. attempt was really them. 

## Part 6 — Travel distance

Your threshold and what the bot flagged:

I measured the distance between each user's back-to-back U.S. logins and divided it up by the time between them to get a speed. I flagged any pair faster than 50 mph on straight-line distance with the assumption that roads are longer than a straight line, and highway speed limits are typically at or below 70 mph. I also factored in that long rides tend to include pit stops, trips to gas stations and other miscellaneous stops that occur along the way, so with this all in mind, a realistic straight-line drive should average around 40-50 mph. I would assume that anything faster than that is unrealistic or inaccurate because that would indicate that the person flew or sped the entire way. 

Using this calculation, 73 pairs across 6 users were flagged, and 0 of them were on the same day. 49 belong to MPiddlesden66, who switches between Illinois and California overnight repeatedly. The remaining 24 come from 5 users where one location is a fake "center of the U.S." placeholder point in Kansas. 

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
- Do you agree? I agree that the Kansas cases are explained by the placeholder location and that MPiddlesden66 is worth investigating because the pattern repeats for months. However, a small correction worth pointing out is that the agent said 20 flags when in reality (based on my findings) it was actually 24. 
## Part 7 — What we found on our own

I looked for whether accounts get locked after too many wrong passwords get input by counting how many failed attempts in a row each employee made, and whether they got in right after. Additionally, I investigated logins between midnight and 5 a.m. and logins before the employee hire date and found none.

**My Findings** I found that there were 793 times when an employee entered the wrong password 5 or more times in a row, with the longest run at 11 failures. In 698 of those cases (88%), the employees then logged in successfully within 15 minutes. 

Each run of failed attempts came from a single U.S. IP address, and the successful login came from that same address, which means that it's likely it's just employees mistyping their own passwords instead of external attacks. 

However, it is important to note that a normal security setting would lock the account after 5 wrong attempts, and that isn't what is happening here as employees get multiple tries and only a few minutes of space in between runs. If this company had had a more traditional security lockout system in place, then there would have been fewer incorrect attempts permitted in the July 4th incident. 

This discovery is worth escalating since it signals weak control within the company; even if there wasn't a direct attack, the company is at risk of having external parties logging in because of the lack of security and authentication controls. 

**One More Check** After checking POLICY.md, I found that there is no lockout rule in the company policy; it only requires re-authenticating and auto-locking idle machines. So it is important to follow up with IT to ask whether a lockout setting exists in the login system at all, and if so, how many failed attempts it allows. If IT confirms that none exists, recommend adding a lockout rule— such as the standard lock account after 5 failed attempts—in both the policy and the system. 



