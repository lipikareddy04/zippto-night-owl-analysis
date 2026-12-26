# Step-by-step (Windows, VS Code) — deadline 27 Dec 2026, 11:59 PM IST

These files only ADD to your repo. They do not overwrite `main.py`,
`clean_data.py`, `refund_check.py`, `sql_analysis.py` or `sql_results/`,
and your existing commits stay untouched.

## 1. Extract into your project
1. Download `acciojob-zippto-corrected.zip`.
2. Right-click it → Extract All.
3. Open the extracted folder, select everything inside
   (`app.py`, `prepare_dashboard.py`, `README.md`, `report.md`,
   `cfo-memo.md`, `walkthrough-notes.md`, `summary.txt`,
   `requirements.txt`, `experiment_validation.py`, `INSTRUCTIONS.md`,
   `data_clean` folder) and copy.
4. Paste into your existing project folder (the one with `clean_data.py`
   and the `cleaned_data` folder). If Windows asks, replace only files
   with these same names from the earlier add-on.

## 2. Install dependencies (VS Code terminal)
Open the project in VS Code, then Terminal → New Terminal:
```powershell
pip install -r requirements.txt
```

## 3. Regenerate dashboard data from YOUR cleaned files
```powershell
python prepare_dashboard.py
```
Expected check line: night orders 29,343 and store cost ₹2,060,800.
If it stops with a missing-column message, send that message for help —
do not guess column names. (The zip already contains aggregates so the
dashboard also runs before this step, but regenerating from your own
`cleaned_data/dashboard_orders.csv` and `dashboard_store_nights.csv`
is the correct final version.)

## 4. Test the dashboard locally
```powershell
streamlit run app.py
```
Check: full view shows night −₹21.52/order and day ₹97.17/order;
city filter works; selecting only some hour bands shows the
"before store cost" note; experiment table shows 0.6501 vs 0.7467.
Press Ctrl+C in the terminal to stop.

## 5. Optional: experiment uncertainty
```powershell
python experiment_validation.py
```
Only quote its confidence interval/p-value after checking the means
match Q12 (0.6501 vs 0.7467).

## 6. Commit and push (VS Code)
1. Click the Source Control icon (branch symbol) on the left.
2. Stage the new files (hover → +), or Stage All.
3. Message: `Add dashboard, report, CFO memo and walkthrough notes`
4. Click Commit, then Sync Changes / Push.
5. Open https://github.com/lipikareddy04/zippto-night-owl-analysis
   and confirm the new files are visible.

## 7. Deploy on Streamlit Community Cloud
1. Go to https://share.streamlit.io, sign in with GitHub.
2. New app → repository `lipikareddy04/zippto-night-owl-analysis`,
   branch `main`, main file path `app.py` → Deploy.
3. Wait for it to load, test the filters, copy the app URL.
4. Open the URL in an incognito/private window: it must open with
   no login.

## 8. Add the live link and push once more
Replace `[paste Streamlit URL after deployment]` in `README.md` and
`report.md` with the real URL, commit `Add live dashboard link`, push.

## 9. Submit on AccioJob (do this on 27 Dec morning, not at night)
Submit three links: GitHub repo, live Streamlit dashboard, report
(the `report.md` GitHub link is acceptable as a public report link),
plus the 3 lines from `summary.txt`. Tick the declaration, submit,
and screenshot the confirmation. Keep the dashboard live until 31 Jan.
Then rehearse with `walkthrough-notes.md` for the 20-minute AI
walkthrough (link arrives within 24 hours; 48 hours to take it).
