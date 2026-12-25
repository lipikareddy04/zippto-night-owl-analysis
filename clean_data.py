import pandas as pd
from pathlib import Path

raw_orders = pd.read_csv("zippto raw data/orders.csv")
orders = raw_orders.copy()

print("Original raw rows:", len(raw_orders))

raw_utc = raw_orders["created_at"].str.endswith("Z")
print("Raw UTC timestamp rows:", raw_utc.sum())

print("UTC timestamps by source:")
print(pd.crosstab(raw_orders["source_system"], raw_utc))

duplicate_count = orders.duplicated().sum()
orders = orders.drop_duplicates().copy()

print("Duplicate rows removed:", duplicate_count)
print("Rows after deduplication:", len(orders))

test_count = orders["is_test"].sum()
orders = orders[orders["is_test"] == False].copy()

print("Test rows removed:", test_count)
print("Rows after removing test orders:", len(orders))

city_mapping = {
    "bangalore": "Bengaluru",
    "bengaluru": "Bengaluru",
    "blr": "Bengaluru",
    "bombay": "Mumbai",
    "mumbai": "Mumbai",
    "gurgaon": "Gurugram",
    "gurugram": "Gurugram",
    "hyd": "Hyderabad",
    "hyderabad": "Hyderabad"
}

orders["city"] = (
    orders["city"]
    .str.strip()
    .str.lower()
    .map(city_mapping)
)

print("Standardized city counts:")
print(orders["city"].value_counts(dropna=False))

assert orders["city"].notna().all(), "Unknown city names found"
assert orders["city"].nunique() == 4, "Unexpected city count"

utc_mask = orders["created_at"].str.endswith("Z")
ist_mask = ~utc_mask

assert (
    raw_utc == raw_orders["source_system"].eq("legacy_pos")
).all(), "Unexpected timestamp source mapping"

assert set(raw_orders["source_system"].unique()) == {
    "app", "legacy_pos"
}, "Unknown source system"

orders["created_at_ist"] = pd.Series(
    pd.NaT,
    index=orders.index,
    dtype="datetime64[ns]"
)

orders.loc[utc_mask, "created_at_ist"] = (
    pd.to_datetime(
        orders.loc[utc_mask, "created_at"],
        utc=True
    )
    .dt.tz_convert("Asia/Kolkata")
    .dt.tz_localize(None)
)

orders.loc[ist_mask, "created_at_ist"] = pd.to_datetime(
    orders.loc[ist_mask, "created_at"],
    format="%Y-%m-%d %H:%M:%S"
)

assert orders["created_at_ist"].notna().all(), "Invalid timestamps"

orders["order_date"] = orders["created_at_ist"].dt.normalize()
orders["hour"] = orders["created_at_ist"].dt.hour

orders["period"] = "day"

orders.loc[
    orders["hour"].between(0, 3),
    "period"
] = "night"

launch_date = pd.Timestamp("2026-09-28 00:00:00")

orders["since_launch"] = (
    orders["created_at_ist"] >= launch_date
)

orders["promo_code"] = orders["promo_code"].fillna("NO_PROMO")
comparison_columns = [
    column for column in orders.columns
    if column not in ["created_at", "source_system"]
]

additional_duplicates = orders.duplicated(
    subset=comparison_columns
).sum()

orders = orders.drop_duplicates(
    subset=comparison_columns
).copy()

total_duplicates = duplicate_count + additional_duplicates

print("Additional standardized duplicates removed:", additional_duplicates)
print("Total duplicate rows removed:", total_duplicates)
print("Final cleaned rows:", len(orders))
delivered_orders = orders[
    orders["status"] == "DELIVERED"
].copy()

refunds = orders[
    orders["status"] == "REFUNDED"
].copy()

cancelled_orders = orders[
    orders["status"] == "CANCELLED"
].copy()

assert delivered_orders["delivered_minutes"].notna().all(), (
    "Missing delivery duration in delivered orders"
)

delivered_orders["on_time"] = (
    delivered_orders["delivered_minutes"]
    <= delivered_orders["promised_minutes"]
)

launch_orders = delivered_orders[
    delivered_orders["since_launch"]
].copy()

repeated_ids = delivered_orders["order_id"].duplicated().sum()

print("Repeated delivered order IDs:", repeated_ids)

assert repeated_ids == 0, "Repeated delivered IDs remain"
assert refunds["gmv"].le(0).all(), "Unexpected positive refund GMV"

unmatched_refunds = refunds[
    ~refunds["order_id"].isin(delivered_orders["order_id"])
]

print("Unmatched refund rows:", len(unmatched_refunds))

assert orders["is_test"].sum() == 0, "Test rows remain"

assert len(orders) == (
    len(delivered_orders)
    + len(refunds)
    + len(cancelled_orders)
), "Unexpected order statuses"

print("\nFINAL CLEANING SUMMARY")
print("-" * 40)

print("Original raw rows:", len(raw_orders))
print("Duplicate rows removed:", total_duplicates)
print("Test rows removed:", test_count)
print("Total cleaned rows:", len(orders))

print("Cleaned delivered orders:", len(delivered_orders))
print("Cleaned refund rows:", len(refunds))
print("Cleaned cancelled rows:", len(cancelled_orders))

print("Delivered orders since launch:", len(launch_orders))

print("Night and day orders since launch:")
print(launch_orders["period"].value_counts())

print("Final unique cities:", orders["city"].nunique())

print("Earliest IST timestamp:", orders["created_at_ist"].min())
print("Latest IST timestamp:", orders["created_at_ist"].max())

output_folder = Path("cleaned_data")
output_folder.mkdir(exist_ok=True)

orders.to_csv(
    output_folder / "cleaned_orders.csv",
    index=False
)

delivered_orders.to_csv(
    output_folder / "delivered_orders.csv",
    index=False
)

refunds.to_csv(
    output_folder / "refunds.csv",
    index=False
)

launch_orders.to_csv(
    output_folder / "launch_orders.csv",
    index=False
)

print("\nData cleaning completed successfully!")
print("Cleaned files saved in cleaned_data folder.")