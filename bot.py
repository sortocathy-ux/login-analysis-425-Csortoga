"""Login analysis audit bot.

Applies rule-based tests to the login log and employee file, and writes
everything it computes to FACTS.md. FACTS.md is regenerated on every run,
so never edit it by hand.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # write PNGs without needing a display
import matplotlib.pyplot as plt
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


def part5_holidays(log):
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
    lines += part5_holidays(log)
    FACTS_FILE.write_text("\n".join(lines))
    print(f"Wrote {FACTS_FILE.name}")


if __name__ == "__main__":
    main()
