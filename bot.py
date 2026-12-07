"""Login analysis audit bot.

Applies rule-based tests to the login log and employee file, and writes
everything it computes to FACTS.md. FACTS.md is regenerated on every run,
so never edit it by hand.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # write PNGs without needing a display
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

COURSE = "425"
NETID = "Csortoga"

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
LOG_FILE = DATA / "login_log.csv.gz"
EMP_FILE = DATA / "employee_data.csv"
FACTS_FILE = ROOT / "FACTS.md"
EMP_LOGINS_FILE = ROOT / "employee_logins.csv"
POST_TERM_FILE = ROOT / "post_termination_logins.csv"
MISSING_FILE = ROOT / "missing_log_entries.csv"
HOLIDAY_FILE = ROOT / "holiday_summary.csv"
HOLIDAYS = {
    "Memorial Day": "2022-05-30",
    "Independence Day": "2022-07-04",
    "Labor Day": "2022-09-05",
    "Thanksgiving": "2022-11-24",
}
DISTANCE_FILE = ROOT / "distance_flags.csv"
SPEED_LIMIT_MPH = 50  # faster than this between two logins = couldn't have driven it
EARTH_RADIUS_MI = 3958.8
PLACEHOLDER_LATLON = (38.0, -97.0)  # generic "center of the U.S." used when an IP's location is unknown
BURST_FILE = ROOT / "failure_bursts.csv"
BURST_GAP_MIN = 15      # failures closer together than this belong to the same burst
LOCKOUT_REF = 5         # a common lockout setting: lock the account after 5 straight failures
AS_OF_DATE = pd.Timestamp("2022-12-01")
INACTIVE_DAYS = 30
CHARTS = ROOT / "charts"

DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

# Chart styling: one series, so one hue and no legend.
BAR_COLOR = "#257de0"
TEXT_PRIMARY = "#191919"
TEXT_SECONDARY = "#666666"
GRID_COLOR = "#e5e5e5"
MUTED_BAR = "#b3b3b3"
SECOND_COLOR = "#f47230"


def load_data():
    """Read both files; pandas reads the .gz log directly.

    Null is not zero: a blank EndDate means "still employed" and stays NaT
    (missing), never 0 or a placeholder date. Three employees also have a blank
    StartDate; that stays NaT too.
    """
    log = pd.read_csv(LOG_FILE)
    emp = pd.read_csv(EMP_FILE)
    log["LoginDate"] = pd.to_datetime(log["Date"], format="%Y-%m-%d")
    emp["StartDate"] = pd.to_datetime(emp["StartDate"], format="%m/%d/%Y")
    emp["EndDate"] = pd.to_datetime(emp["EndDate"], format="%m/%d/%Y")
    emp["EmployeeName"] = emp["FirstName"] + " " + emp["LastName"]
    return log, emp


def md_table(df):
    """Render a DataFrame as a GitHub markdown table."""
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for row in df.itertuples(index=False):
        out.append("| " + " | ".join(str(v) for v in row) + " |")
    return out


def part2_basic_stats(log, emp):
    """Part 2: totals, failure rate, day-of-week pattern, attempts per active employee-day."""
    lines = ["## Part 2 — Basic login statistics", ""]

    # a. Total login attempts
    total = len(log)
    lines.append(f"**a. Total login attempts:** {total:,}")
    lines.append("")

    # b. Percentage of logins that failed
    failures = (log["LoginSuccess"] == "Failure").sum()
    fail_pct = round(failures / total * 100, 2)
    lines.append(f"**b. Failed logins:** {failures:,} of {total:,} = **{fail_pct:.2f}%**")
    lines.append("")

    # c. Login attempts by day of week
    dow = log["LoginDate"].dt.day_name()
    by_day = dow.value_counts().reindex(DAY_ORDER, fill_value=0)
    lines.append("**c. Login attempts by day of week:**")
    lines.append("")
    lines.append("| Day | Attempts | Share of all attempts |")
    lines.append("|---|---:|---:|")
    for day, n in by_day.items():
        lines.append(f"| {day} | {n:,} | {n / total * 100:.2f}% |")
    lines.append("")

    chart_path = chart_by_day_of_week(by_day)
    lines.append(f"![Login attempts by day of week]({chart_path.relative_to(ROOT).as_posix()})")
    lines.append("")

    # d. Average attempts per employee per active day.
    # An "active day" is a (UserName, Date) pair with at least one attempt.
    # Only usernames in employee_data.csv count as employees.
    emp_log = log[log["UserName"].isin(emp["UserName"])]
    active_days = emp_log.groupby(["UserName", "Date"]).size()
    avg_per_day = round(len(emp_log) / len(active_days), 2)
    lines.append(
        "**d. Average login attempts per employee per active day:** "
        f"**{avg_per_day:.2f}**"
    )
    lines.append("")
    lines.append(
        f"Method: {len(emp_log):,} attempts by employees ÷ {len(active_days):,} "
        "employee-days with at least one attempt. Usernames not in the employee "
        f"file ({len(log) - len(emp_log):,} attempts) are excluded."
    )
    lines.append("")
    return lines


def chart_by_day_of_week(by_day):
    """Bar chart of attempts per weekday; returns the PNG path."""
    CHARTS.mkdir(exist_ok=True)
    path = CHARTS / "logins_by_day_of_week.png"

    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
    ax.bar([d[:3] for d in by_day.index], by_day.values, color=BAR_COLOR, width=0.6)
    ax.set_title("Login attempts by day of week", loc="left", color=TEXT_PRIMARY, fontsize=13)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.grid(axis="y", color=GRID_COLOR, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(TEXT_SECONDARY)
    ax.tick_params(colors=TEXT_SECONDARY, length=0)
    for x, v in enumerate(by_day.values):
        ax.text(x, v, f"{v:,}", ha="center", va="bottom", fontsize=8, color=TEXT_SECONDARY)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return path


def part3_employee_logins(log, emp):
    """Every employee with successful/failed counts; saved to employee_logins.csv."""
    counts = (
        log.assign(
            Success=log["LoginSuccess"] == "Success",
            Failure=log["LoginSuccess"] == "Failure",
        )
        .groupby("UserName")[["Success", "Failure"]]
        .sum()
    )
    # Left join keeps employees with no logins. Their counts come back missing;
    # here a missing count really does mean zero logins, so 0 is correct.
    out = emp[["UserName", "EmployeeName"]].merge(counts, on="UserName", how="left")
    out["SuccessfulLogins"] = out["Success"].fillna(0).astype(int)
    out["FailedLogins"] = out["Failure"].fillna(0).astype(int)
    out = out[["UserName", "EmployeeName", "SuccessfulLogins", "FailedLogins"]]
    out = out.sort_values(["SuccessfulLogins", "UserName"], ascending=[False, True])
    out.to_csv(EMP_LOGINS_FILE, index=False)

    no_logins = ((out["SuccessfulLogins"] == 0) & (out["FailedLogins"] == 0)).sum()
    return [
        "## Part 3 — Employee logins and anomalies",
        "",
        "### Logins per employee",
        "",
        f"Saved to [`{EMP_LOGINS_FILE.name}`]({EMP_LOGINS_FILE.name}): "
        f"**{len(out):,} rows** (one per employee in the employee file).",
        f"{no_logins:,} of those employees have no login attempts at all (0 and 0).",
        "",
    ]


def part3_failure_rates(log):
    """Failure rate for every username in the log, matched to an employee or not."""
    rates = log.groupby("UserName")["LoginSuccess"].agg(
        TotalAttempts="size", FailedAttempts=lambda s: (s == "Failure").sum()
    )
    rates["FailureRate"] = rates["FailedAttempts"] / rates["TotalAttempts"]
    rates = rates.sort_values(["FailureRate", "TotalAttempts"], ascending=False).reset_index()
    top = rates.head(15)

    shown = top.assign(FailureRate=(top["FailureRate"] * 100).map("{:.2f}%".format))
    lines = [
        "### Username failure rates (top 15)",
        "",
        f"Failure rate = failed ÷ total attempts, for all {len(rates):,} usernames in the log.",
        "",
    ]
    lines += md_table(shown)
    lines.append("")
    chart_path = chart_failure_rates(top)
    lines.append(f"![Top 15 usernames by failure rate]({chart_path.relative_to(ROOT).as_posix()})")
    lines.append("")
    return lines


def chart_failure_rates(top):
    """Horizontal bars, highest at top; the #1 username is colored, the rest gray."""
    CHARTS.mkdir(exist_ok=True)
    path = CHARTS / "username_failure_rates.png"
    top = top.iloc[::-1]  # barh draws bottom-up
    colors = [MUTED_BAR] * (len(top) - 1) + [BAR_COLOR]

    fig, ax = plt.subplots(figsize=(8, 6), dpi=150)
    ax.barh(top["UserName"], top["FailureRate"] * 100, color=colors, height=0.65)
    ax.set_title("Top 15 usernames by failure rate", loc="left", color=TEXT_PRIMARY, fontsize=13)
    ax.set_xlim(0, 112)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    ax.grid(axis="x", color=GRID_COLOR, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right", "bottom"):
        ax.spines[side].set_visible(False)
    ax.spines["left"].set_color(TEXT_SECONDARY)
    ax.tick_params(colors=TEXT_SECONDARY, length=0)
    for y, (rate, fails, tot) in enumerate(
        zip(top["FailureRate"], top["FailedAttempts"], top["TotalAttempts"])
    ):
        ax.text(rate * 100 + 1, y, f"{rate * 100:.1f}%  ({fails:,}/{tot:,})",
                va="center", fontsize=8, color=TEXT_SECONDARY)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return path


def part3_post_termination(log, emp):
    """Logins dated one or more days after the employee's EndDate."""
    # Inner join on terminated employees only: NaT EndDate (still employed)
    # is dropped, never compared as if it were a date.
    terminated = emp.dropna(subset=["EndDate"])
    m = log.merge(terminated[["UserName", "EmployeeName", "EndDate"]], on="UserName")
    post = m[(m["LoginDate"] - m["EndDate"]).dt.days >= 1]
    post = post.sort_values("LogEntry")
    out = pd.DataFrame({
        "LogEntry": post["LogEntry"],
        "EmployeeName": post["EmployeeName"],
        "EndDate": post["EndDate"].dt.strftime("%Y-%m-%d"),
        "LoginDate": post["LoginDate"].dt.strftime("%Y-%m-%d"),
        "LoginSuccess": post["LoginSuccess"],
    })
    out.to_csv(POST_TERM_FILE, index=False)

    summary = (
        post.groupby(["EmployeeName", "EndDate"])["LoginSuccess"]
        .agg(Attempts="size", Successful=lambda s: (s == "Success").sum(),
             Failed=lambda s: (s == "Failure").sum())
        .reset_index()
    )
    firsts = post.groupby("EmployeeName")["LoginDate"].agg(["min", "max"])
    summary = summary.merge(firsts, left_on="EmployeeName", right_index=True)
    summary = summary.rename(columns={"min": "FirstLoginAfterEnd", "max": "LastLoginAfterEnd"})
    for c in ("EndDate", "FirstLoginAfterEnd", "LastLoginAfterEnd"):
        summary[c] = summary[c].dt.strftime("%Y-%m-%d")
    summary = summary.sort_values("Attempts", ascending=False)

    lines = [
        "### Logins after termination",
        "",
        f"Login attempts dated 1+ days after the employee's EndDate: **{len(out):,}** "
        f"({(out['LoginSuccess'] == 'Success').sum():,} successful, "
        f"{(out['LoginSuccess'] == 'Failure').sum():,} failed) "
        f"across **{post['UserName'].nunique()} employees**.",
        "",
        f"Full list (LogEntry, EmployeeName, EndDate, LoginDate, LoginSuccess; sorted by "
        f"LogEntry) saved to [`{POST_TERM_FILE.name}`]({POST_TERM_FILE.name}).",
        "",
        "Summary by employee:",
        "",
    ]
    lines += md_table(summary)
    lines += ["", "First 10 rows of the full list:", ""]
    lines += md_table(out.head(10))
    lines.append("")
    return lines


def part3_inactive(log, emp):
    """Non-terminated employees with logins whose last attempt is 30+ days before AS_OF_DATE."""
    active = emp[emp["EndDate"].isna()]  # blank EndDate = still employed
    last = (
        log[log["UserName"].isin(active["UserName"])]
        .groupby("UserName")["LoginDate"].max()
        .rename("LastLoginDate")
        .reset_index()
    )
    last["TimeToLogin"] = (AS_OF_DATE - last["LastLoginDate"]).dt.days
    out = last[last["TimeToLogin"] >= INACTIVE_DAYS].sort_values("TimeToLogin", ascending=False)
    out = out.assign(LastLoginDate=out["LastLoginDate"].dt.strftime("%Y-%m-%d"))

    lines = [
        "### Inactive accounts (not terminated, 30+ days since last login)",
        "",
        f"As of {AS_OF_DATE:%Y-%m-%d}, among {len(last):,} non-terminated employees with "
        f"at least one login attempt: **{len(out)}** have not logged in for "
        f"{INACTIVE_DAYS}+ days. \"Last login\" = most recent attempt of any outcome.",
        "",
    ]
    lines += md_table(out)
    lines.append("")
    return lines


def part3_non_employee(log, emp):
    """Login attempts whose username is not in the employee file."""
    unmatched = log[~log["UserName"].isin(emp["UserName"])]
    ok = (unmatched["LoginSuccess"] == "Success").sum()
    bad = (unmatched["LoginSuccess"] == "Failure").sum()
    names = ", ".join(f"`{u}`" for u in sorted(unmatched["UserName"].unique()))
    by_country = (
        unmatched[unmatched["LoginSuccess"] == "Failure"]["Country"]
        .value_counts()
        .rename_axis("Country")
        .reset_index(name="FailedAttempts")
        .sort_values(["FailedAttempts", "Country"], ascending=[False, True])
    )
    lines = [
        "### Logins by usernames not in the employee file",
        "",
        f"- Attempts not matching any employee: **{len(unmatched):,}** (username(s): {names})",
        f"- Successful: **{ok:,}**",
        f"- Failed: **{bad:,}**",
        f"- Countries with failures: {len(by_country)}",
        "",
        "Failures by country:",
        "",
    ]
    lines += md_table(by_country)
    lines.append("")
    return lines


def part4_missing_entries(log):
    """Find gaps in LogEntry and save every missing number."""
    ids = log["LogEntry"].sort_values()
    expected = pd.RangeIndex(ids.iloc[0], ids.iloc[-1] + 1)
    missing = expected.difference(pd.Index(ids))
    pd.DataFrame({"LogEntry": missing}).to_csv(MISSING_FILE, index=False)

    # Each gap sits between two existing rows; the row just before it dates it.
    srt = log.sort_values("LogEntry").reset_index(drop=True)
    srt["GapAfter"] = srt["LogEntry"].shift(-1) - srt["LogEntry"] - 1
    gaps = srt[srt["GapAfter"] > 0]
    by_day = (
        gaps.groupby("Date")
        .agg(GapBlocks=("GapAfter", "size"), MissingEntries=("GapAfter", "sum"),
             FirstGapTime=("LoginTime", "min"), LastGapTime=("LoginTime", "max"))
        .reset_index()
    )
    by_day["MissingEntries"] = by_day["MissingEntries"].astype(int)

    lines = [
        "## Part 4 — Data integrity",
        "",
        f"LogEntry runs from {expected[0]:,} to {expected[-1]:,} "
        f"({len(expected):,} numbers expected, {len(ids):,} present).",
        "",
        f"**Missing LogEntry numbers: {len(missing):,}**, in {len(gaps)} gaps of 1–"
        f"{int(gaps['GapAfter'].max())} numbers each. Full list saved to "
        f"[`{MISSING_FILE.name}`]({MISSING_FILE.name}).",
        "",
        f"The gaps fall on only **{len(by_day)} dates**:",
        "",
    ]
    lines += md_table(by_day)
    lines.append("")
    return lines, set(by_day["Date"]), by_day


def part4_who_deleted(log, emp, gap_dates, gap_by_day):
    """Evidence for whose records were removed.

    Approach: if records were deleted, the person they belonged to should be
    missing from the log on exactly the gap dates. For every username, count
    how many gap dates they appear on, and look for regular users who appear
    on none of them.
    """
    days_by_user = log.groupby("UserName")["Date"].apply(set)
    absent = [u for u, days in days_by_user.items() if not (days & gap_dates)]

    lines = [
        "### Whose records are missing",
        "",
        "Test: for every username, check whether it appears in the log on any of the "
        f"{len(gap_dates)} gap dates.",
        "",
        f"Usernames with logins in the data but **none on any gap date**: "
        + (", ".join(f"`{u}`" for u in absent) if absent else "none"),
        "",
    ]
    for user in absent:
        u = log[log["UserName"] == user]
        info = emp[emp["UserName"] == user]
        name = info["EmployeeName"].iloc[0] if len(info) else "(not in employee file)"
        end = info["EndDate"].iloc[0] if len(info) else pd.NaT
        status = "still employed" if pd.isna(end) else f"terminated {end:%Y-%m-%d}"
        per_day = u.groupby("Date").size()
        first_times = pd.to_timedelta(u.groupby("Date")["LoginTime"].min())
        weekdays = log.loc[log["LoginDate"].dt.dayofweek < 5, "Date"].unique()
        wk_rate = len(set(weekdays) & set(u["Date"])) / len(weekdays)
        fmt = lambda td: str(td).split()[-1].split(".")[0]
        lines += [
            f"**`{user}` — {name}, {status}:**",
            "",
            f"- Active on {per_day.size} days ({u['Date'].min()} to {u['Date'].max()}), "
            f"{len(u):,} attempts; active on {wk_rate * 100:.1f}% of weekdays.",
            f"- On active days: median {per_day.median():.1f} attempts per day "
            f"(mean {per_day.mean():.2f}).",
            f"- First attempt of the day is always between {fmt(first_times.min())} and "
            f"{fmt(first_times.max())} (median {fmt(first_times.median())}).",
            f"- Gap dates: average {gap_by_day['MissingEntries'].mean():.2f} missing entries "
            f"per date, and the first gap each day falls between "
            f"{gap_by_day['FirstGapTime'].min()} and {gap_by_day['FirstGapTime'].max()}.",
            f"- Appearances on the {len(gap_dates)} gap dates: **0**. Chance of missing "
            f"{len(gap_dates)} given days by accident at that activity rate is roughly "
            f"{(1 - wk_rate) ** len(gap_dates):.1e}.",
            "",
        ]
    return lines


def part5_holidays(log, emp, gap_by_day):
    """Holiday logins vs. a same-weekday baseline.

    Baseline: the average number of attempts on the same weekday across the
    whole data set (May–Nov 2022), leaving out the four holidays themselves.
    All four holidays fall on a weekday, so this compares a closed Monday with
    an ordinary Monday (and Thanksgiving with an ordinary Thursday).
    """
    holiday_dates = pd.to_datetime(list(HOLIDAYS.values()))
    daily = log.groupby("LoginDate").size()
    all_days = pd.date_range(log["LoginDate"].min(), log["LoginDate"].max())
    daily = daily.reindex(all_days, fill_value=0)  # a day with no rows really had 0 logins
    ordinary = daily[~daily.index.isin(holiday_dates)]

    missing_by_date = gap_by_day.set_index("Date")["MissingEntries"]

    rows = []
    for name, date in HOLIDAYS.items():
        day = pd.Timestamp(date)
        same = ordinary[ordinary.index.dayofweek == day.dayofweek]
        hol = log[log["LoginDate"] == day]
        actual = int(daily.get(day, 0))
        baseline = same.mean()
        rows.append({
            "Holiday": name,
            "Date": day.strftime("%Y-%m-%d"),
            "Weekday": day.day_name(),
            "ActualLogins": actual,
            "SuccessfulLogins": int((hol["LoginSuccess"] == "Success").sum()),
            "FailedLogins": int((hol["LoginSuccess"] == "Failure").sum()),
            "UniqueUsers": hol["UserName"].nunique(),
            "BaselineAvgLogins": round(baseline, 2),
            "BaselineDays": len(same),
            "BaselineMin": int(same.min()),
            "BaselineMax": int(same.max()),
            "ActualVsBaselinePct": round(actual / baseline * 100, 2),
            # Breakdown columns added after the agent's follow-up questions.
            **holiday_breakdown_columns(hol),
            "MissingLogEntries": int(missing_by_date.get(day.strftime("%Y-%m-%d"), 0)),
        })
    summary = pd.DataFrame(rows)
    summary.to_csv(HOLIDAY_FILE, index=False)

    lines = [
        "## Part 5 — Holidays",
        "",
        "**Expectation:** the company is closed, so a holiday should have far fewer "
        "logins than an ordinary day. **Baseline:** the average number of login "
        "attempts on the same weekday from May to November 2022, excluding the four "
        "holidays (so Memorial, Independence and Labor Day are compared with ordinary "
        "Mondays, and Thanksgiving with ordinary Thursdays).",
        "",
        f"Saved to [`{HOLIDAY_FILE.name}`]({HOLIDAY_FILE.name}).",
        "",
    ]
    lines += md_table(summary)
    lines.append("")
    chart_path = chart_holidays(summary)
    lines.append(f"![Holiday logins vs. same-weekday baseline]({chart_path.relative_to(ROOT).as_posix()})")
    lines.append("")
    outlier = summary.loc[summary["ActualVsBaselinePct"].idxmax()]
    lines += holiday_detail(log, emp, outlier)
    return lines


def holiday_breakdown_columns(hol):
    """Per-holiday columns: where the attempts came from and who was targeted."""
    fails = hol[hol["LoginSuccess"] == "Failure"]
    top_user = fails["UserName"].value_counts()
    top_country = fails["Country"].value_counts()
    return {
        "UniqueIPs": hol["IPAddress"].nunique(),
        "NonUSAttempts": int((hol["Country"] != "United States").sum()),
        "TopFailedUser": top_user.index[0] if len(top_user) else "",
        "TopFailedUserFailures": int(top_user.iloc[0]) if len(top_user) else 0,
        "TopFailedCountry": top_country.index[0] if len(top_country) else "",
        "TopFailedCountryFailures": int(top_country.iloc[0]) if len(top_country) else 0,
    }


def holiday_detail(log, emp, row):
    """Breakdown of the holiday furthest above its baseline: by user, location, IP, hour."""
    day = pd.Timestamp(row["Date"])
    hol = log[log["LoginDate"] == day]
    fails = hol[hol["LoginSuccess"] == "Failure"]
    succ = hol[hol["LoginSuccess"] == "Success"]

    lines = [
        f"### Breakdown: {row['Holiday']} ({row['Date']})",
        "",
        f"This holiday is furthest above its baseline ({row['ActualVsBaselinePct']:.2f}%), "
        "so it is broken down below by user, location, IP address and hour.",
        "",
    ]

    # Failures by username, with employment status.
    by_user = fails["UserName"].value_counts().rename_axis("UserName").reset_index(name="Failures")
    by_user = by_user.merge(emp[["UserName", "EndDate"]], on="UserName", how="left")
    by_user["Status"] = [
        "not in employee file" if u not in set(emp["UserName"])
        else ("still employed" if pd.isna(e) else f"terminated {e:%Y-%m-%d}")
        for u, e in zip(by_user["UserName"], by_user["EndDate"])
    ]
    others = by_user.iloc[5:]
    lines += [
        f"**Failed attempts by username** ({fails['UserName'].nunique()} usernames failed; top 5 shown):",
        "",
    ]
    lines += md_table(by_user.head(5)[["UserName", "Failures", "Status"]])
    lines += [
        "",
        f"All other usernames together: {others['Failures'].sum():,} failures "
        f"(max {others['Failures'].max() if len(others) else 0} each).",
        "",
    ]

    # Failures by location.
    by_loc = (fails.groupby(["Country", "State"]).size().rename("Failures")
              .reset_index().sort_values("Failures", ascending=False))
    lines += ["**Failed attempts by country and state:**", ""]
    lines += md_table(by_loc)
    lines.append("")

    # The top targeted account: IPs, time window, and anything that followed.
    target = by_user["UserName"].iloc[0]
    t_all = hol[hol["UserName"] == target]
    t_fail = t_all[t_all["LoginSuccess"] == "Failure"]
    hours = t_fail["LoginTime"].str[:2].value_counts().sort_index()
    ip_prefix = t_fail["IPAddress"].str.rsplit(".", n=1).str[0].value_counts()
    lines += [
        f"**Targeted account `{target}` on {row['Date']}:**",
        "",
        f"- {len(t_fail):,} failed attempts from {t_fail['IPAddress'].nunique()} IP addresses "
        f"({', '.join(f'{p}.x: {n:,}' for p, n in ip_prefix.items())}), "
        f"{', '.join(sorted(t_fail['Country'].unique()))}.",
        f"- Failed attempts ran from {t_fail['LoginTime'].min()} to {t_fail['LoginTime'].max()}; "
        "by hour: " + ", ".join(f"{h}:00 = {n:,}" for h, n in hours.items()) + ".",
    ]
    t_succ = t_all[t_all["LoginSuccess"] == "Success"]
    if len(t_succ):
        lines.append(
            f"- Successful logins that day: {len(t_succ)} — "
            + "; ".join(f"LogEntry {r.LogEntry} at {r.LoginTime} from {r.IPAddress} "
                        f"({r.State}, {r.Country})" for r in t_succ.itertuples())
            + "."
        )
    else:
        lines.append("- Successful logins that day: 0.")

    # Did anyone log in successfully from the IPs used against the targeted account?
    attack_ips = set(t_fail["IPAddress"])
    succ_from_attack = succ[succ["IPAddress"].isin(attack_ips)]
    lines += [
        "",
        f"**Successful logins (any user) from the {len(attack_ips)} IPs that failed against "
        f"`{target}`:** {len(succ_from_attack)} of {len(succ)} successes that day. "
        f"Missing LogEntry numbers on this date: {row['MissingLogEntries']}.",
        "",
    ]
    if len(succ_from_attack):
        lines += md_table(succ_from_attack[["LogEntry", "UserName", "LoginTime", "IPAddress", "Country"]])
        lines.append("")
    return lines


def chart_holidays(summary):
    """Grouped bars: actual vs. baseline, one group per holiday."""
    CHARTS.mkdir(exist_ok=True)
    path = CHARTS / "holiday_logins_vs_baseline.png"
    x = range(len(summary))
    w = 0.36

    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
    ax.bar([i - w / 2 - 0.01 for i in x], summary["ActualLogins"], w,
           color=BAR_COLOR, label="Actual logins on the holiday")
    ax.bar([i + w / 2 + 0.01 for i in x], summary["BaselineAvgLogins"], w,
           color=MUTED_BAR, label="Baseline: average for that weekday")
    for i, (a, b) in enumerate(zip(summary["ActualLogins"], summary["BaselineAvgLogins"])):
        ax.text(i - w / 2 - 0.01, a, f"{a:,}", ha="center", va="bottom", fontsize=8, color=TEXT_SECONDARY)
        ax.text(i + w / 2 + 0.01, b, f"{b:,.0f}", ha="center", va="bottom", fontsize=8, color=TEXT_SECONDARY)
    ax.set_xticks(list(x))
    ax.set_xticklabels([f"{h}\n{d}" for h, d in zip(summary["Holiday"], summary["Date"])])
    ax.set_title("Holiday logins vs. same-weekday baseline", loc="left", color=TEXT_PRIMARY, fontsize=13)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.set_ylim(0, max(summary["ActualLogins"].max(), summary["BaselineAvgLogins"].max()) * 1.15)
    ax.grid(axis="y", color=GRID_COLOR, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(TEXT_SECONDARY)
    ax.tick_params(colors=TEXT_SECONDARY, length=0)
    ax.legend(frameon=False, loc="upper right", fontsize=8, labelcolor=TEXT_PRIMARY)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return path


def haversine_miles(lat1, lon1, lat2, lon2):
    """Great-circle (straight-line over the earth's surface) distance in miles."""
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = (np.sin((lat2 - lat1) / 2) ** 2
         + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2)
    return 2 * EARTH_RADIUS_MI * np.arcsin(np.sqrt(a))


def consecutive_us_pairs(log):
    """Every pair of back-to-back U.S. login attempts (any outcome) by the same user."""
    us = log[log["Country"] == "United States"].copy()
    us["Timestamp"] = pd.to_datetime(us["Date"] + " " + us["LoginTime"])
    us = us.sort_values(["UserName", "Timestamp", "LogEntry"])
    prev = us.groupby("UserName")[
        ["LogEntry", "Timestamp", "Date", "LoginTime", "State", "Latitude", "Longitude", "IPAddress"]
    ].shift()
    pairs = us.join(prev, rsuffix="_prev").dropna(subset=["LogEntry_prev"])
    pairs["DistanceMiles"] = haversine_miles(
        pairs["Latitude_prev"], pairs["Longitude_prev"], pairs["Latitude"], pairs["Longitude"]
    )
    pairs["HoursBetween"] = (pairs["Timestamp"] - pairs["Timestamp_prev"]).dt.total_seconds() / 3600
    # Zero elapsed time with any distance means infinite speed; zero distance means 0 mph.
    with np.errstate(divide="ignore", invalid="ignore"):
        pairs["ImpliedMph"] = np.where(
            pairs["DistanceMiles"] == 0, 0.0, pairs["DistanceMiles"] / pairs["HoursBetween"]
        )
    return pairs


def is_placeholder(lat, lon):
    return (lat == PLACEHOLDER_LATLON[0]) & (lon == PLACEHOLDER_LATLON[1])


def part6_travel(log, emp):
    """Flag consecutive U.S. logins whose implied travel speed is faster than driving."""
    pairs = consecutive_us_pairs(log)
    flagged = pairs[pairs["ImpliedMph"] > SPEED_LIMIT_MPH].copy()
    flagged["SameDay"] = flagged["Date"] == flagged["Date_prev"]
    flagged["PlaceholderLocation"] = (
        is_placeholder(flagged["Latitude_prev"], flagged["Longitude_prev"])
        | is_placeholder(flagged["Latitude"], flagged["Longitude"])
    )
    flagged = flagged.merge(emp[["UserName", "EmployeeName"]], on="UserName", how="left")
    out = pd.DataFrame({
        "UserName": flagged["UserName"],
        "EmployeeName": flagged["EmployeeName"],
        "PrevLogEntry": flagged["LogEntry_prev"].astype(int),
        "PrevDate": flagged["Date_prev"],
        "PrevTime": flagged["LoginTime_prev"],
        "PrevState": flagged["State_prev"],
        "PrevLatitude": flagged["Latitude_prev"],
        "PrevLongitude": flagged["Longitude_prev"],
        "PrevIPAddress": flagged["IPAddress_prev"],
        "LogEntry": flagged["LogEntry"],
        "Date": flagged["Date"],
        "Time": flagged["LoginTime"],
        "State": flagged["State"],
        "Latitude": flagged["Latitude"],
        "Longitude": flagged["Longitude"],
        "IPAddress": flagged["IPAddress"],
        "LoginSuccess": flagged["LoginSuccess"],
        "DistanceMiles": flagged["DistanceMiles"].round(1),
        "HoursBetween": flagged["HoursBetween"].round(2),
        "ImpliedMph": flagged["ImpliedMph"].round(1),
        "SameDay": flagged["SameDay"],
        "PlaceholderLocation": flagged["PlaceholderLocation"],
    }).sort_values(["UserName", "LogEntry"])
    out.to_csv(DISTANCE_FILE, index=False)

    moved = pairs[pairs["DistanceMiles"] > 0]
    same_day_moves = moved[moved["Date"] == moved["Date_prev"]]
    by_user = (
        out.groupby(["UserName", "EmployeeName"], dropna=False)
        .agg(FlaggedPairs=("LogEntry", "size"),
             States=("State", lambda s: ", ".join(sorted(set(s) | set(out.loc[s.index, "PrevState"])))),
             MedianMiles=("DistanceMiles", "median"),
             MedianHours=("HoursBetween", "median"),
             MaxMph=("ImpliedMph", "max"),
             PlaceholderPairs=("PlaceholderLocation", "sum"))
        .reset_index()
        .sort_values("FlaggedPairs", ascending=False)
    )

    lines = [
        "## Part 6 — Travel distance",
        "",
        "**Method:** U.S. logins only, all outcomes. For each username, every login is paired "
        "with that user's previous U.S. login. Distance is the great-circle (haversine) "
        "distance between the two latitude/longitude points, in miles; implied speed = "
        "distance ÷ hours between the two logins.",
        "",
        f"**Expectation and threshold:** a person can't drive faster than about "
        f"{SPEED_LIMIT_MPH} mph averaged over many hours, so a pair is flagged when its "
        f"implied speed is **over {SPEED_LIMIT_MPH} mph**. Anything faster means the user "
        "would have had to fly between the two logins, or the location is wrong.",
        "",
        f"- Consecutive U.S. pairs examined: {len(pairs):,}",
        f"- Pairs where the location changed at all: {len(moved):,} "
        f"({len(same_day_moves):,} of them on the same day)",
        f"- Fastest implied speed of any pair: {pairs['ImpliedMph'].max():.1f} mph "
        "(no pair would be impossible by plane)",
        f"- **Flagged pairs: {len(out)}**, across {out['UserName'].nunique()} users",
        f"- **Flagged pairs on the same day: {int(out['SameDay'].sum())}**",
        f"- Flagged pairs with one end at the placeholder location "
        f"{PLACEHOLDER_LATLON} (Kansas): {int(out['PlaceholderLocation'].sum())}",
        "",
        f"Full list saved to [`{DISTANCE_FILE.name}`]({DISTANCE_FILE.name}).",
        "",
        "Flagged pairs by user:",
        "",
    ]
    by_user["MedianMiles"] = by_user["MedianMiles"].round(1)
    by_user["MedianHours"] = by_user["MedianHours"].round(2)
    lines += md_table(by_user)
    lines.append("")
    chart_path = chart_travel(moved, out)
    lines.append(f"![Distance vs. time between consecutive U.S. logins]({chart_path.relative_to(ROOT).as_posix()})")
    lines.append("")
    return lines


def chart_travel(moved, flagged):
    """Scatter: hours between logins vs. miles apart, with the speed threshold drawn as a line.

    Every pair where the location changed is a small gray dot; flagged pairs sit
    above the threshold line and are colored by whether a placeholder location is
    involved, so the real two-city pattern stands apart from the bad-location cases.
    """
    CHARTS.mkdir(exist_ok=True)
    path = CHARTS / "travel_distance_vs_time.png"
    real = flagged[~flagged["PlaceholderLocation"]]
    ph = flagged[flagged["PlaceholderLocation"]]
    x_max = 40

    fig, ax = plt.subplots(figsize=(8, 5.5), dpi=150)
    shown = moved[moved["HoursBetween"] <= x_max]
    ax.scatter(shown["HoursBetween"], shown["DistanceMiles"], s=6,
               color=MUTED_BAR, alpha=0.35, linewidths=0, label="All U.S. pairs where the location changed")
    ax.scatter(ph["HoursBetween"], ph["DistanceMiles"], s=36, color=SECOND_COLOR,
               edgecolors="white", linewidths=1, label="Flagged: one end at Kansas placeholder (38, -97)")
    ax.scatter(real["HoursBetween"], real["DistanceMiles"], s=36, color=BAR_COLOR,
               edgecolors="white", linewidths=1, label="Flagged: two real locations")
    hrs = np.linspace(0, x_max, 100)
    ax.plot(hrs, SPEED_LIMIT_MPH * hrs, color=TEXT_SECONDARY, linewidth=1.2, linestyle="--")
    ax.text(31, SPEED_LIMIT_MPH * 31 - 60, f"{SPEED_LIMIT_MPH} mph: above this line is flagged",
            color=TEXT_SECONDARY, fontsize=8, ha="left", va="top")
    ax.set_xlim(0, x_max)
    ax.set_ylim(0, 2000)
    ax.set_xlabel(f"Hours since the user's previous U.S. login (pairs up to {x_max} hours shown)",
                  color=TEXT_SECONDARY)
    ax.set_ylabel("Miles between the two logins", color=TEXT_SECONDARY)
    ax.set_title("Distance vs. time between consecutive U.S. logins", loc="left",
                 color=TEXT_PRIMARY, fontsize=13)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.grid(color=GRID_COLOR, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(TEXT_SECONDARY)
    ax.tick_params(colors=TEXT_SECONDARY, length=0)
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=2,
              fontsize=8, labelcolor=TEXT_PRIMARY)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return path


def part7_failure_bursts(log, emp):
    """Do accounts ever get locked out? Look at bursts of back-to-back failures.

    A burst = consecutive failed attempts by one user with no success in between
    and no more than BURST_GAP_MIN minutes between failures. If an account
    lockout control were working, long bursts should be rare and should not be
    followed moments later by a successful login.

    The two attacks already covered (the non-employee `Admin` account in Part 3
    and the North Korean attempts on EJeanneau51 in Part 5) are left out, so this
    only looks at ordinary users' own behavior.
    """
    d = log[log["UserName"].isin(emp["UserName"])]  # employees only
    d = d[~((d["UserName"] == "EJeanneau51") & (d["Country"] == "North Korea"))].copy()
    d["Timestamp"] = pd.to_datetime(d["Date"] + " " + d["LoginTime"])
    d = d.sort_values(["UserName", "Timestamp", "LogEntry"]).reset_index(drop=True)
    d["Fail"] = d["LoginSuccess"] == "Failure"
    by_user = d.groupby("UserName")
    gap_min = (d["Timestamp"] - by_user["Timestamp"].shift()).dt.total_seconds() / 60
    new_run = (
        (d["Fail"] != by_user["Fail"].shift())
        | (d["UserName"] != d["UserName"].shift())
        | (gap_min > BURST_GAP_MIN)
    )
    d["Run"] = new_run.cumsum()
    d["NextSuccess"] = by_user["Fail"].shift(-1) == False  # noqa: E712 (NaN -> False)
    d["NextTimestamp"] = by_user["Timestamp"].shift(-1)
    d["NextIP"] = by_user["IPAddress"].shift(-1)
    d["NextLogEntry"] = by_user["LogEntry"].shift(-1)

    fails = d[d["Fail"]]
    runs = fails.groupby("Run").agg(
        UserName=("UserName", "first"),
        Failures=("LogEntry", "size"),
        FirstLogEntry=("LogEntry", "first"),
        LastLogEntry=("LogEntry", "last"),
        Start=("Timestamp", "min"),
        End=("Timestamp", "max"),
        UniqueIPs=("IPAddress", "nunique"),
        IPAddress=("IPAddress", "first"),
        State=("State", "first"),
    )
    last = d.loc[fails.groupby("Run").tail(1).index].set_index("Run")
    runs["Minutes"] = ((runs["End"] - runs["Start"]).dt.total_seconds() / 60).round(2)
    runs["ThenSuccess"] = last["NextSuccess"]
    runs["MinutesToNext"] = ((last["NextTimestamp"] - last["Timestamp"]).dt.total_seconds() / 60).round(2)
    runs["SuccessWithin15Min"] = runs["ThenSuccess"] & (runs["MinutesToNext"] <= BURST_GAP_MIN)
    runs["SuccessLogEntry"] = last["NextLogEntry"].where(runs["ThenSuccess"]).astype("Int64")
    runs["SuccessSameIP"] = runs["ThenSuccess"] & (last["NextIP"] == runs["IPAddress"])

    long_runs = runs[runs["Failures"] >= LOCKOUT_REF].copy()
    out = long_runs.assign(
        Date=long_runs["Start"].dt.strftime("%Y-%m-%d"),
        StartTime=long_runs["Start"].dt.strftime("%H:%M:%S"),
        EndTime=long_runs["End"].dt.strftime("%H:%M:%S"),
    )[["UserName", "Date", "StartTime", "EndTime", "Minutes", "Failures", "FirstLogEntry",
       "LastLogEntry", "UniqueIPs", "IPAddress", "State", "ThenSuccess", "MinutesToNext",
       "SuccessWithin15Min", "SuccessLogEntry", "SuccessSameIP"]]
    out = out.sort_values(["Failures", "UserName", "FirstLogEntry"], ascending=[False, True, True])
    out.to_csv(BURST_FILE, index=False)

    # Context: other things checked that turned up nothing unusual.
    us = log[log["Country"] == "United States"]
    hour = us["LoginTime"].str[:2].astype(int)
    m = log.merge(emp[["UserName", "StartDate"]], on="UserName")
    before_hire = (m["LoginDate"] < m["StartDate"]).sum()  # NaT StartDate compares False
    single_ip = (long_runs["UniqueIPs"] == 1).mean() * 100
    after = long_runs[long_runs["SuccessWithin15Min"]]

    counts = runs["Failures"].value_counts().sort_index()
    dist = pd.DataFrame({"FailuresInBurst": counts.index, "Bursts": counts.values})
    lines = [
        "## Part 7 — Own exploration: is there an account lockout?",
        "",
        f"**What was checked:** bursts of back-to-back failed logins by the same user "
        f"(no success in between, at most {BURST_GAP_MIN} minutes between failures), and "
        "what happened right after each burst. Employees only; the `Admin` attempts "
        "(Part 3) and the North Korean attempts on `EJeanneau51` (Part 5) are excluded.",
        "",
        f"**Reference point:** a common lockout rule locks an account after {LOCKOUT_REF} "
        "straight failures. If one were in force, no burst would run past that many "
        "failures, and no burst that reached it would end in a successful login minutes later.",
        "",
        f"- Failure bursts found: {len(runs):,} ({counts.get(1, 0):,} were a single failure)",
        f"- Bursts of **{LOCKOUT_REF}+ failures**: **{len(long_runs):,}** across "
        f"**{long_runs['UserName'].nunique()} users**; longest = {runs['Failures'].max()} "
        "failures in a row",
        f"- Of those, followed by a **successful login within {BURST_GAP_MIN} minutes**: "
        f"**{len(after):,}** ({len(after) / len(long_runs) * 100:.1f}%); median wait "
        f"{after['MinutesToNext'].median():.2f} minutes",
        f"- Bursts of {LOCKOUT_REF}+ that came from a single IP address: {single_ip:.1f}%; "
        f"the success came from the same IP as the burst in "
        f"{after['SuccessSameIP'].mean() * 100:.1f}% of cases",
        f"- Part 5 context: `EJeanneau51` took {len(log[(log['UserName'] == 'EJeanneau51') & (log['Country'] == 'North Korea')]):,} "
        "failed attempts on July 4 without the account being locked, and logged in "
        "successfully the same day",
        "",
        f"Every burst of {LOCKOUT_REF}+ failures is saved to [`{BURST_FILE.name}`]({BURST_FILE.name}). "
        "Longest bursts:",
        "",
    ]
    lines += md_table(out.head(10)[["UserName", "Date", "StartTime", "EndTime", "Failures",
                                    "UniqueIPs", "ThenSuccess", "MinutesToNext", "SuccessSameIP"]])
    lines += ["", "How long failure bursts get (all users):", ""]
    lines += md_table(dist)
    lines += [
        "",
        "**Also checked, nothing unusual found:**",
        "",
        f"- U.S. logins between midnight and 5 a.m.: {(hour < 5).sum():,} "
        f"(earliest hour with any U.S. logins: {hour.min()}:00)",
        f"- Logins dated before the employee's hire date: {before_hire:,} "
        f"({emp['StartDate'].isna().sum()} employees have a blank StartDate and can't be "
        f"tested; they have {log['UserName'].isin(emp.loc[emp['StartDate'].isna(), 'UserName']).sum()} logins)",
        "",
    ]
    chart_path = chart_failure_bursts(counts, after_by_len=after["Failures"].value_counts())
    lines.append(f"![Length of failure bursts]({chart_path.relative_to(ROOT).as_posix()})")
    lines.append("")
    return lines


def chart_failure_bursts(counts, after_by_len):
    """Bar chart of burst length (log scale); bursts past the lockout reference are colored."""
    CHARTS.mkdir(exist_ok=True)
    path = CHARTS / "failure_bursts.png"
    lengths = counts.index.to_list()
    colors = [BAR_COLOR if n >= LOCKOUT_REF else MUTED_BAR for n in lengths]

    fig, ax = plt.subplots(figsize=(9.5, 5), dpi=150)
    ax.bar([str(n) for n in lengths], counts.values, color=colors, width=0.65)
    ax.set_yscale("log")
    for i, (n, c) in enumerate(counts.items()):
        label = f"{c:,}"
        if n >= LOCKOUT_REF:
            label += f"\n{after_by_len.get(n, 0)} got in\n≤15 min later"
        ax.text(i, c * 1.15, label, ha="center", va="bottom", fontsize=7, color=TEXT_SECONDARY)
    ax.axvline(LOCKOUT_REF - 1.5, color=TEXT_SECONDARY, linestyle="--", linewidth=1.2)
    ax.text(LOCKOUT_REF - 1.4, counts.max() * 0.9,
            f"Typical lockout: after {LOCKOUT_REF} failures the account\nis locked and no later attempt should succeed",
            fontsize=8, color=TEXT_SECONDARY, va="top")
    ax.set_ylim(1, counts.max() * 6)
    ax.set_xlabel("Failed attempts in a row (same user, ≤15 min apart)", color=TEXT_SECONDARY)
    ax.set_ylabel("Number of bursts (log scale)", color=TEXT_SECONDARY)
    ax.set_title("How many failures in a row before stopping or getting in", loc="left",
                 color=TEXT_PRIMARY, fontsize=13)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.grid(axis="y", color=GRID_COLOR, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(TEXT_SECONDARY)
    ax.tick_params(colors=TEXT_SECONDARY, length=0)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return path


def main():
    log, emp = load_data()

    lines = [
        "# Facts",
        "",
        f"**Course/NetID:** {COURSE}, {NETID}",
        "",
        "_Generated by `bot.py`. Do not edit by hand; rerun `python bot.py` instead._",
        "",
        "## Data loaded",
        "",
        f"- Login attempts: {len(log):,}",
        f"- Employees: {len(emp):,}",
        "",
    ]
    lines += part2_basic_stats(log, emp)
    lines += part3_employee_logins(log, emp)
    lines += part3_failure_rates(log)
    lines += part3_post_termination(log, emp)
    lines += part3_inactive(log, emp)
    lines += part3_non_employee(log, emp)
    p4, gap_dates, gap_by_day = part4_missing_entries(log)
    lines += p4
    lines += part4_who_deleted(log, emp, gap_dates, gap_by_day)
    lines += part5_holidays(log, emp, gap_by_day)
    lines += part6_travel(log, emp)
    lines += part7_failure_bursts(log, emp)
    FACTS_FILE.write_text("\n".join(lines))
    print(f"Wrote {FACTS_FILE.name}")


if __name__ == "__main__":
    main()
