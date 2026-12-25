import duckdb
import pandas as pd
import json
from pathlib import Path

con = duckdb.connect()

con.execute("""
CREATE TABLE orders AS
SELECT *
FROM read_csv_auto('cleaned_data/final_orders.csv')
""")

con.execute("""
CREATE TABLE raw_orders AS
SELECT *
FROM read_csv_auto('zippto raw data/orders.csv', types={'created_at': 'VARCHAR'})
""")

con.execute("""
CREATE TABLE stores AS
SELECT *
FROM read_csv_auto('zippto raw data/stores.csv')
""")

con.execute("""
CREATE TABLE rider_cost AS
SELECT *
FROM read_csv_auto('zippto raw data/cost_rider_by_hour.csv')
""")

con.execute("""
CREATE TABLE experiment AS
SELECT *
FROM read_csv_auto('zippto raw data/experiment_assignment.csv')
""")

with open("zippto raw data/cost_sheet.json") as file:
    costs = json.load(file)

margin = costs["gross_margin_on_goods"]
packaging = costs["packaging_cost_per_order"]
night_cost = costs["night_store_cost_per_store_per_night_inr"]

con.execute("""
CREATE VIEW launch_orders AS
SELECT *
FROM orders
WHERE since_launch = TRUE
""")

con.execute(f"""
CREATE VIEW order_financials AS
SELECT
    o.*,
    {margin} * (o.gmv - o.discount)
        + o.delivery_fee AS net_revenue,
    r.rider_cost_per_order AS rider_cost,
    {packaging} AS packaging_cost,
    {margin} * (o.gmv - o.discount)
        + o.delivery_fee
        - r.rider_cost_per_order
        - {packaging} AS contribution_before_store_cost
FROM launch_orders o
JOIN rider_cost r
    ON o.hour = r.hour
""")

con.execute(f"""
CREATE VIEW store_nights AS
SELECT
    s.store_id,
    s.city,
    CAST(d.night_date AS DATE) AS night_date,
    {night_cost} AS fixed_store_cost
FROM stores s
CROSS JOIN generate_series(
    DATE '2026-09-28',
    DATE '2026-11-22',
    INTERVAL '1 day'
) AS d(night_date)
WHERE s.night_enabled = TRUE
""")

con.execute("""
CREATE VIEW store_night_performance AS
SELECT
    s.store_id,
    s.city,
    s.night_date,
    s.fixed_store_cost,
    COUNT(o.order_id) AS night_orders,
    COALESCE(
        SUM(o.contribution_before_store_cost), 0
    ) AS contribution_before_store_cost,
    COALESCE(
        SUM(o.contribution_before_store_cost), 0
    ) - s.fixed_store_cost AS contribution_margin
FROM store_nights s
LEFT JOIN order_financials o
    ON s.store_id = o.store_id
    AND s.night_date = CAST(o.order_date AS DATE)
    AND o.period = 'night'
GROUP BY
    s.store_id,
    s.city,
    s.night_date,
    s.fixed_store_cost
""")

assert con.execute("""
SELECT COUNT(*) FROM order_financials
""").fetchone()[0] == con.execute("""
SELECT COUNT(*) FROM launch_orders
""").fetchone()[0]

assert con.execute("""
SELECT COUNT(*) FROM store_nights
""").fetchone()[0] == 896

queries = {}

queries["Q1"] = """
SELECT
    COUNT(*) AS cleaned_delivered_orders
FROM orders
"""

queries["Q2"] = """
SELECT
    city,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(SUM(refund_amount), 2) AS refunds,
    ROUND(SUM(net_gmv), 2) AS net_gmv,
    RANK() OVER (
        ORDER BY SUM(net_gmv) DESC
    ) AS city_rank
FROM launch_orders
GROUP BY city
ORDER BY city_rank
"""

queries["Q3"] = """
SELECT
    COUNT(*) AS total_orders,
    COUNT(*) FILTER (
        WHERE period = 'night'
    ) AS night_orders,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE period = 'night'
        ) / COUNT(*), 2
    ) AS night_order_share_pct
FROM launch_orders
"""

queries["Q4"] = """
SELECT
    period,
    COUNT(*) AS total_orders,
    ROUND(AVG(gmv), 2) AS average_order_value
FROM launch_orders
GROUP BY period
ORDER BY period
"""

queries["Q5"] = """
SELECT
    period,
    COUNT(*) AS total_orders,
    COUNT(*) FILTER (
        WHERE on_time = TRUE
    ) AS on_time_orders,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE on_time = TRUE
        ) / COUNT(*), 2
    ) AS on_time_pct
FROM launch_orders
GROUP BY period
ORDER BY period
"""

