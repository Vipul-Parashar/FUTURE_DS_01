"""
Deterministic dataset generator for FUTURE_DS_01: Business Sales Performance Analytics.

Generates a realistic multi-year B2B/B2C retail & electronics sales dataset
with intentional data quality issues (missing values, whitespace, duplicates)
so the cleaning pipeline demonstrates real-world ETL hygiene.
"""

from __future__ import annotations

import csv
import datetime as dt
import os
import numpy as np


def generate_sales_dataset(
    output_path: str,
    n_orders: int = 4200,
    seed: int = 42,
) -> list[dict[str, object]]:
    """Generate and save a realistic business sales dataset."""
    rng = np.random.default_rng(seed)

    start_date = dt.date(2024, 1, 1)
    all_dates: list[dt.date] = []
    # Seasonal weighting toward Q4 (Nov-Dec) and summer promos (Jun-Jul, Oct)
    while len(all_dates) < n_orders:
        candidate = start_date + dt.timedelta(days=int(rng.integers(0, 730)))
        m = candidate.month
        prob = 1.0 if m in (11, 12) else (0.82 if m in (6, 7, 10) else 0.65)
        if rng.random() < prob:
            all_dates.append(candidate)
    all_dates.sort()

    catalog = [
        ("Technology", "ProBook 15 Ultra Laptop", 1249.00, 0.24, 0.08),
        ("Technology", "AeroTab Pro 12 Tablet", 699.00, 0.27, 0.10),
        ("Technology", 'ClearView 27" 4K Monitor', 429.00, 0.29, 0.11),
        ("Technology", "NoiseCancel Studio Headphones", 249.00, 0.38, 0.13),
        ("Technology", "SmartHub Mesh Router", 179.00, 0.34, 0.09),
        ("Office Furniture", "ErgoFlex Executive Chair", 489.00, 0.32, 0.07),
        ("Office Furniture", "StandUp Motorized Desk", 649.00, 0.28, 0.05),
        ("Office Furniture", "Modular Steel Filing Cabinet", 259.00, 0.22, 0.05),
        ("Office Furniture", "Studio LED Task Lamp", 89.00, 0.41, 0.07),
        ("Office Supplies", "Premium Recycled Paper Case", 48.00, 0.46, 0.09),
        ("Office Supplies", "LaserJet Toner Value Pack", 135.00, 0.39, 0.08),
        ("Office Supplies", "Executive Leather Planner Set", 39.00, 0.52, 0.08),
    ]
    cat_weights = np.array([c[4] for c in catalog], dtype=float)
    cat_weights /= cat_weights.sum()
    chosen_idx = rng.choice(len(catalog), size=n_orders, p=cat_weights)

    regions_cfg = {
        "North America": (0.34, ["USA - West", "USA - East", "Canada"], [0.45, 0.38, 0.17], 1.05),
        "Europe": (0.28, ["UK", "Germany", "France"], [0.38, 0.36, 0.26], 1.00),
        "Asia-Pacific": (0.24, ["India", "Singapore", "Australia"], [0.44, 0.26, 0.30], 0.96),
        "Latin America": (0.14, ["Brazil", "Mexico", "Colombia"], [0.48, 0.34, 0.18], 0.90),
    }
    region_names = list(regions_cfg.keys())
    region_probs = [regions_cfg[r][0] for r in region_names]
    regions = rng.choice(region_names, size=n_orders, p=region_probs)

    segments = rng.choice(["Corporate", "Small Business", "Consumer"], size=n_orders, p=[0.36, 0.34, 0.30])
    channels = rng.choice(["Online Store", "Direct Sales", "Partner Channel"], size=n_orders, p=[0.52, 0.28, 0.20])
    ship_modes = rng.choice(["Standard Class", "Second Class", "First Class", "Same Day"], size=n_orders, p=[0.54, 0.22, 0.16, 0.08])
    discount_choices = [0.00, 0.05, 0.10, 0.15, 0.20, 0.30]

    rows: list[dict[str, object]] = []
    for i in range(n_orders):
        d = all_dates[i]
        cat, prod, base_p, base_m, _ = catalog[int(chosen_idx[i])]
        reg = str(regions[i])
        _, c_list, c_probs, reg_mult = regions_cfg[reg]
        country = str(rng.choice(c_list, p=c_probs))
        seg = str(segments[i])

        if seg == "Corporate":
            qty = int(rng.integers(2, 10))
        elif seg == "Small Business":
            qty = int(rng.integers(1, 6))
        else:
            qty = int(rng.integers(1, 4))

        if reg == "Latin America":
            disc = float(rng.choice(discount_choices, p=[0.18, 0.14, 0.18, 0.20, 0.16, 0.14]))
        elif d.month in (11, 12):
            disc = float(rng.choice(discount_choices, p=[0.18, 0.22, 0.25, 0.20, 0.10, 0.05]))
        else:
            disc = float(rng.choice(discount_choices, p=[0.42, 0.25, 0.18, 0.10, 0.03, 0.02]))

        year_mult = 1.08 if d.year == 2025 else 1.00
        unit_price = round(base_p * reg_mult * year_mult * float(rng.uniform(0.97, 1.03)), 2)
        gross_sales = round(unit_price * qty, 2)
        net_revenue = round(gross_sales * (1.0 - disc), 2)

        unit_cost = round(base_p * (1.0 - base_m) * reg_mult * (1.04 if d.year == 2025 else 1.0) * float(rng.uniform(0.98, 1.02)), 2)
        cogs = round(unit_cost * qty, 2)

        if cat == "Office Furniture":
            ship_cost = round(28.0 + 4.5 * qty, 2)
        elif cat == "Technology":
            ship_cost = round(12.0 + 2.0 * qty, 2)
        else:
            ship_cost = round(6.0 + 1.0 * qty, 2)

        profit = round(net_revenue - cogs - ship_cost, 2)

        rows.append({
            "order_id": f"ORD-{d.year}-{100001 + i}",
            "order_date": d.strftime("%Y-%m-%d"),
            "customer_id": f"CUST-{int(rng.integers(1001, 2450))}",
            "segment": seg,
            "sales_channel": str(channels[i]),
            "region": reg,
            "country": country,
            "category": cat,
            "product_name": prod,
            "ship_mode": str(ship_modes[i]),
            "unit_price": unit_price,
            "quantity": qty,
            "discount_rate": disc,
            "gross_sales": gross_sales,
            "net_revenue": net_revenue,
            "cogs": cogs,
            "shipping_cost": ship_cost,
            "profit": profit,
        })

    # Inject raw imperfections: missing shipping_cost, whitespace on segment, 18 duplicates
    for idx in rng.choice(n_orders, size=32, replace=False):
        rows[int(idx)]["shipping_cost"] = ""
    for idx in rng.choice(n_orders, size=18, replace=False):
        rows[int(idx)]["segment"] = f"  {rows[int(idx)]['segment']} "
    for idx in rng.choice(n_orders, size=18, replace=False):
        rows.append(dict(rows[int(idx)]))

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    fieldnames = list(rows[0].keys())
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return rows


if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "raw_business_sales.csv")
    data = generate_sales_dataset(out)
    print(f"Generated {len(data):,} raw rows -> {out}")
