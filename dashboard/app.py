"""
Clinical Population Health Dashboard
Reads directly from the DuckDB warehouse produced by dbt.
"""
import os
from pathlib import Path

import duckdb
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ── config ────────────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Clinical Population Health",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)

DB_PATH = Path(__file__).parent.parent / "warehouse.duckdb"

PALETTE = px.colors.qualitative.Safe

# ── data loading ──────────────────────────────────────────────────────────────

@st.cache_data(ttl=300)
def load_table(query: str) -> pd.DataFrame:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    df = con.execute(query).df()
    con.close()
    return df


def patients() -> pd.DataFrame:
    return load_table("SELECT * FROM main_gold.gold_patient_summary")


def conditions() -> pd.DataFrame:
    return load_table("SELECT * FROM main_gold.gold_condition_prevalence ORDER BY prevalence_rank")


def encounters() -> pd.DataFrame:
    return load_table("SELECT * FROM main_gold.gold_encounter_metrics")


def medications() -> pd.DataFrame:
    return load_table("SELECT * FROM main_gold.gold_medication_adherence")


# ── sidebar ───────────────────────────────────────────────────────────────────

def sidebar_filters(df_patients: pd.DataFrame):
    st.sidebar.header("Filters")

    insurance = st.sidebar.multiselect(
        "Insurance type",
        sorted(df_patients["insurance_type"].unique()),
        default=sorted(df_patients["insurance_type"].unique()),
    )
    age_bands = st.sidebar.multiselect(
        "Age band",
        ["Under 18", "18-34", "35-49", "50-64", "65+"],
        default=["Under 18", "18-34", "35-49", "50-64", "65+"],
    )
    genders = st.sidebar.multiselect(
        "Gender",
        sorted(df_patients["gender"].unique()),
        default=sorted(df_patients["gender"].unique()),
    )
    risk_tiers = st.sidebar.multiselect(
        "Risk tier",
        ["Low", "Medium", "High"],
        default=["Low", "Medium", "High"],
    )
    return insurance, age_bands, genders, risk_tiers


# ── helpers ───────────────────────────────────────────────────────────────────

def metric_card(col, label: str, value, delta=None, fmt="{:,}"):
    col.metric(label, fmt.format(value) if isinstance(value, (int, float)) else value, delta)


# ── pages ─────────────────────────────────────────────────────────────────────

def page_overview(df: pd.DataFrame):
    st.header("Population Overview")

    c1, c2, c3, c4, c5 = st.columns(5)
    metric_card(c1, "Total Patients",      len(df))
    metric_card(c2, "High-Risk Patients",  (df["risk_tier"] == "High").sum())
    metric_card(c3, "Avg Active Conditions", round(df["active_conditions"].mean(), 1), fmt="{}")
    metric_card(c4, "Avg ER Visits",       round(df["er_visits"].mean(), 2), fmt="{}")
    metric_card(c5, "Avg Active Meds",     round(df["active_medications"].mean(), 1), fmt="{}")

    st.divider()
    col_l, col_r = st.columns(2)

    # Risk tier donut
    risk_counts = df["risk_tier"].value_counts().reset_index()
    risk_counts.columns = ["risk_tier", "count"]
    fig_risk = px.pie(
        risk_counts, names="risk_tier", values="count",
        hole=0.55,
        title="Patient Risk Tier Distribution",
        color="risk_tier",
        color_discrete_map={"Low": "#4CAF50", "Medium": "#FF9800", "High": "#F44336"},
    )
    fig_risk.update_traces(textinfo="percent+label")
    col_l.plotly_chart(fig_risk, use_container_width=True)

    # Age band bar
    age_order = ["Under 18", "18-34", "35-49", "50-64", "65+"]
    age_counts = (
        df["age_band"]
        .value_counts()
        .reindex(age_order, fill_value=0)
        .reset_index()
    )
    age_counts.columns = ["age_band", "count"]
    fig_age = px.bar(
        age_counts, x="age_band", y="count",
        title="Patients by Age Band",
        color="age_band", color_discrete_sequence=PALETTE,
    )
    fig_age.update_layout(showlegend=False, xaxis_title="Age Band", yaxis_title="Patients")
    col_r.plotly_chart(fig_age, use_container_width=True)

    # Insurance breakdown
    col_l2, col_r2 = st.columns(2)
    ins_counts = df.groupby("insurance_type").size().reset_index(name="count")
    fig_ins = px.bar(
        ins_counts.sort_values("count", ascending=True),
        x="count", y="insurance_type", orientation="h",
        title="Patients by Insurance Type",
        color="insurance_type", color_discrete_sequence=PALETTE,
    )
    fig_ins.update_layout(showlegend=False, yaxis_title="", xaxis_title="Patients")
    col_l2.plotly_chart(fig_ins, use_container_width=True)

    # Gender split
    gender_counts = df["gender"].value_counts().reset_index()
    gender_counts.columns = ["gender", "count"]
    fig_gender = px.pie(
        gender_counts, names="gender", values="count",
        hole=0.5, title="Gender Distribution",
        color_discrete_sequence=PALETTE,
    )
    col_r2.plotly_chart(fig_gender, use_container_width=True)


