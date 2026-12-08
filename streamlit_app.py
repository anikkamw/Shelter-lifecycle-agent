import pandas as pd
import streamlit as st
from app import (
    AnimalRecord,
    ShelterLifecycleAgent,
    build_summary_dataframe,
    records_from_adoption_df,
    records_from_austin_df,
    resolve_csv_path,
)

st.set_page_config(page_title="Shelter Lifecycle Agent (ITAI 2372)", layout="wide")
st.title("Shelter Lifecycle Agent — Interactive Runner")
st.caption(
    "Perception -> Reasoning -> Action workflow across sample_adoption_5.csv, sample_austin_5.csv, and behavior support."
)


@st.cache_data
def load_records() -> list[AnimalRecord]:
    df_adopt = pd.read_csv(resolve_csv_path("sample_adoption_5.csv"))
    df_austin = pd.read_csv(resolve_csv_path("sample_austin_5.csv"))
    csv_records = records_from_adoption_df(df_adopt) + records_from_austin_df(df_austin)

    agent = ShelterLifecycleAgent()
    for rec in csv_records:
        agent.reason_and_act_intake_and_health(rec)
        if rec.health_cleared:
            agent.clear_quarantine_and_run_testing(rec, passed_behavior_and_handling=True)
            is_foster_case = "Foster" in rec.intake_notes or rec.animal_id in {"A786884", "A657188"}
            is_adoption_case = "Adoption" in rec.intake_notes or rec.animal_id in {"A706918", "A708452"}
            agent.evaluate_foster_and_adoption(
                rec,
                foster_fit=is_foster_case,
                adoption_approved=is_adoption_case,
            )
            if rec.adoption_eligible:
                adopted_date = "2017-05-13" if rec.animal_id == "15801" else "2026-12-08"
                agent.record_adoption(rec, adopted_on=adopted_date)

    support_case = AnimalRecord(
        animal_id="A999",
        animal_name="Toby",
        species="Dog",
        intake_source="Owner Surrender",
        intake_date="2026-12-07",
        intake_notes="Healthy dog; pulls hard on leash and startles easily during handling.",
    )
    agent.reason_and_act_intake_and_health(support_case)
    agent.clear_quarantine_and_run_testing(support_case, passed_behavior_and_handling=False)
    agent.evaluate_foster_and_adoption(support_case, foster_fit=False, adoption_approved=False)

    return csv_records + [support_case]


all_runs = load_records()
df_summary = build_summary_dataframe(all_runs)

st.subheader("Stage Summary Table")
st.dataframe(df_summary, width="stretch", hide_index=True)

selected_stage = st.selectbox(
    "Filter animals by lifecycle stage",
    options=["ALL"] + df_summary["Stage"].tolist(),
)

filtered_records = (
    all_runs
    if selected_stage == "ALL"
    else [rec for rec in all_runs if rec.stage == selected_stage]
)

st.subheader(f"Animal Records ({len(filtered_records)})")
for rec in filtered_records:
    with st.expander(f"{rec.animal_name} ({rec.animal_id}) — {rec.species} | Stage: {rec.stage}"):
        st.write(
            f"**Quarantine Required:** `{rec.quarantine_required}` | "
            f"**Health Cleared:** `{rec.health_cleared}` | "
            f"**Tested:** `{rec.readiness_tested}` (Passed: `{rec.readiness_passed}`)"
        )
        st.write(
            f"**Foster Eligible:** `{rec.foster_eligible}` | "
            f"**Adoption Eligible:** `{rec.adoption_eligible}` | "
            f"**Adoption Date:** `{rec.adoption_date or 'Not Adopted'}`"
        )
        if rec.foster_outreach_draft:
            st.info(rec.foster_outreach_draft)
        st.markdown("**Audit Log:**")
        for entry in rec.audit_log:
            st.write(f"- {entry}")
