# Zippto Night Owl — are late-night orders making or losing money?

AccioJob India AI Open, Round 2 — Data Analyst (Gen AI), Build level.
Repository: https://github.com/lipikareddy04/zippto-night-owl-analysis
Live dashboard: https://zippto-night-owl-lipika.streamlit.app/

## Executive summary
Night delivery (00:00–04:00 IST) attracts loyal demand but loses money at
current prices and store coverage. Since launch on 28 September 2026, night
orders contributed **−₹21.52 per order** after fixed store costs, while day
orders contributed **+₹97.17 per order**. The loss is concentrated in
Hyderabad (−₹52.14) and Gurugram (−₹50.65); Bengaluru (−₹1.77) is close to
break-even. Free night delivery increased night orders per assigned user by
14.85%, but that result alone does not prove it is profitable. The
recommendation is to test consolidation and pricing before expanding.

## Business problem
Zippto, a fictional 10-minute grocery app, launched midnight–4am delivery in
four cities. Orders grew, but the CFO needs evidence on whether night
delivery makes or loses money, whether to expand or shut it down, and whether
the free-night-delivery experiment worked. Definitions used throughout:
night = placed 00:00 inclusive to 04:00 exclusive IST; day = all other
times; since launch = on/after 28 September 2026; delivered orders only
unless a question states otherwise.

## Dataset description
About 340k raw order rows over 16 weeks, with customers, stores, riders,
promo/refund records, an experiment assignment table, a cost sheet and a data
dictionary. The data is intentionally messy, so cleaning decisions materially
affect the answers and are logged below. Analysis was done in Python
(Pandas) for cleaning (`clean_data.py`, `refund_check.py`, `main.py`) and
DuckDB SQL for the 12 business questions (`sql_analysis.py`, results in
`sql_results/all_answers.txt` and `sql_results/Q1.csv`–`Q12.csv`).

## Data-quality log and cleaning methodology
Methodology, in order: (1) exact deduplication; (2) test-order removal;
(3) city standardization; (4) UTC-to-IST timestamp conversion;
(5) standardized business-field deduplication excluding the original
timestamp representation and source system. Refund IDs carry a `-R` suffix;
removing it links every refund to its original delivered order.

| Check | Result |
|---|---:|
| Raw rows | 340,249 |
| Exact duplicates removed | 1,133 |
| Test orders removed after exact deduplication | 911 |
| Additional standardized duplicates removed | 2,558 |
| Total duplicates removed (Q10) | 3,691 |
| Final cleaned rows | 335,647 |
| Delivered orders (Q1) | 316,981 |
| Refund records | 10,005 |
| Cancelled orders | 8,661 |
| Raw UTC timestamp rows (Q11) | 102,224 |
| Repeated delivered order IDs after cleaning | 0 |
| Unmatched refunds after removing `-R` | 0 |
| Customer/store/city mismatches in refund matching | 0 |

City spellings (for example Bangalore/BLR, Bombay, Gurgaon, HYD, and values
with trailing spaces) were standardized to Bengaluru, Mumbai, Gurugram and
Hyderabad. Trailing spaces matter because, left alone, they create separate
city groups in aggregation rather than dropping records. Timestamps marked
UTC (`Z`, legacy POS) were converted to IST (+5:30) before assigning night
versus day; 102,224 raw rows carried UTC timestamps, so skipping this step
would misclassify night orders.

## The 12 business questions — validated answers
Queries are in `sql_analysis.py`; full query text and outputs are in
`sql_results/all_answers.txt`.

| # | Question (short) | Answer |
|---|---|---|
| Q1 | Delivered orders after cleaning | 316,981 |
| Q2 | Net GMV since launch, ranked | Bengaluru ₹32,123,771.74; Mumbai ₹29,164,027.49; Gurugram ₹17,017,372.66; Hyderabad ₹16,815,852.52 |
| Q3 | Night share since launch | 29,343 of 173,726 = 16.89% |
| Q4 | Average order value | Day ₹575.30; Night ₹475.08 |
| Q5 | On-time % | Day 66.58%; Night 80.31% |
| Q6 | Contribution margin/order | Day ₹97.17 (total ₹14,030,313.76); Night −₹21.52 (total −₹631,513.43) |
| Q7 | Most negative night city | Hyderabad −₹52.14 (Gurugram −₹50.65, Mumbai −₹9.41, Bengaluru −₹1.77) |
| Q8 | Night repeat rate (≥2 night orders) | 7,687 of 8,968 customers = 85.72% |
| Q9 | Refund rate (% of GMV) | Day 1.81%; Night 2.72% |
| Q10 | Duplicate rows removed | 3,691 |
| Q11 | Raw UTC timestamp rows | 102,224 |
| Q12 | Experiment: night orders/assigned user | Control 0.6501 (13,589/20,902); Free delivery 0.7467 (15,754/21,098); lift +14.85% |

