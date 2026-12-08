from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import List, Optional
import pandas as pd


@dataclass
class AnimalRecord:
    animal_id: str
    animal_name: str
    species: str
    intake_source: str
    intake_date: str
    intake_notes: str
    quarantine_required: bool = False
    health_cleared: bool = False
    readiness_tested: bool = False
    readiness_passed: bool = False
    foster_eligible: bool = False
    foster_outreach_draft: Optional[str] = None
    adoption_eligible: bool = False
    adoption_date: Optional[str] = None
    stage: str = "INTAKE"
    audit_log: List[str] = field(default_factory=list)

    def log(self, message: str) -> None:
        self.audit_log.append(message)


class ShelterLifecycleAgent:
    """
    Hybrid shelter workflow agent following Perception -> Reasoning -> Action.
    Deterministic rules enforce medical/quarantine safety locks; helper methods
    generate structured summaries and foster outreach drafts for staff review.
    """

    QUARANTINE_KEYWORDS = ("rabies", "quarantine", "sick", "injured", "cough", "parvo", "contagious")

    def perceive(self, animal: AnimalRecord) -> dict:
        notes_lower = animal.intake_notes.lower()
        source_lower = animal.intake_source.lower()
        flagged_terms = [kw for kw in self.QUARANTINE_KEYWORDS if kw in notes_lower or kw in source_lower]
        return {
            "flagged_terms": flagged_terms,
            "has_medical_or_quarantine_flag": bool(flagged_terms) or animal.quarantine_required,
        }

    def reason_and_act_intake_and_health(self, animal: AnimalRecord) -> None:
        perception = self.perceive(animal)
        animal.log(f"[PERCEIVE] Inspected intake notes for {animal.animal_name} ({animal.animal_id}).")

        if perception["has_medical_or_quarantine_flag"]:
            animal.quarantine_required = True
            animal.health_cleared = False
            animal.foster_eligible = False
            animal.adoption_eligible = False
            animal.stage = "QUARANTINE_HOLD"
            terms = ", ".join(perception["flagged_terms"]) if perception["flagged_terms"] else "manual hold"
            animal.log(
                f"[REASON -> ACTION] Quarantine/medical hold triggered ({terms}). "
                "Blocked readiness testing, foster outreach, and adoption pending staff/vet clearance."
            )
        else:
            animal.quarantine_required = False
            animal.health_cleared = True
            animal.stage = "CLEARED_FOR_TESTING"
            animal.log(
                "[REASON -> ACTION] No quarantine or illness flags detected. "
                "Marked medically cleared and unlocked post-clearance readiness testing."
            )

    def clear_quarantine_and_run_testing(
        self,
        animal: AnimalRecord,
        passed_behavior_and_handling: bool,
        vet_cleared: bool = True,
    ) -> None:
        if not vet_cleared:
            animal.quarantine_required = True
            animal.health_cleared = False
            animal.stage = "QUARANTINE_HOLD"
            animal.log("[ACTION] Vet clearance not yet granted; remaining in QUARANTINE_HOLD.")
            return

        if animal.quarantine_required and not animal.health_cleared:
            animal.quarantine_required = False
            animal.health_cleared = True
            animal.log("[ACTION] Quarantine/medical hold cleared by staff/vet.")

        if not animal.health_cleared:
            animal.log("[BLOCKED] Cannot run readiness testing before health clearance.")
            return

        animal.readiness_tested = True
        animal.readiness_passed = passed_behavior_and_handling

        if passed_behavior_and_handling:
            animal.stage = "TESTED_READY"
            animal.log("[REASON -> ACTION] Post-clearance readiness/temperament check PASSED.")
        else:
            animal.foster_eligible = False
            animal.adoption_eligible = False
            animal.stage = "NEEDS_BEHAVIOR_SUPPORT"
            animal.log(
                "[REASON -> ACTION] Readiness check flagged support needs. "
                "Routed to behavior/support plan rather than immediate general adoption."
            )

    def evaluate_foster_and_adoption(
        self,
        animal: AnimalRecord,
        foster_fit: bool,
        adoption_approved: bool,
    ) -> None:
        if not animal.health_cleared or not animal.readiness_tested:
            animal.foster_eligible = False
            animal.adoption_eligible = False
            animal.log("[BLOCKED] Foster/adoption evaluation requires health clearance and readiness testing.")
            return

        if not animal.readiness_passed:
            animal.foster_eligible = foster_fit
            animal.adoption_eligible = False
            if foster_fit:
                animal.stage = "FOSTER_OUTREACH_ELIGIBLE"
                animal.foster_outreach_draft = self._draft_foster_outreach(animal, support_focus=True)
                animal.log("[REASON -> ACTION] Eligible for specialized/support foster outreach; draft created.")
            else:
                animal.stage = "NEEDS_BEHAVIOR_SUPPORT"
                animal.log("[REASON -> ACTION] Not yet eligible for foster or adoption; needs further evaluation.")
            return

        animal.foster_eligible = foster_fit
        animal.adoption_eligible = adoption_approved

        if foster_fit:
            animal.foster_outreach_draft = self._draft_foster_outreach(animal, support_focus=False)
            animal.log("[REASON -> ACTION] Eligible for foster outreach; outreach draft prepared for coordinator.")

        if adoption_approved:
            animal.stage = "ADOPTION_ELIGIBLE"
            animal.log("[REASON -> ACTION] Cleared and eligible for adoption.")
        elif foster_fit:
            animal.stage = "FOSTER_OUTREACH_ELIGIBLE"
        else:
            animal.stage = "TESTED_READY"

    def record_adoption(self, animal: AnimalRecord, adopted_on: Optional[str] = None) -> None:
        if animal.quarantine_required or not animal.health_cleared:
            animal.log("[BLOCKED] Cannot adopt an animal under quarantine or without health clearance.")
            return
        if not animal.adoption_eligible:
            animal.log("[BLOCKED] Animal is not yet marked adoption_eligible.")
            return

        final_date = adopted_on or date.today().isoformat()
        animal.adoption_date = final_date
        animal.foster_eligible = False
        animal.stage = "ADOPTED"
        animal.log(f"[ACTION] Adoption completed and logged with adoption_date = {final_date}.")

    @staticmethod
    def _draft_foster_outreach(animal: AnimalRecord, support_focus: bool) -> str:
        note_type = (
            "a foster home comfortable with routine decompression/support"
            if support_focus
            else "a short-term or pre-adoption foster home"
        )
        return (
            f"Foster Outreach Draft ({animal.animal_id} - {animal.animal_name}, {animal.species}): "
            f"Medically cleared and post-intake checked. Seeking {note_type}. "
            f"Intake source: {animal.intake_source} (arrived {animal.intake_date}). Pending coordinator review."
        )


