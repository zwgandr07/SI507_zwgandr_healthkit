"""HealthKit Streamlit app: trends, period comparisons, and record exploration."""

from datetime import timedelta
from html import escape
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from healthkit.analysis import daily_table, period_comparison, summary_lines, unusual_days
from healthkit.io import load_apple, load_csv
from healthkit.models import METRICS

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title="HealthKit · Personal health, in perspective", page_icon="◉", layout="wide")
st.markdown("""<style>
:root {--green:#245b49;--muted:#69776f;}
.stApp{background:#f7f9f6;color:#22392e;font-family:'DM Sans',sans-serif}
h1,h2,h3{font-family:'Manrope','DM Sans',sans-serif!important;letter-spacing:-.035em!important}
[data-testid="stSidebar"]{background:#edf2ec;border-right:1px solid #dfe7df}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p{color:#52665b}
.block-container{padding-top:2.4rem;max-width:1400px;padding-bottom:3rem}
[data-testid="stMetric"]{background:white;border:1px solid #e4eae3;border-radius:16px;padding:21px 23px;min-height:124px}
[data-testid="stMetricValue"]{font-family:'Manrope',sans-serif;font-weight:700;color:#245b49}
[data-testid="stMetricLabel"]{color:#627166}
.eyebrow{font-size:11px;font-weight:700;letter-spacing:.19em;text-transform:uppercase;color:#68806f;margin-bottom:12px}
.hero-note{font-size:16px;color:#78857b;max-width:730px;line-height:1.7;margin-bottom:26px}
.source-chip{display:inline-block;background:#e5eee3;border:1px solid #d9e4d7;border-radius:30px;padding:5px 12px;color:#44694e;font-size:12px}
.section-note{font-size:13px;color:#758277;margin-top:-5px;margin-bottom:14px}
.stButton>button,.stDownloadButton>button{border-radius:10px}
.stTabs [data-baseweb="tab"]{font-weight:600}
header[data-testid="stHeader"]{background:transparent}
footer{visibility:hidden}
</style>""", unsafe_allow_html=True)


@st.cache_data
def public_data():
    """Only the bundled public sample is cached; private uploads are not cached."""
    with (ROOT / "data" / "pmdata_daily.csv").open(encoding="utf-8") as stream:
        return load_csv(stream)


def chart_frame(frame, metric, rolling=True):
    values = frame[[metric]].reset_index().rename(columns={metric: "Daily value"})
    if rolling:
        # Calendar-day window, with at least 3 observed days; gaps remain explicit.
        values["7-day mean"] = frame[metric].rolling(7, min_periods=3).mean().values
    return values.melt("date", var_name="Series", value_name="Value")


def line_chart(frame, metric, rolling=True):
    data = chart_frame(frame, metric, rolling)
    return alt.Chart(data).mark_line(strokeWidth=2.4).encode(
        x=alt.X("date:T", title=None, axis=alt.Axis(format="%b %d", grid=False)),
        y=alt.Y("Value:Q", title=METRICS[metric][1], scale=alt.Scale(zero=False)),
        color=alt.Color("Series:N", scale=alt.Scale(domain=["Daily value", "7-day mean"],
                                                    range=["#a6bda7", "#245b49"]),
                        legend=alt.Legend(orient="top", title=None)),
        tooltip=[alt.Tooltip("date:T", title="Date"), "Series:N", alt.Tooltip("Value:Q", format=".2f")],
    ).properties(height=315).configure_view(stroke=None).configure_axis(
        labelColor="#758277", titleColor="#758277", gridColor="#e8ede7")


with st.sidebar:
    st.markdown("## ◉ HealthKit")
    st.caption("A little clarity, every day.")
    st.divider()
    source = st.radio("Your data", ["Explore the sample", "Upload my data"], key="data_source")
    dataset = None
    if source == "Explore the sample":
        try:
            dataset = public_data()
        except (FileNotFoundError, ValueError) as exc:
            st.error(f"Sample unavailable: {exc}")
            st.info("Run python scripts/fetch_pmdata.py, then refresh.")
    else:
        st.caption("Apple Health → profile → Export All Health Data. Choose your dates after import.")
        file = st.file_uploader("Apple export or normalized CSV", type=["xml", "zip", "csv"])
        preference = st.text_input("Preferred device source (optional)", help="Exact source name. Otherwise watch-named sources are preferred.")
        if file is not None:
            try:
                with st.spinner("Reading your records…"):
                    if file.name.lower().endswith(".csv"):
                        dataset = load_csv(file.getvalue(), "Uploaded daily records")
                    else:
                        dataset = load_apple(file.getvalue(), file.name, preference or None)
            except ValueError as exc:
                st.error(str(exc))
        st.caption("Uploads stay in this server session. They are not written to disk or sent to an AI service. Use only a server you trust.")
    if dataset is not None:
        person = st.selectbox("Participant", dataset.subjects, key="participant")
        earliest, latest = dataset.span(person)
        dates = st.date_input("Date range", (max(earliest, latest - timedelta(days=29)), latest),
                              min_value=earliest, max_value=latest, key="date_range")
    st.divider()
    page = st.radio("Explore", ["Overview", "Compare periods", "Records & quality"], key="page")
    st.divider()
    st.caption("SI 507 · Tangxuan Zeng")
    st.caption("Descriptive wearable data exploration. Device estimates and observed changes are not diagnoses.")