queries["Q6"] = """
WITH period_totals AS (
    SELECT
        period,
        COUNT(*) AS total_orders,
        SUM(net_revenue) AS total_net_revenue,
        SUM(rider_cost) AS total_rider_cost,
        SUM(packaging_cost) AS total_packaging_cost,
        SUM(
            contribution_before_store_cost
        ) AS contribution_before_fixed_cost
    FROM order_financials
    GROUP BY period
),
costs AS (
    SELECT
        *,
        CASE
            WHEN period = 'night'
            THEN (
                SELECT SUM(fixed_store_cost)
                FROM store_nights
            )
            ELSE 0
        END AS total_store_cost
    FROM period_totals
)
SELECT
    period,
    total_orders,
    ROUND(total_net_revenue, 2) AS net_revenue,
    ROUND(total_rider_cost, 2) AS rider_cost,
    ROUND(total_packaging_cost, 2) AS packaging_cost,
    ROUND(total_store_cost, 2) AS store_cost,
    ROUND(
        contribution_before_fixed_cost
        - total_store_cost, 2
    ) AS total_contribution_margin,
    ROUND(
        (
            contribution_before_fixed_cost
            - total_store_cost
        ) / total_orders, 2
    ) AS contribution_margin_per_order
FROM costs
ORDER BY period
"""

queries["Q7"] = """
WITH city_orders AS (
    SELECT
        city,
        COUNT(*) AS night_orders,
        SUM(
            contribution_before_store_cost
        ) AS contribution_before_fixed_cost
    FROM order_financials
    WHERE period = 'night'
    GROUP BY city
),
city_costs AS (
    SELECT
        city,
        SUM(fixed_store_cost) AS total_store_cost
    FROM store_nights
    GROUP BY city
)
SELECT
    o.city,
    o.night_orders,
    ROUND(c.total_store_cost, 2) AS store_cost,
    ROUND(
        o.contribution_before_fixed_cost
        - c.total_store_cost, 2
    ) AS total_contribution_margin,
    ROUND(
        (
            o.contribution_before_fixed_cost
            - c.total_store_cost
        ) / o.night_orders, 2
    ) AS contribution_margin_per_night_order
FROM city_orders o
JOIN city_costs c
    ON o.city = c.city
ORDER BY contribution_margin_per_night_order
"""

queries["Q8"] = """
WITH customer_orders AS (
    SELECT
        customer_id,
        COUNT(*) AS night_orders
    FROM launch_orders
    WHERE period = 'night'
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS night_customers,
    COUNT(*) FILTER (
        WHERE night_orders >= 2
    ) AS repeat_customers,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE night_orders >= 2
        ) / COUNT(*), 2
    ) AS night_repeat_rate_pct
FROM customer_orders
"""

queries["Q9"] = """
SELECT
    period,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(SUM(refund_amount), 2) AS refunded_gmv,
    ROUND(
        100.0 * SUM(refund_amount)
        / SUM(gmv), 2
    ) AS refund_rate_pct
FROM launch_orders
GROUP BY period
ORDER BY period
"""

queries["Q10"] = """
WITH exact_cleaned AS (
    SELECT DISTINCT *
    FROM raw_orders
),
non_test AS (
    SELECT *
    FROM exact_cleaned
    WHERE is_test = FALSE
),
standardized AS (
    SELECT
        order_id,
        customer_id,
        store_id,
        rider_id,
        CASE
            WHEN LOWER(TRIM(city)) IN (
                'bangalore', 'bengaluru', 'blr'
            ) THEN 'Bengaluru'
            WHEN LOWER(TRIM(city)) IN (
                'bombay', 'mumbai'
            ) THEN 'Mumbai'
            WHEN LOWER(TRIM(city)) IN (
                'gurgaon', 'gurugram'
            ) THEN 'Gurugram'
            WHEN LOWER(TRIM(city)) IN (
                'hyd', 'hyderabad'
            ) THEN 'Hyderabad'
        END AS city,
        CASE
            WHEN source_system = 'legacy_pos'
            THEN CAST(
                REPLACE(
                    REPLACE(
                        CAST(created_at AS VARCHAR),
                        'T', ' '
                    ),
                    'Z', ''
                ) AS TIMESTAMP
            ) + INTERVAL '330 minutes'
            ELSE CAST(created_at AS TIMESTAMP)
        END AS created_at_ist,
        status,
        gmv,
        discount,
        delivery_fee,
        COALESCE(promo_code, 'NO_PROMO') AS promo_code,
        promised_minutes,
        delivered_minutes,
        is_test
    FROM non_test
),
final_cleaned AS (
    SELECT DISTINCT *
    FROM standardized
)
SELECT
    (SELECT COUNT(*) FROM raw_orders)
        - (SELECT COUNT(*) FROM exact_cleaned)
        AS exact_duplicates,
    (SELECT COUNT(*) FROM non_test)
        - (SELECT COUNT(*) FROM final_cleaned)
        AS additional_duplicates,
    (
        (SELECT COUNT(*) FROM raw_orders)
        - (SELECT COUNT(*) FROM exact_cleaned)
    ) + (
        (SELECT COUNT(*) FROM non_test)
        - (SELECT COUNT(*) FROM final_cleaned)
    ) AS total_duplicates_removed
"""

