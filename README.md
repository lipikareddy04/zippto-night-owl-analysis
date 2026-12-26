# Zippto Night Owl Analysis

AccioJob India AI Open Round 2 — Data Analyst (Gen AI), Build level.
**Question:** are midnight–4am grocery orders making or losing money?

Repository: https://github.com/lipikareddy04/zippto-night-owl-analysis
Live dashboard: https://zippto-night-owl-lipika.streamlit.app/

## Headline findings
- Night contribution: **−₹21.52/order** after fixed store costs;
  day: **+₹97.17/order** (since launch, 28 Sep 2026).
- Worst night cities: Hyderabad (−₹52.14), Gurugram (−₹50.65);
  Bengaluru (−₹1.77) is close to break-even.
- Night customers are loyal: 85.72% ordered at night at least twice.
- Free delivery lifted night orders per assigned user by 14.85%.

Full analysis: `report.md` · One-page decision memo: `cfo-memo.md`

## Tech stack
Python (Pandas) for cleaning, DuckDB SQL for the 12 business questions,
Streamlit for the dashboard.

## Project structure
```text
main.py                 entry point / exploration
clean_data.py           cleaning pipeline (see report.md methodology)
refund_check.py         refund reconciliation (-R suffix linking)
sql_analysis.py         DuckDB SQL for Q1-Q12
sql_results/            Q1.csv-Q12.csv and all_answers.txt (queries + outputs)
prepare_dashboard.py    builds small dashboard aggregates from cleaned_data/
app.py                  Streamlit dashboard
experiment_validation.py optional experiment uncertainty checks (verify first)
report.md               full report
cfo-memo.md             one-page CFO memo
walkthrough-notes.md    explanation notes for the AI walkthrough
summary.txt             3-line submission summary
data_clean/             small aggregates used by the dashboard (committed)
zippto raw data/        raw dataset (local only, not committed)
cleaned_data/           cleaned CSVs (local only, not committed)
```

## How to run
```bash
pip install -r requirements.txt
python clean_data.py
python refund_check.py
python sql_analysis.py
python prepare_dashboard.py
streamlit run app.py
```
Execution order matters: cleaning first, then refund checks and SQL, then
dashboard aggregates, then the dashboard. Raw and cleaned order-level data
stay local; only the small aggregates in `data_clean/` are committed.

## Deploy the dashboard (Streamlit Community Cloud)
1. Push this repository to GitHub (public).
2. Go to https://share.streamlit.io and sign in with GitHub.
3. New app → choose this repo, branch `main`, main file `app.py`.
4. Deploy, open the URL in an incognito window to confirm no login is
   needed, then paste the URL above and in `report.md`.

## Definitions
Night = placed 00:00 inclusive to 04:00 exclusive IST. Launch = 28 Sep 2026.
Net revenue = 0.22 × (GMV − discount) + delivery fee. Contribution =
net revenue − rider − packaging (₹7) − night store cost
(₹2,300 per scheduled store-night; 16 stores × 56 nights = ₹2,060,800).
