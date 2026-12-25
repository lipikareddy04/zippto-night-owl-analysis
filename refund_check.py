import pandas as pd
import json

delivered = pd.read_csv("cleaned_data/delivered_orders.csv")
refunds = pd.read_csv("cleaned_data/refunds.csv")

assert refunds["order_id"].str.endswith("-R").all()

refunds["original_order_id"] = (
    refunds["order_id"].str.removesuffix("-R")
)

matched_refunds = refunds.merge(
    delivered[
        [
            "order_id",
            "customer_id",
            "store_id",
            "city",
            "period",
            "since_launch",
            "gmv"
        ]
    ],
    left_on="original_order_id",
    right_on="order_id",
    how="left",
    suffixes=("_refund", "_original"),
    indicator=True,
    validate="many_to_one"
)

print("Refund matching results:")
print(matched_refunds["_merge"].value_counts())

unmatched = matched_refunds[
    matched_refunds["_merge"] == "left_only"
]

print("Unmatched refund rows:", len(unmatched))

assert len(unmatched) == 0, "Unmatched refunds remain"

for column in ["customer_id", "store_id", "city"]:
    mismatches = (
        matched_refunds[f"{column}_refund"]
        != matched_refunds[f"{column}_original"]
    ).sum()

    print(column, "mismatches:", mismatches)

    assert mismatches == 0

refund_totals = (
    refunds.groupby("original_order_id")["gmv"]
    .sum()
    .reset_index()
    .rename(
        columns={
            "original_order_id": "order_id",
            "gmv": "refund_gmv"
        }
    )
)

final_orders = delivered.merge(
    refund_totals,
    on="order_id",
    how="left",
    validate="one_to_one"
)

final_orders["refund_gmv"] = (
    final_orders["refund_gmv"].fillna(0)
)

final_orders["refund_amount"] = (
    -final_orders["refund_gmv"]
)

final_orders["net_gmv"] = (
    final_orders["gmv"] - final_orders["refund_amount"]
)

final_orders["has_refund"] = (
    final_orders["refund_amount"] > 0
)

assert len(final_orders) == len(delivered)

print("\nFinal analytical dataset:")
print("Total delivered orders:", len(final_orders))
print("Orders with refunds:", final_orders["has_refund"].sum())
print("Gross GMV:", round(final_orders["gmv"].sum(), 2))
print("Total refunds:", round(final_orders["refund_amount"].sum(), 2))
print("Net GMV:", round(final_orders["net_gmv"].sum(), 2))

launch_orders = final_orders[
    final_orders["since_launch"]
].copy()

print("\nPost-launch financial summary:")
print(
    launch_orders.groupby("period")[
        ["gmv", "refund_amount", "net_gmv"]
    ].sum().round(2)
)

print("\nPost-launch order counts:")
print(launch_orders["period"].value_counts())

final_orders.to_csv(
    "cleaned_data/final_orders.csv",
    index=False
)

launch_orders.to_csv(
    "cleaned_data/final_launch_orders.csv",
    index=False
)

stores = pd.read_csv("zippto raw data/stores.csv")
rider_cost = pd.read_csv("zippto raw data/cost_rider_by_hour.csv")
experiment = pd.read_csv("zippto raw data/experiment_assignment.csv")

with open("zippto raw data/cost_sheet.json") as file:
    costs = json.load(file)

print("\nStores:")
print(stores.to_string(index=False))

print("\nNight-enabled stores by city:")
print(stores.groupby("city")["night_enabled"].sum())

print("\nRider cost table:")
print(rider_cost.to_string(index=False))

print("\nCost sheet:")
print(costs)

print("\nExperiment group counts:")
print(experiment["experiment_group"].value_counts())

print("\nRepeated experiment customer IDs:")
print(experiment["customer_id"].duplicated().sum())

print("\nExperiment assignment dates:")
print(experiment["assigned_at"].value_counts())

print("\nLatest delivered IST timestamp:")
print(final_orders["created_at_ist"].max())

print("\nFinal analytical files saved successfully!")