def page_conditions(df_cond: pd.DataFrame):
    st.header("Condition Prevalence")

    top_n = st.slider("Show top N conditions", 5, 14, 10)
    df_top = df_cond.head(top_n)

    fig = px.bar(
        df_top.sort_values("prevalence_pct"),
        x="prevalence_pct", y="condition_description",
        orientation="h",
        title=f"Top {top_n} Conditions by Population Prevalence",
        color="prevalence_pct",
        color_continuous_scale="Blues",
        labels={"prevalence_pct": "Prevalence (%)", "condition_description": ""},
    )
    fig.update_layout(coloraxis_showscale=False)
    st.plotly_chart(fig, use_container_width=True)

    col_l, col_r = st.columns(2)

    # Resolution rates
    fig_res = px.bar(
        df_top.sort_values("resolution_rate_pct", ascending=True),
        x="resolution_rate_pct", y="condition_description",
        orientation="h",
        title="Condition Resolution Rate (%)",
        color="resolution_rate_pct",
        color_continuous_scale="Greens",
        labels={"resolution_rate_pct": "Resolution Rate (%)", "condition_description": ""},
    )
    fig_res.update_layout(coloraxis_showscale=False)
    col_l.plotly_chart(fig_res, use_container_width=True)

    # By ICD-10 chapter
    chapter_counts = (
        df_cond.groupby("icd10_chapter")["patient_count"]
        .sum()
        .reset_index()
        .sort_values("patient_count", ascending=False)
    )
    fig_ch = px.bar(
        chapter_counts,
        x="patient_count", y="icd10_chapter", orientation="h",
        title="Diagnoses by ICD-10 Chapter",
        color="patient_count",
        color_continuous_scale="Purples",
        labels={"patient_count": "Patient Count", "icd10_chapter": ""},
    )
    fig_ch.update_layout(coloraxis_showscale=False)
    col_r.plotly_chart(fig_ch, use_container_width=True)

    st.subheader("Condition Detail Table")
    st.dataframe(
        df_top[["icd10_code", "condition_description", "patient_count",
                "prevalence_pct", "active_count", "resolved_count",
                "resolution_rate_pct", "avg_duration_days"]],
        use_container_width=True,
        hide_index=True,
    )