if dataset is None:
    st.markdown('<div class="eyebrow">WELCOME TO HEALTHKIT</div>', unsafe_allow_html=True)
    st.title("Your health, in perspective.")
    st.info("Choose the public sample or upload an Apple Health export to begin.")
    st.stop()
if len(dates) != 2:
    st.info("Choose both a start and end date in the sidebar.")
    st.stop()
start, end = dates
metrics = dataset.metrics(person)
frame = daily_table(dataset, person, start, end)
st.markdown(f'<div class="eyebrow">PERSONAL HEALTH JOURNAL / {page.upper()}</div>', unsafe_allow_html=True)
titles = {"Overview": "Your health, in perspective.", "Compare periods": "See what has changed.",
          "Records & quality": "Know the story behind the numbers."}
st.title(titles[page])
st.markdown('<div class="hero-note">A calm place to explore your everyday patterns. Start with a trend, compare two periods, and keep the missing pieces in view.</div>', unsafe_allow_html=True)
st.markdown(f'<span class="source-chip">{escape(dataset.name)} · {escape(person)} · {start:%b %d} – {end:%b %d, %Y}</span>', unsafe_allow_html=True)
st.write("")

if page == "Overview":
    core = [m for m in ["steps", "sleep_hours", "resting_hr", "active_minutes", "weight", "heart_rate"] if m in metrics][:4]
    for column, metric in zip(st.columns(len(core)), core):
        stats = dataset.indexes[(person, metric)].query(start, end)
        value = "—" if stats.mean is None else f"{stats.mean:,.0f}" if metric == "steps" else f"{stats.mean:,.1f}"
        with column:
            st.metric(METRICS[metric][0], value + (" " + METRICS[metric][1] if metric != "steps" else ""))
            st.caption(f"Observed-day mean · {stats.count}/{stats.calendar_days} days")
    st.write("")
    left, right = st.columns([2.2, 1], gap="large")
    with left:
        st.subheader("A closer look")
        metric = st.selectbox("Metric", metrics, format_func=lambda m: METRICS[m][0], key="overview_metric")
        smooth = st.toggle("Show 7-day mean", value=True)
        st.altair_chart(line_chart(frame, metric, smooth), use_container_width=True)
        st.caption("The moving average uses calendar days and requires 3 observations. Missing daily observations appear as gaps.")
    with right:
        st.subheader("In this window")
        index = dataset.indexes[(person, metric)]
        stats = index.query(start, end)
        st.metric("Days with a record", f"{stats.coverage:.0%}")
        st.caption("Coverage describes recorded days, not device wear time.")
        ranking = unusual_days(index, start, end)
        if ranking:
            top = ranking[0]
            st.markdown("**Largest change from recent history**")
            st.write(f"{top['Date']:%B %d}: {top['Value']:,.1f} {METRICS[metric][1]}")
            st.caption(f"Prior 14-day median: {top['Prior median']:,.1f}. Based on {top['Baseline days']} earlier observations. This is a relative change, not a medical alert.")
        else:
            st.info("At least 7 earlier observations within 14 days are needed to rank changes.")
        st.download_button("Download summary", "\n".join(summary_lines(dataset, person, start, end)),
                           "healthkit_summary.txt", "text/plain")
    st.subheader("Patterns together")
    st.caption("Select two measures to see their relationship on days when both were recorded.")
    if len(metrics) > 1:
        a, b = st.columns(2)
        x = a.selectbox("First measure", metrics, format_func=lambda m: METRICS[m][0], key="x")
        y = b.selectbox("Second measure", metrics, index=1, format_func=lambda m: METRICS[m][0], key="y")
        if x != y:
            pairs = frame[[x, y]].dropna().reset_index()
            st.altair_chart(alt.Chart(pairs).mark_circle(size=65, color="#587f63", opacity=.7).encode(
                x=alt.X(f"{x}:Q", title=f"{METRICS[x][0]} ({METRICS[x][1]})", scale=alt.Scale(zero=False)),
                y=alt.Y(f"{y}:Q", title=f"{METRICS[y][0]} ({METRICS[y][1]})", scale=alt.Scale(zero=False)),
                tooltip=["date:T", alt.Tooltip(f"{x}:Q", format=".2f"), alt.Tooltip(f"{y}:Q", format=".2f")],
            ).properties(height=230).configure_view(stroke=None), use_container_width=True)
            st.caption(f"{len(pairs)} paired days. This view shows association, not cause or clinical risk.")
        else:
            st.info("Choose two different measures.")

