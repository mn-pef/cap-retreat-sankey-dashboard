import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import os

# -------------------------------------------------------------------------
# 1. PAGE SETUP & DATA LOADING
# -------------------------------------------------------------------------
st.set_page_config(page_title="Student Cohort Sankey Dashboard", layout="wide")
st.title("Student Cohort Graduation & Matriculation Sankey Diagram")

csv_file_path = "Source_Data.csv"

if not os.path.exists(csv_file_path):
    st.error(f"Could not find '{csv_file_path}'. Please place it in the same directory as app.py.")
    st.stop()

@st.cache_data
def load_data():
    df = pd.read_csv(csv_file_path)

    # Standardize column mapping
    col_hs = "High School"
    col_year = "Class Year"
    col_gender = "Gender"
    col_race = "Race"
    col_elg = "Eligibility Status"
    col_stage2 = "Service Category"
    col_stage3 = "Graduated"
    col_college = "Matriculated"  # Contains college names or "Did not enroll"

    # Clean missing values
    df[col_stage2] = df[col_stage2].fillna("Unknown Services")
    df[col_stage3] = df[col_stage3].fillna("Unknown Grad Status")
    
    # Clean college strings
    df[col_college] = df[col_college].astype(str).str.strip()

    # Function to determine Stage 4 (Binary) vs Stage 5 (College Name or Did Not Enroll)
    def parse_enrollment(val):
        val_lower = val.lower()
        non_enrolled_terms = [
            "did not enroll", 
            "not enrolled", 
            "not matriculated", 
            "none", 
            "nan", 
            "", 
            "null"
        ]
        if val_lower in non_enrolled_terms:
            return "Not Enrolled", "Did Not Enroll"
        else:
            return "Enrolled", val  # Preserves college name for Stage 5

    parsed_stages = df[col_college].apply(parse_enrollment)
    df["Stage 4 Raw"] = [p[0] for p in parsed_stages]
    df["Stage 5 Raw"] = [p[1] for p in parsed_stages]

    # Distinct stage node labels for Plotly grouping
    df["Stage 1"] = "12th Grade Cohort"
    df["Stage 2"] = "Services: " + df[col_stage2].astype(str)
    df["Stage 3"] = "Grad: " + df[col_stage3].astype(str)
    df["Stage 4"] = "Status: " + df["Stage 4 Raw"]
    df["Stage 5"] = "College: " + df["Stage 5 Raw"]

    return df, col_hs, col_year, col_gender, col_race, col_elg, col_stage2, col_stage3, col_college

df, col_hs, col_year, col_gender, col_race, col_elg, col_stage2, col_stage3, col_college = load_data()

# -------------------------------------------------------------------------
# 2. SIDEBAR FILTERS
# -------------------------------------------------------------------------
st.sidebar.header("1. Demographic Filters")

hs_options = ["All"] + sorted([str(x) for x in df[col_hs].dropna().unique()])
selected_hs = st.sidebar.selectbox("High School", hs_options)

year_options = ["All"] + sorted([str(x) for x in df[col_year].dropna().unique()])
selected_year = st.sidebar.selectbox("Class Year", year_options)

gender_options = ["All"] + sorted([str(x) for x in df[col_gender].dropna().unique()])
selected_gender = st.sidebar.selectbox("Gender", gender_options)

race_options = ["All"] + sorted([str(x) for x in df[col_race].dropna().unique()])
selected_race = st.sidebar.selectbox("Race", race_options)

elg_options = ["All"] + sorted([str(x) for x in df[col_elg].dropna().unique()])
selected_elg = st.sidebar.selectbox("Eligibility Status", elg_options)

st.sidebar.markdown("---")
st.sidebar.header("2. Stage Stream Isolation")

stg2_options = ["All"] + sorted([str(x) for x in df[col_stage2].dropna().unique()])
selected_stg2 = st.sidebar.selectbox("Isolate Service Category (Stage 2)", stg2_options)

stg3_options = ["All"] + sorted([str(x) for x in df[col_stage3].dropna().unique()])
selected_stg3 = st.sidebar.selectbox("Isolate Graduation Status (Stage 3)", stg3_options)

stg4_options = ["All"] + sorted([str(x) for x in df["Stage 4 Raw"].dropna().unique()])
selected_stg4 = st.sidebar.selectbox("Isolate Enrolled Status (Stage 4)", stg4_options)

stg5_options = ["All"] + sorted([str(x) for x in df["Stage 5 Raw"].dropna().unique()])
selected_stg5 = st.sidebar.selectbox("Isolate College / Institution (Stage 5)", stg5_options)

# Apply all filters
filtered_df = df.copy()