def page_encounters(df_enc: pd.DataFrame):
    st.header("Encounter Utilization")

    # Volume over time
    monthly = (
        df_enc.groupby(["encounter_year", "encounter_month"])["encounter_count"]
        .sum()
        .reset_index()
    )
    monthly["period"] = pd.to_datetime(
        monthly[["encounter_year", "encounter_month"]].rename(
            columns={"encounter_year": "year", "encounter_month": "month"}
        ).assign(day=1)
    )
    fig_trend = px.line(
        monthly.sort_values("period"),
        x="period", y="encounter_count",
        title="Monthly Encounter Volume",
        labels={"period": "Month", "encounter_count": "Encounters"},
        markers=True,
    )
    st.plotly_chart(fig_trend, use_container_width=True)

    col_l, col_r = st.columns(2)

    # By encounter class
    class_totals = (
        df_enc.groupby("encounter_class_label")["encounter_count"]
        .sum()
        .reset_index()
        .sort_values("encounter_count", ascending=False)
    )
    fig_class = px.bar(
        class_totals,
        x="encounter_class_label", y="encounter_count",
        title="Encounters by Class",
        color="encounter_class_label", color_discrete_sequence=PALETTE,
        labels={"encounter_class_label": "Class", "encounter_count": "Encounters"},
    )
    fig_class.update_layout(showlegend=False)
    col_l.plotly_chart(fig_class, use_container_width=True)

    # Avg LOS by class
    los_by_class = (
        df_enc.groupby("encounter_class_label")
        .apply(lambda g: (g["avg_los_days"] * g["encounter_count"]).sum() / g["encounter_count"].sum())
        .reset_index(name="weighted_avg_los")
    )
    fig_los = px.bar(
        los_by_class.sort_values("weighted_avg_los", ascending=False),
        x="encounter_class_label", y="weighted_avg_los",
        title="Avg Length of Stay by Encounter Class (days)",
        color="encounter_class_label", color_discrete_sequence=PALETTE,
        labels={"encounter_class_label": "Class", "weighted_avg_los": "Avg LOS (days)"},
    )
    fig_los.update_layout(showlegend=False)
    col_r.plotly_chart(fig_los, use_container_width=True)

    # By insurance
    col_l2, col_r2 = st.columns(2)
    ins_enc = (
        df_enc.groupby("insurance_type")["encounter_count"]
        .sum()
        .reset_index()
        .sort_values("encounter_count", ascending=True)
    )
    fig_ins = px.bar(
        ins_enc,
        x="encounter_count", y="insurance_type", orientation="h",
        title="Encounters by Insurance Type",
        color="insurance_type", color_discrete_sequence=PALETTE,
        labels={"insurance_type": "", "encounter_count": "Encounters"},
    )
    fig_ins.update_layout(showlegend=False)
    col_l2.plotly_chart(fig_ins, use_container_width=True)

    # By age band
    age_enc = (
        df_enc.groupby("age_band")["encounter_count"]
        .sum()
        .reindex(["Under 18", "18-34", "35-49", "50-64", "65+"], fill_value=0)
        .reset_index()
    )
    fig_age = px.bar(
        age_enc,
        x="age_band", y="encounter_count",
        title="Encounters by Age Band",
        color="age_band", color_discrete_sequence=PALETTE,
        labels={"age_band": "Age Band", "encounter_count": "Encounters"},
    )
    fig_age.update_layout(showlegend=False)
    col_r2.plotly_chart(fig_age, use_container_width=True)


def page_medications(df_med: pd.DataFrame):
    st.header("Medication Adherence")

    # Top 15 medications by prescription volume
    top_meds = (
        df_med.groupby("medication_name")
        .agg(
            prescription_count=("prescription_count", "sum"),
            active_count=("active_count", "sum"),
            stopped_count=("stopped_count", "sum"),
            avg_days=("avg_days_on_medication", "mean"),
        )
        .reset_index()
        .sort_values("prescription_count", ascending=False)
        .head(15)
    )
    top_meds["active_rate_pct"] = (
        top_meds["active_count"] / top_meds["prescription_count"] * 100
    ).round(1)

    fig_top = px.bar(
        top_meds.sort_values("prescription_count"),
        x="prescription_count", y="medication_name", orientation="h",
        title="Top 15 Medications by Prescription Volume",
        color="active_rate_pct",
        color_continuous_scale="RdYlGn",
        range_color=[0, 100],
        labels={"prescription_count": "Prescriptions", "medication_name": "",
                "active_rate_pct": "Active Rate (%)"},
    )
    st.plotly_chart(fig_top, use_container_width=True)

    col_l, col_r = st.columns(2)

    # Active rate by drug class
    class_adh = (
        df_med.groupby("drug_class")
        .agg(
            total=("prescription_count", "sum"),
            active=("active_count", "sum"),
        )
        .reset_index()
    )
    class_adh["active_rate_pct"] = (class_adh["active"] / class_adh["total"] * 100).round(1)
    fig_class = px.bar(
        class_adh.sort_values("active_rate_pct"),
        x="active_rate_pct", y="drug_class", orientation="h",
        title="Active Prescription Rate by Drug Class (%)",
        color="active_rate_pct",
        color_continuous_scale="RdYlGn",
        range_color=[0, 100],
        labels={"active_rate_pct": "Active Rate (%)", "drug_class": ""},
    )
    fig_class.update_layout(coloraxis_showscale=False)
    col_l.plotly_chart(fig_class, use_container_width=True)

    # Avg days on medication by drug class
    days_class = (
        df_med.groupby("drug_class")["avg_days_on_medication"]
        .mean()
        .round(0)
        .reset_index()
        .sort_values("avg_days_on_medication", ascending=True)
    )
    fig_days = px.bar(
        days_class,
        x="avg_days_on_medication", y="drug_class", orientation="h",
        title="Avg Days on Medication by Drug Class",
        color="avg_days_on_medication",
        color_continuous_scale="Blues",
        labels={"avg_days_on_medication": "Avg Days", "drug_class": ""},
    )
    fig_days.update_layout(coloraxis_showscale=False)
    col_r.plotly_chart(fig_days, use_container_width=True)

    # Active rate by insurance
    col_l2, col_r2 = st.columns(2)
    ins_adh = (
        df_med.groupby("insurance_type")
        .agg(total=("prescription_count", "sum"), active=("active_count", "sum"))
        .reset_index()
    )
    ins_adh["active_rate_pct"] = (ins_adh["active"] / ins_adh["total"] * 100).round(1)
    fig_ins = px.bar(
        ins_adh.sort_values("active_rate_pct"),
        x="active_rate_pct", y="insurance_type", orientation="h",
        title="Active Rx Rate by Insurance Type (%)",
        color="active_rate_pct",
        color_continuous_scale="RdYlGn",
        range_color=[0, 100],
        labels={"active_rate_pct": "Active Rate (%)", "insurance_type": ""},
    )
    fig_ins.update_layout(coloraxis_showscale=False)
    col_l2.plotly_chart(fig_ins, use_container_width=True)

    # Active rate by age band
    age_adh = (
        df_med.groupby("age_band")
        .agg(total=("prescription_count", "sum"), active=("active_count", "sum"))
        .reset_index()
    )
    age_adh["active_rate_pct"] = (age_adh["active"] / age_adh["total"] * 100).round(1)
    fig_age_adh = px.bar(
        age_adh,
        x="age_band", y="active_rate_pct",
        title="Active Rx Rate by Age Band (%)",
        color="age_band", color_discrete_sequence=PALETTE,
        labels={"active_rate_pct": "Active Rate (%)", "age_band": "Age Band"},
    )
    fig_age_adh.update_layout(showlegend=False)
    col_r2.plotly_chart(fig_age_adh, use_container_width=True)


