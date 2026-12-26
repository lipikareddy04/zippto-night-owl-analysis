"""Generate lightweight dashboard aggregates from Lipika's cleaned files.

Run from the repository root:
    python prepare_dashboard.py

Inputs (already produced by clean_data.py / refund_check.py / sql_analysis.py):
    cleaned_data/dashboard_orders.csv
    cleaned_data/dashboard_store_nights.csv

Outputs (small enough to commit to GitHub):
    data_clean/dashboard_agg.csv
    data_clean/store_nights_agg.csv
    data_clean/repeat_by_city.csv   (only if customer_id is present)

Expected columns in dashboard_orders.csv (aliases in brackets are accepted):
    order_date or created_at_ist/created_at [timestamp, IST],
    city, period ('night'/'day') or hour, gmv, net_gmv or refund_amount,
    contribution_before_store_cost [contrib_pre_store], on_time,
    customer_id (optional, needed for repeat rate)
Expected columns in dashboard_store_nights.csv:
    week_start or night_date/date, city,
    fixed_store_cost [store_cost] or store_nights
If a required column is missing the script stops and prints what it found,
so nothing is silently guessed.
"""
from pathlib import Path
import sys
import pandas as pd

ROOT = Path(__file__).resolve().parent
ORDERS = ROOT / "cleaned_data" / "dashboard_orders.csv"
STORE_NIGHTS = ROOT / "cleaned_data" / "dashboard_store_nights.csv"
OUT = ROOT / "data_clean"
STORE_COST_PER_NIGHT = 2300


def pick(df, names, required=True):
    for n in names:
        if n in df.columns:
            return n
    if required:
        sys.exit(f"Missing column, expected one of {names}. Found: {list(df.columns)}")
    return None


def hour_band(h):
    if h < 4:
        return "00-03"
    if h < 6:
        return "04-05"
    if h < 12:
        return "06-11"
    if h < 17:
        return "12-16"
    if h < 22:
        return "17-21"
    return "22-23"


def main():
    if not ORDERS.exists():
        sys.exit(f"Not found: {ORDERS}\nRun clean_data.py first, from the repo root.")
    df = pd.read_csv(ORDERS)
    date_col = pick(df, ["created_at_ist", "order_date", "created_at", "date"])
    df["ts"] = pd.to_datetime(df[date_col])
    # Keep only the post-launch window used in the validated answers.
    df = df[df["ts"] >= "2026-09-28"].copy()
    df["week_start"] = (df["ts"] - pd.to_timedelta(df["ts"].dt.weekday, unit="D")).dt.normalize()
    # Align weeks to the launch Monday (28 Sep 2026) used in the report.
    launch = pd.Timestamp("2026-09-28")
    df["week_start"] = launch + pd.to_timedelta(((df["ts"] - launch).dt.days // 7) * 7, unit="D")

    city_col = pick(df, ["city", "city_clean"])
    df["city"] = df[city_col].astype(str).str.strip().str.title().replace(
        {"Bangalore": "Bengaluru", "Blr": "Bengaluru", "Bombay": "Mumbai",
         "Gurgaon": "Gurugram", "Hyd": "Hyderabad"})
    period_col = pick(df, ["period"], required=False)
    if period_col:
        df["period"] = df[period_col].astype(str).str.lower()
    else:
        df["period"] = df["ts"].dt.hour.apply(lambda h: "night" if h < 4 else "day")
    df["hour_band"] = df["ts"].dt.hour.apply(hour_band)

    gmv_col = pick(df, ["gmv"])
    contrib_col = pick(df, ["contribution_before_store_cost", "contrib_pre_store",
                            "contribution_before_fixed_cost"])
    ontime_col = pick(df, ["on_time", "is_on_time"], required=False)
    df["on_time_orders"] = (df[ontime_col].astype(str).str.lower().isin(["true", "1", "yes"])
                            if ontime_col else 0)
    net_col = pick(df, ["net_gmv"], required=False)
    refund_col = pick(df, ["refund_amount", "refunds"], required=False)
    if net_col:
        df["net_gmv"] = df[net_col]
        df["refund_amount"] = df[gmv_col] - df[net_col]
    elif refund_col:
        df["refund_amount"] = df[refund_col]
        df["net_gmv"] = df[gmv_col] - df[refund_col]
    else:
        sys.exit("Need net_gmv or refund_amount column. Found: " + str(list(df.columns)))

    agg = (df.groupby(["week_start", "city", "hour_band", "period"], as_index=False)
             .agg(orders=("gmv", "size"), gmv=(gmv_col, "sum"),
                  net_gmv=("net_gmv", "sum"), refund_amount=("refund_amount", "sum"),
                  contrib_pre_store=(contrib_col, "sum"),
                  on_time_orders=("on_time_orders", "sum")))
    agg["week_start"] = agg["week_start"].dt.date
    OUT.mkdir(exist_ok=True)
    agg.to_csv(OUT / "dashboard_agg.csv", index=False)
    print(f"Wrote {OUT/'dashboard_agg.csv'} ({len(agg)} rows, {agg.orders.sum():,} orders)")

    cust_col = pick(df, ["customer_id"], required=False)
    if cust_col:
        night = df[df.period == "night"]
        rep = (night.groupby(["city", cust_col]).size().rename("n").reset_index())
        rep = (rep.groupby("city").agg(night_customers=("n", "size"),
               repeat_customers=("n", lambda s: int((s >= 2).sum()))).reset_index()
               .rename(columns={"city": "city_clean"}))
        rep.to_csv(OUT / "repeat_by_city.csv", index=False)
        print(f"Wrote {OUT/'repeat_by_city.csv'}")
    else:
        print("customer_id not found: repeat_by_city.csv not regenerated.")

    if not STORE_NIGHTS.exists():
        sys.exit(f"Not found: {STORE_NIGHTS}\nDashboard needs actual scheduled store-nights.")
    sn = pd.read_csv(STORE_NIGHTS)
    sn_city = pick(sn, ["city", "city_clean"])
    sn["city"] = sn[sn_city].astype(str).str.strip().str.title()
    date_c = pick(sn, ["week_start", "night_date", "date"], required=False)
    cost_c = pick(sn, ["fixed_store_cost", "store_cost"], required=False)
    nights_c = pick(sn, ["store_nights"], required=False)
    if date_c:
        ts = pd.to_datetime(sn[date_c])
        sn["week_start"] = launch + pd.to_timedelta(((ts - launch).dt.days // 7) * 7, unit="D")
    else:
        sn["week_start"] = launch
    if cost_c:
        sn["store_cost"] = sn[cost_c]
        sn["store_nights"] = sn["store_cost"] / STORE_COST_PER_NIGHT
    elif nights_c:
        sn["store_nights"] = sn[nights_c]
        sn["store_cost"] = sn["store_nights"] * STORE_COST_PER_NIGHT
    else:
        # One row per scheduled store-night.
        sn["store_nights"] = 1
        sn["store_cost"] = STORE_COST_PER_NIGHT
    sn_agg = (sn.groupby(["week_start", "city"], as_index=False)
                .agg(store_nights=("store_nights", "sum"), store_cost=("store_cost", "sum")))
    sn_agg["week_start"] = sn_agg["week_start"].dt.date
    sn_agg.to_csv(OUT / "store_nights_agg.csv", index=False)
    print(f"Wrote {OUT/'store_nights_agg.csv'} "
          f"({sn_agg.store_nights.sum():,.0f} store-nights, ₹{sn_agg.store_cost.sum():,.0f})")
    print("Check: full-period night orders should be 29,343 and store cost ₹2,060,800.")


if __name__ == "__main__":
    main()