if selected_hs != "All":
    filtered_df = filtered_df[filtered_df[col_hs].astype(str) == selected_hs]
if selected_year != "All":
    filtered_df = filtered_df[filtered_df[col_year].astype(str) == selected_year]
if selected_gender != "All":
    filtered_df = filtered_df[filtered_df[col_gender].astype(str) == selected_gender]
if selected_race != "All":
    filtered_df = filtered_df[filtered_df[col_race].astype(str) == selected_race]
if selected_elg != "All":
    filtered_df = filtered_df[filtered_df[col_elg].astype(str) == selected_elg]

if selected_stg2 != "All":
    filtered_df = filtered_df[filtered_df[col_stage2].astype(str) == selected_stg2]
if selected_stg3 != "All":
    filtered_df = filtered_df[filtered_df[col_stage3].astype(str) == selected_stg3]
if selected_stg4 != "All":
    filtered_df = filtered_df[filtered_df["Stage 4 Raw"] == selected_stg4]
if selected_stg5 != "All":
    filtered_df = filtered_df[filtered_df["Stage 5 Raw"] == selected_stg5]

st.markdown(f"**Showing flow for {len(filtered_df)} student records**")

# -------------------------------------------------------------------------
# 3. BUILD 5-STAGE SANKEY DIAGRAM
# -------------------------------------------------------------------------
if len(filtered_df) == 0:
    st.warning("No students match the selected filter combination.")
else:
    # Stage 1 -> Stage 2
    f1 = filtered_df.groupby(["Stage 1", "Stage 2"]).size().reset_index(name="value")
    f1.columns = ["source", "target", "value"]

    # Stage 2 -> Stage 3
    f2 = filtered_df.groupby(["Stage 2", "Stage 3"]).size().reset_index(name="value")
    f2.columns = ["source", "target", "value"]

    # Stage 3 -> Stage 4 (Grad Status -> Enrolled / Not Enrolled)
    f3 = filtered_df.groupby(["Stage 3", "Stage 4"]).size().reset_index(name="value")
    f3.columns = ["source", "target", "value"]

    # Stage 4 -> Stage 5 (Enrolled / Not Enrolled -> College or Did Not Enroll)
    f4 = filtered_df.groupby(["Stage 4", "Stage 5"]).size().reset_index(name="value")
    f4.columns = ["source", "target", "value"]

    flows = pd.concat([f1, f2, f3, f4], ignore_index=True)

    # Unique node mapping
    unique_nodes = list(pd.unique(flows[["source", "target"]].values.ravel("K")))
    node_map = {node_name: i for i, node_name in enumerate(unique_nodes)}

    sources = flows["source"].map(node_map).tolist()
    targets = flows["target"].map(node_map).tolist()
    values = flows["value"].tolist()

    # Pre-calculate totals for percentages
    source_totals = flows.groupby("source")["value"].sum().to_dict()
    target_totals = flows.groupby("target")["value"].sum().to_dict()

    # Tooltips
    hover_messages = []
    for _, row in flows.iterrows():
        src = row["source"]
        tgt = row["target"]
        val = row["value"]

        src_tot = source_totals.get(src, val)
        tgt_tot = target_totals.get(tgt, val)

        pct_of_source = (val / src_tot * 100) if src_tot > 0 else 0
        pct_of_target = (val / tgt_tot * 100) if tgt_tot > 0 else 0

        src_clean = src.split(": ", 1)[-1]
        tgt_clean = tgt.split(": ", 1)[-1]

        msg = (
            f"<b>{src_clean} ➔ {tgt_clean}</b><br><br>"
            f"• Count: <b>{val:,} students</b><br>"
            f"• <b>{pct_of_source:.1f}%</b> of {src_clean} total ({src_tot:,})<br>"
            f"• <b>{pct_of_target:.1f}%</b> of {tgt_clean} total ({tgt_tot:,})"
        )
        hover_messages.append(msg)

    # Clean display labels for nodes
    display_labels = [node.split(": ", 1)[-1] if ": " in node else node for node in unique_nodes]

    fig = go.Figure(
        data=[
            go.Sankey(
                node=dict(
                    pad=15,
                    thickness=20,
                    line=dict(color="black", width=0.5),
                    label=display_labels,
                    color="#2b5c8f",
                ),
                link=dict(
                    source=sources,
                    target=targets,
                    value=values,
                    customdata=hover_messages,
                    hovertemplate="%{customdata}<extra></extra>",
                    color="rgba(180, 200, 220, 0.4)",
                ),
            )
        ]
    )

    fig.update_layout(font_size=11, height=750, margin=dict(l=10, r=10, t=20, b=20))
    st.plotly_chart(fig, use_container_width=True)