elif page == "Compare periods":
    st.subheader("Two windows, one clear comparison")
    st.caption("Choose any two periods within this participant's record. Unequal coverage is shown explicitly.")
    midpoint = start + timedelta(days=max(0, (end - start).days // 2))
    col_a, col_b = st.columns(2)
    period_a = col_a.date_input("Period A", (start, midpoint), min_value=earliest, max_value=latest, key="period_a")
    period_b = col_b.date_input("Period B", (min(midpoint + timedelta(days=1), end), end), min_value=earliest, max_value=latest, key="period_b")
    if len(period_a) == 2 and len(period_b) == 2:
        results = pd.DataFrame(period_comparison(dataset, person, period_a, period_b))
        st.dataframe(results, hide_index=True, use_container_width=True,
                     column_config={"A coverage": st.column_config.NumberColumn(format="percent"),
                                    "B coverage": st.column_config.NumberColumn(format="percent")})
        metric = st.selectbox("Compare one metric", metrics, format_func=lambda m: METRICS[m][0], key="compare_metric")
        idx = dataset.indexes[(person, metric)]
        a, b = idx.query(*period_a), idx.query(*period_b)
        if a.mean is not None and b.mean is not None:
            delta = b.mean - a.mean
            st.info(f"{METRICS[metric][0]} changed by {delta:+,.2f} {METRICS[metric][1]} in observed-day mean. A: {a.count} observed days. B: {b.count} observed days.")
            values = pd.DataFrame({"Period": ["A", "B"], "Observed-day mean": [a.mean, b.mean]})
            st.altair_chart(alt.Chart(values).mark_bar(cornerRadiusTopLeft=7, cornerRadiusTopRight=7, size=90).encode(
                x="Period:N", y=alt.Y("Observed-day mean:Q", title=METRICS[metric][1]),
                color=alt.Color("Period:N", scale=alt.Scale(range=["#b6c8b0", "#245b49"]), legend=None),
                tooltip=["Period", alt.Tooltip("Observed-day mean:Q", format=".2f")],
            ).properties(height=300).configure_view(stroke=None), use_container_width=True)
        else:
            st.warning("One period has no observations for this metric; its mean and change remain unavailable.")
        st.download_button("Download comparison CSV", results.to_csv(index=False), "healthkit_comparison.csv", "text/csv")

else:
    st.subheader("The daily record")
    st.caption("Blank cells mean no observation. A recorded zero is kept as zero. CSV export follows the same rule.")
    selected = st.multiselect("Measures to show", metrics, default=metrics, format_func=lambda m: METRICS[m][0])
    only_complete = st.checkbox("Show only days with all selected measures")
    shown = frame[selected].copy()
    if only_complete and selected:
        shown = shown.dropna()
    st.dataframe(shown.rename(columns={m: f"{METRICS[m][0]} ({METRICS[m][1]})" for m in selected}),
                 use_container_width=True)
    st.download_button("Download selected daily CSV", shown.to_csv(), "healthkit_daily.csv", "text/csv")
    st.subheader("Data quality, at a glance")
    quality = []
    for metric in metrics:
        idx = dataset.indexes[(person, metric)]
        stats = idx.query(start, end)
        rows = idx.between(start, end)
        quality.append({"Metric": METRICS[metric][0], "Observed days": stats.count,
                        "Missing days": stats.calendar_days - stats.count,
                        "Coverage": f"{stats.coverage:.0%}",
                        "Source": ", ".join(sorted({r.source for r in rows})) or "No records"})
    st.dataframe(pd.DataFrame(quality), hide_index=True, use_container_width=True)
    metric = st.selectbox("Rank changes in", metrics, format_func=lambda m: METRICS[m][0], key="rank_metric")
    ranking = unusual_days(dataset.indexes[(person, metric)], start, end)
    st.caption("Change score compares each date with its preceding 14 calendar days, requiring 7 observed days. It is a descriptive ranking.")
    if ranking:
        st.dataframe(pd.DataFrame(ranking).head(10), hide_index=True, use_container_width=True)
    else:
        st.info("Not enough earlier observations to calculate change rankings.")
    with st.expander("Import details and limitations"):
        for note in dataset.notes:
            st.write(note)
        st.write("Public sample: PMData (Thambawita et al., MMSys 2020). https://datasets.simula.no/pmdata/")
        st.write("Device-specific metrics are kept separate. Observation coverage cannot establish that a device was worn for the whole day.")
        st.write("Apple imports select one source per metric to avoid double counting devices; partial overlaps within the same source may remain. Sleep bins end at local noon; DST elapsed-time corrections are not applied.")
        st.write("Public sample and uploaded data remain separate. No population health percentile or disease prediction is inferred.")

st.divider()
st.caption("HealthKit · Understand patterns, keep the context.  |  Public data: PMData, Thambawita et al. (2020), DOI 10.1145/3339825.3394926.")
