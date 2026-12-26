"""Zippto Night Owl dashboard — AccioJob India AI Open Round 2.

Run locally:  streamlit run app.py
Data: small aggregates in data_clean/ (regenerate with prepare_dashboard.py).

Fixed-cost rule (important): the ₹2,300 night store cost is a cost per
scheduled store-night, not per order or per hour. It is therefore only
subtracted when the view covers complete night periods (all hour bands)
for whole weeks and selected cities, using actual scheduled store-nights
from data_clean/store_nights_agg.csv. Under a partial hour-band filter the
dashboard shows contribution *before* store cost and says so, instead of
charging a whole store-night against a subset of orders.
"""
from pathlib import Path
import pandas as pd
import streamlit as st

BASE = Path(__file__).resolve().parent
st.set_page_config(page_title="Zippto Night Owl", layout="wide")
st.title("Zippto Night Owl — are late-night orders making or losing money?")
st.caption("Post-launch window from 28 Sep 2026. Night = placed 00:00 inclusive "
           "to 04:00 exclusive IST. Net revenue = 0.22 × (GMV − discount) + "
           "delivery fee. Contribution = net revenue − rider − packaging (₹7) "
           "− night store cost (₹2,300 per scheduled store-night).")


@st.cache_data
def load():
    agg = pd.read_csv(BASE / "data_clean" / "dashboard_agg.csv", parse_dates=["week_start"])
    sn = pd.read_csv(BASE / "data_clean" / "store_nights_agg.csv", parse_dates=["week_start"])
    rep = pd.read_csv(BASE / "data_clean" / "repeat_by_city.csv")
    return agg, sn, rep


agg, store_nights, repeat = load()
ALL_BANDS = sorted(agg.hour_band.unique())

c1, c2, c3 = st.columns(3)
cities = c1.multiselect("City", sorted(agg.city.unique()), default=sorted(agg.city.unique()))
bands = c2.multiselect("Hour band", ALL_BANDS, default=ALL_BANDS)
weeks = sorted(agg.week_start.dt.date.unique())
week_range = c3.select_slider("Week starting", options=weeks, value=(weeks[0], weeks[-1]))

if not cities or not bands:
    st.warning("Select at least one city and one hour band.")
    st.stop()

f = agg[agg.city.isin(cities) & agg.hour_band.isin(bands)
        & (agg.week_start.dt.date >= week_range[0])
        & (agg.week_start.dt.date <= week_range[1])].copy()
if f.empty or f.orders.sum() == 0:
    st.warning("No orders match these filters.")
    st.stop()

complete_periods = set(bands) == set(ALL_BANDS)
sn = store_nights[store_nights.city.isin(cities)
                  & (store_nights.week_start.dt.date >= week_range[0])
                  & (store_nights.week_start.dt.date <= week_range[1])]
night_store_cost = float(sn.store_cost.sum()) if complete_periods else 0.0

rows = []
for period in ["night", "day"]:
    g = f[f.period == period]
    orders = int(g.orders.sum())
    if orders == 0:
        continue
    contrib = float(g.contrib_pre_store.sum()) - (night_store_cost if period == "night" else 0)
    rows.append({
        "Segment": "Night (00:00–04:00)" if period == "night" else "Day",
        "Orders": orders,
        "GMV (₹)": round(float(g.gmv.sum()), 2),
        "Net GMV (₹)": round(float(g.net_gmv.sum()), 2),
        "AOV (₹)": round(float(g.gmv.sum()) / orders, 2),
        "On-time %": round(100 * float(g.on_time_orders.sum()) / orders, 2),
        "Refund rate % of GMV": round(100 * float(g.refund_amount.sum()) / float(g.gmv.sum()), 2)
        if g.gmv.sum() else 0,
        "Contribution/order (₹)": round(contrib / orders, 2),
    })
summary = pd.DataFrame(rows)