## Unit economics
Official cost-sheet formula:

- Net revenue = 0.22 × (GMV − discount) + delivery fee
- Contribution margin = net revenue − rider cost − packaging cost
  − applicable night store operating cost
- Packaging ₹7/order; night rider cost ₹58/order
- Night store operating cost ₹2,300 per enabled store per night;
  16 night-enabled stores × 56 post-launch nights = 896 scheduled
  store-nights = ₹2,060,800. Zero-order store-nights: 0. Night orders at
  non-night-enabled stores: 0.

Night orders earn positive contribution before the fixed store cost, but not
enough to cover ₹2,300 per store-night at current order density. Break-even
is about 47.22 orders per store-night, i.e. at least 48 whole orders under
average assumptions. The headline margin above follows the cost-sheet
formula; any refund-adjusted view is a separate sensitivity analysis and
must state its assumption, because refunds are already reflected in net GMV
and must not be subtracted twice.

## City profitability
Bengaluru is nearly break-even at night (−₹1.77/order) and Mumbai is
moderately negative (−₹9.41), while Hyderabad (−₹52.14) and Gurugram
(−₹50.65) lose roughly fifty rupees on every night order. A single
all-city policy (expand everywhere or shut everywhere) would ignore this
split; city-level decisions fit the evidence better.

## Experiment analysis
Free delivery versus control was measured per **assigned** user, including
assigned users who never ordered, as the brief requires: 0.7467 versus
0.6501 night orders per assigned user, a +14.85% relative lift (Q12). This
shows free delivery caused more night orders under the experiment design,
subject to the usual uncertainty. Statistical uncertainty (confidence
interval, p-value) and randomisation-balance checks are calculated by the
separate `experiment_validation.py` script and are only quoted after its
outputs are verified against the actual dataset; they are not asserted here.
Orders alone do not prove profit: the delivery fee forgone must be compared
with incremental contribution before any rollout decision.

## Business recommendations (proposed tests, not guaranteed outcomes)
1. Do not expand night delivery to more cities yet.
2. Test consolidating or pausing night stores in Hyderabad and Gurugram;
   measure order transfer versus lost demand.
3. Test a night fee or minimum basket (around the ₹22 average gap, higher
   in weaker cities) and measure the demand response.
4. Keep Bengaluru/Mumbai night delivery while testing, since they are
   closest to break-even and night customers are loyal (85.72% repeat).
5. Re-test free delivery with contribution per assigned user as the metric.

## Assumptions and limitations
- Fictional dataset; results describe this data, not a real company.
- 56 nights since launch (28 Sep–22 Nov 2026 final delivered order);
  seasonality and long-run behaviour are unknown.
- Contribution excludes costs outside the cost sheet (for example rent
  beyond the store-night charge, marketing, and support overheads).
- Day orders bear no store-night cost in this formula, so day/night margins
  are comparable only under that stated convention.
- Whether night customers also order more in the daytime (spillover) was
  not part of the 12 questions and is not claimed.

## AI usage disclosure
AI tools assisted with drafting code, documentation and this report, and
with checking calculations. The underlying analysis scripts
(`clean_data.py`, `refund_check.py`, `sql_analysis.py`) were executed and
their outputs validated against the 12-question results before use; numbers
in this report come from those validated outputs, not from AI estimates.
One place AI-generated material was wrong: an earlier draft used incorrect
duplicate/test/cancelled counts, the wrong SQL engine name and unverified
experiment statistics. Those were caught by comparing against the executed
SQL results and corrected; unverified statistics were removed rather than
reported.

## CFO memo
See the separate one-page `cfo-memo.md`.

## Dashboard
Live dashboard: https://zippto-night-owl-lipika.streamlit.app/. It filters by city,
hour band and week, separates night versus day, and only subtracts fixed
store cost for complete night periods using actual scheduled store-nights,
so partial-hour views are labelled contribution before store cost.
