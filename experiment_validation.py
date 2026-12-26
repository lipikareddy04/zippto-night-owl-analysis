"""Optional validation for the Q12 experiment — run locally, verify, then report.

This script is NOT part of the headline answers. It calculates statistical
uncertainty and randomisation balance from the actual dataset so Lipika can
check the outputs herself before quoting any p-value or confidence interval.

Usage (from repo root):
    python experiment_validation.py

It looks for the experiment assignment and cleaned launch orders in the
existing project folders. Adjust the paths below if your filenames differ.
Expected columns:
    experiment file: customer_id, experiment_group, assigned_at
    orders file:     customer_id, period ('night'/'day') or created_at_ist
Only night orders on/after assignment (and since launch, 28 Sep 2026) count.
Denominator is ALL assigned users, never only people who ordered.
"""
from pathlib import Path
import math
import sys
import pandas as pd

ROOT = Path(__file__).resolve().parent
EXP_CANDIDATES = [ROOT / "zippto raw data" / "experiment_assignment.csv",
                  ROOT / "cleaned_data" / "experiment_assignment.csv",
                  ROOT / "experiment_assignment.csv"]
ORDER_CANDIDATES = [ROOT / "cleaned_data" / "final_launch_orders.csv",
                    ROOT / "cleaned_data" / "launch_orders.csv",
                    ROOT / "cleaned_data" / "dashboard_orders.csv"]


def find(candidates, label):
    for p in candidates:
        if p.exists():
            print(f"{label}: {p}")
            return p
    sys.exit(f"Could not find {label}. Looked in: {[str(c) for c in candidates]}")


def main():
    exp = pd.read_csv(find(EXP_CANDIDATES, "experiment file"))
    orders = pd.read_csv(find(ORDER_CANDIDATES, "orders file"))
    for col in ["customer_id", "experiment_group"]:
        if col not in exp.columns:
            sys.exit(f"Experiment file missing {col}. Found: {list(exp.columns)}")
    if "period" in orders.columns:
        night = orders[orders.period.astype(str).str.lower() == "night"]
    elif "created_at_ist" in orders.columns:
        ts = pd.to_datetime(orders.created_at_ist)
        night = orders[(ts.dt.hour < 4) & (ts >= "2026-09-28")]
    else:
        sys.exit(f"Orders file needs period or created_at_ist. Found: {list(orders.columns)}")

    counts = night.groupby("customer_id").size().rename("night_orders")
    per_user = exp.set_index("customer_id").join(counts).fillna({"night_orders": 0})
    groups = {name: g.night_orders for name, g in per_user.groupby("experiment_group")}
    if not {"control", "free_delivery"} <= set(groups):
        sys.exit(f"Expected control/free_delivery groups, found {list(groups)}")
    c, t = groups["control"], groups["free_delivery"]
    diff = t.mean() - c.mean()
    se = math.sqrt(t.var(ddof=1) / len(t) + c.var(ddof=1) / len(c))
    z = diff / se if se else float("nan")
    # Normal approximation; adequate at ~21k users per arm.
    p = math.erfc(abs(z) / math.sqrt(2))
    print(f"Control:       n={len(c):,}  mean={c.mean():.4f}")
    print(f"Free delivery: n={len(t):,}  mean={t.mean():.4f}")
    print(f"Difference: {diff:.4f} orders/user; lift {100 * diff / c.mean():.2f}%")
    print(f"95% CI for difference: [{diff - 1.96 * se:.4f}, {diff + 1.96 * se:.4f}]")
    print(f"z = {z:.2f}, two-sided p ≈ {p:.3g} (normal approximation)")
    print("\nRandomisation balance check (share of assigned users):")
    print(per_user.experiment_group.value_counts(normalize=True).round(4))
    print("\nVerify these against Q12 (0.6501 vs 0.7467, +14.85%) before quoting "
          "the CI/p-value in the report or walkthrough.")


if __name__ == "__main__":
    main()