k1, k2, k3, k4 = st.columns(4)
night_row = summary[summary.Segment.str.startswith("Night")]
day_row = summary[summary.Segment == "Day"]
k1.metric("Orders in view", f"{int(f.orders.sum()):,}")
k2.metric("Night share", f"{100 * f[f.period=='night'].orders.sum() / f.orders.sum():.2f}%"
          if (f.period == "night").any() else "—")
k3.metric("Night contribution/order",
          f"₹{night_row['Contribution/order (₹)'].iloc[0]:,.2f}" if len(night_row) else "—")
k4.metric("Day contribution/order",
          f"₹{day_row['Contribution/order (₹)'].iloc[0]:,.2f}" if len(day_row) else "—")
if not complete_periods:
    st.info("Partial hour-band view: contribution above is *before* night store "
            "cost. Select all hour bands to see full night profitability, so a "
            "whole store-night is not charged against a subset of orders.")
else:
    st.caption(f"Night store cost in view: ₹{night_store_cost:,.0f} "
               f"({sn.store_nights.sum():,.0f} scheduled store-nights × ₹2,300). "
               "Full-period check: night −₹21.52/order, day ₹97.17/order.")

st.subheader("Night vs day")
st.dataframe(summary, use_container_width=True, hide_index=True)

st.subheader("City profitability (night, complete periods only)")
if complete_periods:
    city_rows = []
    for city in cities:
        g = f[(f.city == city) & (f.period == "night")]
        orders = int(g.orders.sum())
        cost = float(sn[sn.city == city].store_cost.sum())
        if orders:
            city_rows.append({"City": city, "Night orders": orders,
                              "Store cost (₹)": round(cost, 2),
                              "Contribution/order (₹)":
                                  round((float(g.contrib_pre_store.sum()) - cost) / orders, 2)})
    city_df = pd.DataFrame(city_rows).sort_values("Contribution/order (₹)")
    st.dataframe(city_df, use_container_width=True, hide_index=True)
    if not city_df.empty:
        st.bar_chart(city_df.set_index("City")["Contribution/order (₹)"])
else:
    st.write("Select all hour bands to see city night profitability.")

left, right = st.columns(2)
with left:
    st.subheader("Orders by week")
    st.line_chart(f.groupby(["week_start", "period"]).orders.sum().unstack(fill_value=0))
with right:
    st.subheader("GMV by city")
    st.bar_chart(f.groupby("city").gmv.sum())

st.subheader("Night repeat customers by city (since launch)")
rep = repeat[repeat.city_clean.isin(cities)].copy()
if not rep.empty and rep.night_customers.sum():
    rep["repeat_rate_%"] = (100 * rep.repeat_customers / rep.night_customers).round(2)
    st.dataframe(rep, use_container_width=True, hide_index=True)
    st.caption("Repeat = customer with ≥2 night orders since launch, counted once "
               "per city from distinct customers (not summed across periods). "
               "Overall validated: 7,687 of 8,968 = 85.72%.")

st.subheader("Free-night-delivery experiment (validated SQL result, Q12)")
exp = pd.DataFrame([
    {"Group": "Control", "Assigned users": 20902, "Night orders": 13589,
     "Night orders / assigned user": 0.6501},
    {"Group": "Free delivery", "Assigned users": 21098, "Night orders": 15754,
     "Night orders / assigned user": 0.7467},
])
st.dataframe(exp, use_container_width=True, hide_index=True)
st.caption("Relative lift +14.85% per assigned user (all assigned users in the "
           "denominator, not only people who ordered). Statistical uncertainty "
           "is calculated separately in experiment_validation.py and is only "
           "reported after verification.")

st.info("Headline: night delivery loses money after fixed store costs, worst in "
        "Hyderabad (−₹52.14/order) and Gurugram (−₹50.65), near break-even in "
        "Bengaluru (−₹1.77). Break-even needs about 47.22, i.e. at least 48 "
        "whole orders per store-night under average assumptions. See report.md.")
