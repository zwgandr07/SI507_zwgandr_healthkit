"""HealthKit Streamlit app: trends, period comparisons, and record exploration."""

from datetime import timedelta
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from healthkit.analysis import daily_table, period_comparison, summary_lines, unusual_days
from healthkit.io import load_apple, load_csv
from healthkit.models import METRICS

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title="HealthKit", page_icon="◉", layout="wide")
st.markdown("""<style>
[data-testid="stSidebar"] {background:#f4f6f5;border-right:1px solid #dce2df}
.block-container {max-width:1240px;padding-bottom:3rem}
h1,h2,h3 {letter-spacing:-.035em}
[data-testid="stMetric"] {background:#fff;border:1px solid #dce2df;border-radius:10px;padding:.85rem 1rem}
[data-testid="stMetricValue"] {font-variant-numeric:tabular-nums;color:#193f32}
.card-note {white-space:nowrap;font-size:.8rem;color:#52645b;margin:0 .15rem}
.st-key-page [role="radiogroup"] {gap:.25rem;padding:.25rem;background:#edf1ef;border-radius:.65rem;width:fit-content}
.st-key-page [role="radiogroup"] label {margin:0;padding:.35rem .8rem;border-radius:.45rem}
.st-key-page label:has(input:checked) {background:white;box-shadow:0 1px 3px #1c362521}
.st-key-page label:focus-within {outline:2px solid #245b49}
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
    source = st.radio("Data source", ["Explore the sample", "Upload my data"], key="data_source")
    dataset = None
    if source == "Explore the sample":
        try:
            dataset = public_data()
        except (FileNotFoundError, ValueError) as exc:
            st.error(f"Sample unavailable: {exc}")
            st.info("Run python scripts/fetch_pmdata.py, then refresh.")
    else:
        st.caption("Apple Health → Profile → Export All Health Data.")
        file = st.file_uploader("Apple export or normalized CSV", type=["xml", "zip", "csv"])
        with st.expander("Device settings"):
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
        st.caption("Uploads are processed in server memory for this session.")
    if dataset is not None:
        person = dataset.subjects[0] if len(dataset.subjects) == 1 else st.selectbox("Participant", dataset.subjects, key="participant")
        earliest, latest = dataset.span(person)
st.title("HealthKit")
if dataset is None:
    st.info("Select a file under Upload my data to open your dashboard.")
    st.stop()

page = st.radio("View", ["Overview", "Compare periods", "Records & quality"], horizontal=True,
                label_visibility="collapsed", key="page")
st.text(f"{dataset.name} · {person}")
start, end = max(earliest, latest - timedelta(days=29)), latest
if page != "Compare periods":
    dates = st.sidebar.date_input("Date range", (start, end), min_value=earliest,
                                  max_value=latest, key="date_range")
    if len(dates) != 2:
        st.info("Select an end date to see records.")
        st.stop()
    start, end = dates
metrics = dataset.metrics(person)
frame = daily_table(dataset, person, start, end)

if page == "Overview":
    core = [m for m in ["steps", "sleep_hours", "resting_hr", "active_minutes", "weight", "heart_rate"] if m in metrics][:4]
    for column, metric in zip(st.columns(len(core)), core):
        stats = dataset.indexes[(person, metric)].query(start, end)
        value = "—" if stats.mean is None else f"{stats.mean:,.0f}" if metric == "steps" else f"{stats.mean:,.1f}"
        with column:
            st.metric(METRICS[metric][0], value + (" " + METRICS[metric][1] if metric != "steps" else ""))
            st.markdown(f'<p class="card-note">Avg · {stats.count}/{stats.calendar_days} days</p>', unsafe_allow_html=True)
    st.write("")
    left, right = st.columns([2.2, 1], gap="large")
    with left:
        st.subheader("Daily trend")
        metric = st.selectbox("Metric", metrics, format_func=lambda m: METRICS[m][0], key="overview_metric")
        smooth = st.toggle("7-day average", value=True)
        st.altair_chart(line_chart(frame, metric, smooth), use_container_width=True)
    with right:
        st.subheader("Selected metric")
        index = dataset.indexes[(person, metric)]
        stats = index.query(start, end)
        st.metric("Days with a record", f"{stats.coverage:.0%}")
        ranking = unusual_days(index, start, end)
        if ranking:
            top = ranking[0]
            st.markdown("**Largest change**")
            st.write(f"{top['Date']:%B %d}: {top['Value']:,.1f} {METRICS[metric][1]}")
            st.caption(f"Baseline median {top['Prior median']:,.1f} · {top['Baseline days']} recorded days")
        else:
            st.info("At least 7 earlier observations within 14 days are needed to rank changes.")
        st.download_button("Download summary", "\n".join(summary_lines(dataset, person, start, end)),
                           "healthkit_summary.txt", "text/plain")
    if len(metrics) > 1:
        with st.expander("Compare two metrics"):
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
                st.caption(f"{len(pairs)} paired days")
            else:
                st.info("Choose two different measures.")

elif page == "Compare periods":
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
            st.info(f"{METRICS[metric][0]} changed by {delta:+,.2f} {METRICS[metric][1]} · A {a.count} days / B {b.count} days")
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
        st.info("Select both dates for each period.")

else:
    st.subheader("Daily records")
    st.caption("Blank = no record.")
    selected = st.multiselect("Measures to show", metrics, default=metrics, format_func=lambda m: METRICS[m][0])
    only_complete = st.checkbox("Show only days with all selected measures")
    shown = frame[selected].copy()
    if only_complete and selected:
        shown = shown.dropna()
    st.dataframe(shown.rename(columns={m: f"{METRICS[m][0]} ({METRICS[m][1]})" for m in selected}),
                 use_container_width=True)
    st.download_button("Download selected daily CSV", shown.to_csv(), "healthkit_daily.csv", "text/csv")
    st.subheader("Coverage by metric")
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
    st.caption("Baseline: prior 14 days, minimum 7 recorded.")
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