queries["Q11"] = """
SELECT
    COUNT(*) AS raw_utc_rows
FROM raw_orders
WHERE ENDS_WITH(
    CAST(created_at AS VARCHAR), 'Z'
)
"""

queries["Q12"] = """
WITH group_results AS (
    SELECT
        e.experiment_group,
        COUNT(DISTINCT e.customer_id)
            AS assigned_users,
        COUNT(o.order_id) AS night_orders,
        1.0 * COUNT(o.order_id)
            / COUNT(DISTINCT e.customer_id)
            AS orders_per_assigned_user
    FROM experiment e
    LEFT JOIN launch_orders o
        ON e.customer_id = o.customer_id
        AND o.period = 'night'
        AND CAST(o.order_date AS DATE)
            >= CAST(e.assigned_at AS DATE)
    GROUP BY e.experiment_group
),
lift AS (
    SELECT
        100.0 * (
            MAX(
                CASE
                    WHEN experiment_group = 'free_delivery'
                    THEN orders_per_assigned_user
                END
            ) / NULLIF(
                MAX(
                    CASE
                        WHEN experiment_group = 'control'
                        THEN orders_per_assigned_user
                    END
                ), 0
            ) - 1
        ) AS lift_pct
    FROM group_results
)
SELECT
    experiment_group,
    assigned_users,
    night_orders,
    ROUND(
        orders_per_assigned_user, 4
    ) AS night_orders_per_assigned_user,
    CASE
        WHEN experiment_group = 'free_delivery'
        THEN ROUND(
            (SELECT lift_pct FROM lift), 2
        )
        ELSE NULL
    END AS lift_vs_control_pct
FROM group_results
ORDER BY experiment_group
"""

output_folder = Path("sql_results")
output_folder.mkdir(exist_ok=True)

report_sections = []

for question, query in queries.items():
    result = con.execute(query).df()

    print("\n" + "=" * 60)
    print(question)
    print("=" * 60)
    print(result.to_string(index=False))

    result.to_csv(
        output_folder / f"{question}.csv",
        index=False
    )

    report_sections.append(
        f"{question}\n\n"
        f"SQL QUERY:\n{query.strip()}\n\n"
        f"RESULT:\n{result.to_string(index=False)}\n"
    )

with open(
    output_folder / "all_answers.txt",
    "w",
    encoding="utf-8"
) as file:
    file.write("\n".join(report_sections))

print("\nSTORE NIGHT VALIDATION")

print(con.execute("""
SELECT
    COUNT(*) AS total_store_nights,
    SUM(fixed_store_cost) AS total_store_cost,
    COUNT(*) FILTER (
        WHERE night_orders = 0
    ) AS zero_order_store_nights
FROM store_night_performance
""").df().to_string(index=False))

print("\nNIGHT ORDERS AT NON-NIGHT-ENABLED STORES")

print(con.execute("""
SELECT COUNT(*) AS night_orders
FROM launch_orders o
JOIN stores s
    ON o.store_id = s.store_id
WHERE o.period = 'night'
    AND s.night_enabled = FALSE
""").df().to_string(index=False))

con.execute("""
SELECT *
FROM order_financials
""").df().to_csv(
    "cleaned_data/dashboard_orders.csv",
    index=False
)

con.execute("""
SELECT *
FROM store_night_performance
""").df().to_csv(
    "cleaned_data/dashboard_store_nights.csv",
    index=False
)

con.close()

print("\nAll 12 SQL questions executed successfully!")
print("Results saved in sql_results folder.")
print("Dashboard datasets saved in cleaned_data folder.")