def resolve_csv_path(filename: str) -> Path:
    candidates = [Path(f"/{filename}"), Path(filename), Path("data") / filename]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    raise FileNotFoundError(f"Could not find {filename} in /, current directory, or data/.")


def records_from_adoption_df(df: pd.DataFrame) -> List[AnimalRecord]:
    records = []
    for _, row in df.iterrows():
        animal_id = str(row.get("id", "")).strip()
        raw_name = row.get("animalname", "")
        name = str(raw_name).strip() if pd.notna(raw_name) and str(raw_name).strip() else f"Unnamed ({animal_id})"
        species = str(row.get("speciesname", "Unknown")).strip()
        intake_date = str(row.get("intakedate", "")).strip()
        reason = str(row.get("intakereason", "")).strip()
        movement = str(row.get("movementtype", "")).strip() if pd.notna(row.get("movementtype")) else ""
        move_date = str(row.get("movementdate", "")).strip() if pd.notna(row.get("movementdate")) else ""

        notes = f"Intake reason: {reason}."
        if movement:
            notes += f" Historical record movement: {movement}" + (f" on {move_date}." if move_date else ".")

        records.append(
            AnimalRecord(
                animal_id=animal_id,
                animal_name=name,
                species=species,
                intake_source=reason or "Shelter Intake",
                intake_date=intake_date,
                intake_notes=notes,
            )
        )
    return records


def records_from_austin_df(df: pd.DataFrame) -> List[AnimalRecord]:
    records = []
    for _, row in df.iterrows():
        animal_id = str(row.get("Animal ID", "")).strip()
        raw_name = row.get("Name", "")
        name = str(raw_name).strip() if pd.notna(raw_name) and str(raw_name).strip() else f"Unnamed ({animal_id})"
        species = str(row.get("Animal Type", "Unknown")).strip()
        intake_date = str(row.get("DateTime", "")).strip()
        intake_type = str(row.get("Intake Type", "")).strip()
        condition = str(row.get("Intake Condition", "")).strip()

        notes = f"Intake type: {intake_type}; condition: {condition}."
        records.append(
            AnimalRecord(
                animal_id=animal_id,
                animal_name=name,
                species=species,
                intake_source=intake_type or "Austin Intake",
                intake_date=intake_date,
                intake_notes=notes,
            )
        )
    return records


def print_summary(animal: AnimalRecord) -> None:
    print("=" * 68)
    print(f"{animal.animal_name} ({animal.animal_id}) | Species: {animal.species} | Stage: {animal.stage}")
    print(
        f"Quarantine Required: {animal.quarantine_required} | Health Cleared: {animal.health_cleared} | "
        f"Tested: {animal.readiness_tested} (Passed: {animal.readiness_passed})"
    )
    print(
        f"Foster Eligible: {animal.foster_eligible} | Adoption Eligible: {animal.adoption_eligible} | "
        f"Adoption Date: {animal.adoption_date or 'Not Adopted'}"
    )
    if animal.foster_outreach_draft:
        print(f"Outreach Draft: {animal.foster_outreach_draft}")
    print("Workflow Log:")
    for entry in animal.audit_log:
        print(f"  - {entry}")


def build_summary_dataframe(records: List[AnimalRecord]) -> pd.DataFrame:
    total_records = len(records)
    rows = []
    for stage_name in sorted({item.stage for item in records}):
        matching = [item for item in records if item.stage == stage_name]
        count = len(matching)
        pct = (count / total_records * 100) if total_records else 0.0
        names = ", ".join(item.animal_name for item in matching)
        rows.append(
            {
                "Stage": stage_name,
                "Count": count,
                "Share (%)": round(pct, 1),
                "Animals": names,
            }
        )
    return pd.DataFrame(rows).sort_values(by="Count", ascending=False).reset_index(drop=True)


def main() -> None:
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
        print_summary(rec)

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
    print_summary(support_case)

    all_runs = csv_records + [support_case]
    df_summary = build_summary_dataframe(all_runs)
    print("\n=== Stage Summary Table ===")
    print(df_summary.to_string(index=False))


if __name__ == "__main__":
    main()