def page_patient_explorer(df: pd.DataFrame):
    st.header("Patient Explorer")

    search = st.text_input("Search by Patient ID or name")
    if search:
        mask = (
            df["patient_id"].str.contains(search, case=False) |
            df["full_name"].str.contains(search, case=False)
        )
        df = df[mask]

    sort_col = st.selectbox(
        "Sort by",
        ["total_conditions", "er_visits", "total_encounters",
         "active_medications", "age_years"],
        index=0,
    )
    df = df.sort_values(sort_col, ascending=False)

    display_cols = [
        "patient_id", "full_name", "age_years", "age_band", "gender",
        "insurance_type", "risk_tier", "active_conditions",
        "er_visits", "inpatient_stays", "active_medications",
    ]
    st.dataframe(
        df[display_cols].reset_index(drop=True),
        use_container_width=True,
        hide_index=True,
        column_config={
            "risk_tier": st.column_config.TextColumn(
                "Risk Tier",
                help="Low / Medium / High based on conditions and ER utilization",
            ),
            "active_conditions": st.column_config.NumberColumn("Active Dx"),
            "active_medications": st.column_config.NumberColumn("Active Rx"),
        },
    )
    st.caption(f"Showing {len(df):,} patients")


# ── main ──────────────────────────────────────────────────────────────────────

def main():
    if not DB_PATH.exists():
        st.error(
            f"Warehouse not found at `{DB_PATH}`. "
            "Run `dbt seed && dbt run` from the project root first."
        )
        st.stop()

    df_patients   = patients()
    df_conditions = conditions()
    df_encounters = encounters()
    df_meds       = medications()

    insurance, age_bands, genders, risk_tiers = sidebar_filters(df_patients)

    # Apply sidebar filters to patient-level data
    filtered = df_patients[
        df_patients["insurance_type"].isin(insurance) &
        df_patients["age_band"].isin(age_bands) &
        df_patients["gender"].isin(genders) &
        df_patients["risk_tier"].isin(risk_tiers)
    ]

    st.title("🏥 Clinical Population Health Dashboard")
    st.caption(
        f"Data as of model run · {len(filtered):,} patients shown "
        f"(of {len(df_patients):,} total) · DuckDB + dbt pipeline"
    )

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "Overview", "Conditions", "Encounters", "Medications", "Patient Explorer"
    ])

    with tab1:
        page_overview(filtered)
    with tab2:
        page_conditions(df_conditions)
    with tab3:
        page_encounters(df_encounters)
    with tab4:
        page_medications(df_meds)
    with tab5:
        page_patient_explorer(filtered)


if __name__ == "__main__":
    main()
