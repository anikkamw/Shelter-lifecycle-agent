# Shelter Lifecycle Agent (`ITAI 2372`)

A hybrid animal-shelter workflow agent built with Python and `pandas` that follows a **Perception -> Reasoning -> Action** loop to route intake records safely through health and quarantine checks, post-clearance readiness testing, behavior-support evaluation, foster outreach drafts, and adoption logging.

- **Live Streamlit App:** [Shelter Lifecycle Agent (ITAI 2372)](https://shelter-lifecycle-agent-xanphguxd39aatadvcftjg.streamlit.app/)
- **Colab Notebook:** `ITAI_2372_Final_Anikka_Williams.ipynb`
- **Standalone Script & App:** `app.py` and `streamlit_app.py`

## Features
- **Multi-Source CSV Ingestion:** Normalizes records from `sample_adoption_5.csv` and `sample_austin_5.csv` into `AnimalRecord` objects with safe fallbacks for missing or unnamed entries.
- **Deterministic Safety Gates:** Screens intake notes and conditions for illness or quarantine flags (such as rabies or sick intake status), placing flagged records in `QUARANTINE_HOLD` and blocking readiness testing, foster placement, or adoption until cleared.
- **Dataset Sourcing & Sampling:** Built `sample_adoption_5.csv` and `sample_austin_5.csv` by hand-selecting 5 diverse records from each of two Kaggle sources—[Animal Shelter Data Analysis](https://www.kaggle.com/code/maheshchauhan09/animal-shelter-data-analysis) and [We Care - Data Analytics for Animal Adoption](https://www.kaggle.com/code/jinbonnie/we-care-dataanalytics-for-animal-adoption/input)—paired with a behavior support test case (`Toby`, `A999`) for 11 total records.
- **Behavior Support & Foster Outreach:** Routes post-clearance animals that need handling or leash support (`NEEDS_BEHAVIOR_SUPPORT`) into targeted evaluation and generates coordinator-ready foster outreach drafts (`FOSTER_OUTREACH_ELIGIBLE`).
- **Adoption Logging & Audit Trail:** Records `adoption_date` for approved adoptions (`ADOPTED`), maintains a step-by-step `audit_log` per animal, and summarizes stage counts and shares across all 11 evaluated records (`ADOPTED`: 5, `FOSTER_OUTREACH_ELIGIBLE`: 3, `QUARANTINE_HOLD`: 2, `NEEDS_BEHAVIOR_SUPPORT`: 1).

## Setup Instructions
1. Clone or download this repository (`app.py`, `streamlit_app.py`, `requirements.txt`, `sample_adoption_5.csv`, `sample_austin_5.csv`, and `ITAI_2372_Final_Anikka_Williams.ipynb`).
2. Install dependencies:
   ```bash
   pip install -r requirements.txt


 Run the command-line workflow script:
  ```
python app.py 
  ```

Launch the interactive Streamlit interface locally:
  ```
streamlit run streamlit_app.py
  ```

## Technologies Used
- Python 3 (dataclasses, datetime, pathlib, typing)

- pandas for CSV loading, normalization, and stage summary tables

- Streamlit for the interactive web interface

- Google Colab & GitHub for development, testing, and version control
