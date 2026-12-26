# Walkthrough notes — explain it in your own words

You do not need to memorise code. You need to explain five things clearly:
the problem, your cleaning decisions, the margin formula, the experiment,
and what you would test next. Practise out loud.

## 30-second problem statement
"Zippto launched midnight-to-4am delivery in four cities. Orders grew, but
the CFO asked whether night delivery actually makes money. I cleaned about
340 thousand raw order rows, answered 12 business questions with DuckDB SQL,
built the unit economics, checked the free-delivery experiment, and made a
dashboard and CFO memo. The answer: night loses ₹21.52 per order after fixed
store costs, mainly in Hyderabad and Gurugram."

## Cleaning decisions you must be able to explain
Order matters: exact deduplication first (1,133 removed), then test orders
(911), then city standardization, then UTC-to-IST conversion, then
standardized business-field deduplication (2,558 more), total duplicates
3,691, final cleaned rows 335,647, delivered orders 316,981.
- Why two dedupe stages? The same order could appear from two systems with
  different timestamp formats or city spellings, so exact matching alone
  misses duplicates; after standardizing those fields, the second pass
  catches them. The standardized pass excludes the original timestamp
  representation and source system, because those are exactly what differed.
- Why convert UTC to IST before night/day? Night is defined in IST
  (00:00–04:00). 102,224 raw rows were UTC-stamped; without +5:30 they
  would land in the wrong period.
- City spellings: Bangalore/BLR, Bombay, Gurgaon, HYD and trailing spaces
  would split one city into several groups, so they were standardized.
- Refunds: refund IDs end in `-R`; removing the suffix links all 10,005
  refunds to original delivered orders, with zero unmatched and zero
  customer/store/city mismatches. That check is in `refund_check.py`.

## Margin formula (say it slowly)
Net revenue = 0.22 × (GMV − discount) + delivery fee. Contribution =
net revenue − rider cost − packaging ₹7 − night store cost. Night store
cost is ₹2,300 per enabled store per night: 16 stores × 56 nights = 896
store-nights = ₹2,060,800. Night margin −₹21.52/order, day +₹97.17/order.
Key insight: night orders are profitable before the fixed store cost; there
are simply too few orders per store-night to cover it in weaker cities.
Break-even is about 47.22, so at least 48 whole orders per store-night
under average assumptions.
- If asked about refunds and double counting: headline margin follows the
  cost-sheet formula; net GMV already reflects refunds, so subtracting
  refunds again would double-count. A refund-adjusted view would be a
  labelled sensitivity, not the headline.

## City story
Hyderabad −₹52.14 and Gurugram −₹50.65 per night order; Mumbai −₹9.41;
Bengaluru −₹1.77. Same fixed cost, fewer night orders to spread it over in
the weaker cities. Recommendation is a test — consolidate/pause night
stores there and measure transfer versus lost demand — not a guaranteed win.

## Experiment (Q12)
Compare per assigned user, including people who never ordered; comparing
only orderers would bias the result. Control 0.6501, free delivery 0.7467
night orders per assigned user, +14.85% lift. Honest limit: orders up does
not automatically mean profit up, because the delivery fee is given away;
contribution per assigned user is the rollout metric. If asked for a
p-value or confidence interval, only quote numbers you have actually run
and verified with `experiment_validation.py`; otherwise say the effect size
is +14.85% and uncertainty checks are in that script.

## Demand quality
Night AOV is lower (₹475.08 vs ₹575.30) and refund rate higher (2.72% vs
1.81% of GMV), but on-time is better at night (80.31% vs 66.58%) and
85.72% of night customers repeat. So customers like it; economics, not
demand, are the problem.

## Where AI helped, and where it was wrong
AI helped draft code, dashboard and documentation and cross-check numbers.
It was wrong in an earlier draft: incorrect duplicate/test/cancelled counts,
wrong SQL engine name, and unverified experiment statistics. You caught
those by comparing against your executed DuckDB SQL results in
`sql_results/all_answers.txt` and removed anything unverified. That is a
good, honest AI-judgment answer.

## Likely probe questions
1. "Why not deduplicate only on order_id?" — Because duplicates arrived
   with different representations; two-stage dedupe after standardization
   is what the data needed, and final repeated delivered IDs are zero.
2. "What if store cost should not be charged to night?" — Then night looks
   profitable before fixed cost, but the stores are kept open for night
   delivery, so the CFO decision must include it; the report shows both
   views clearly.
3. "Could the experiment result be wrong?" — Possible limits: short window,
   novelty effect, and fee cost not in the order metric; that is why the
   recommendation is a contribution-based re-test, not immediate rollout.
4. "What would you build next?" — Daytime spillover of night customers,
   a demand forecast by store-night, and contribution per assigned user
   for the experiment.
5. "What broke while building?" — Pick one real example from your own work
   (for example refund linking or timestamp conversion) and explain the
   check that proved the fix, such as zero unmatched refunds.

## Numbers to know cold
316,981 delivered · 29,343 night orders (16.89%) · AOV ₹475.08 night /
₹575.30 day · margin −₹21.52 night / +₹97.17 day · Hyderabad worst
−₹52.14 · repeat 85.72% · refund 2.72% night / 1.81% day · duplicates
3,691 · UTC rows 102,224 · experiment +14.85%.
