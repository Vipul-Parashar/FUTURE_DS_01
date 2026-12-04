"""
End-to-end analytics pipeline for FUTURE_DS_01: Business Sales Performance Analytics.

Performs ETL cleaning, KPI & trend computation, generates PNG/SVG charts,
an openpyxl Excel workbook with native charts, a ReportLab PDF executive report,
and a self-contained interactive HTML BI dashboard.
"""

from __future__ import annotations

from collections import defaultdict
import csv
import datetime as dt
import json
import os
import statistics
from typing import Any

import openpyxl
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Image as RLImage, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from charts import (
    PALETTE,
    save_dual_line_chart,
    save_grouped_bar_chart,
    save_horizontal_bar_chart,
)
from generate_data import generate_sales_dataset


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
OUT_DIR = os.path.join(BASE_DIR, "outputs")
VIS_DIR = os.path.join(BASE_DIR, "visuals")
DASH_DIR = os.path.join(BASE_DIR, "dashboard")


def load_raw_csv(path: str) -> list[dict[str, str]]:
    with open(path, "r", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def clean_sales_data(raw_rows: list[dict[str, str]]) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Deduplicate orders, strip strings, impute missing shipping cost by category median."""
    seen_ids: set[str] = set()
    deduped: list[dict[str, Any]] = []
    ship_by_cat: dict[str, list[float]] = defaultdict(list)

    for row in raw_rows:
        oid = row["order_id"].strip()
        if oid in seen_ids:
            continue
        seen_ids.add(oid)
        cleaned = {
            "order_id": oid,
            "order_date": row["order_date"].strip(),
            "customer_id": row["customer_id"].strip(),
            "segment": row["segment"].strip(),
            "sales_channel": row["sales_channel"].strip(),
            "region": row["region"].strip(),
            "country": row["country"].strip(),
            "category": row["category"].strip(),
            "product_name": row["product_name"].strip(),
            "ship_mode": row["ship_mode"].strip(),
            "unit_price": float(row["unit_price"]),
            "quantity": int(float(row["quantity"])),
            "discount_rate": float(row["discount_rate"]),
            "gross_sales": float(row["gross_sales"]),
            "net_revenue": float(row["net_revenue"]),
            "cogs": float(row["cogs"]),
            "shipping_cost": None if row["shipping_cost"] == "" else float(row["shipping_cost"]),
        }
        if cleaned["shipping_cost"] is not None:
            ship_by_cat[cleaned["category"]].append(cleaned["shipping_cost"])
        deduped.append(cleaned)

    cat_medians = {cat: statistics.median(vals) for cat, vals in ship_by_cat.items()}
    missing_ship = 0
    for row in deduped:
        if row["shipping_cost"] is None:
            missing_ship += 1
            row["shipping_cost"] = round(cat_medians[row["category"]], 2)
        d = dt.date.fromisoformat(row["order_date"])
        row["year"] = d.year
        row["quarter"] = f"{d.year}Q{(d.month - 1) // 3 + 1}"
        row["year_month"] = d.strftime("%Y-%m")
        row["profit"] = round(row["net_revenue"] - row["cogs"] - row["shipping_cost"], 2)
        row["profit_margin_pct"] = round(
            (row["profit"] / row["net_revenue"] * 100.0) if row["net_revenue"] > 0 else 0.0, 2
        )

    audit = {
        "raw_rows": len(raw_rows),
        "duplicates_removed": len(raw_rows) - len(deduped),
        "missing_shipping_imputed": missing_ship,
        "cleaned_rows": len(deduped),
    }
    return deduped, audit


def compute_metrics(rows: list[dict[str, Any]], audit: dict[str, int]) -> dict[str, Any]:
    total_rev = sum(r["net_revenue"] for r in rows)
    total_gross = sum(r["gross_sales"] for r in rows)
    total_profit = sum(r["profit"] for r in rows)
    total_orders = len(rows)
    total_units = sum(r["quantity"] for r in rows)
    unique_customers = len({r["customer_id"] for r in rows})
    aov = total_rev / total_orders
    margin_pct = total_profit / total_rev * 100.0

    rev_2024 = sum(r["net_revenue"] for r in rows if r["year"] == 2024)
    rev_2025 = sum(r["net_revenue"] for r in rows if r["year"] == 2025)
    yoy_growth = ((rev_2025 - rev_2024) / rev_2024 * 100.0) if rev_2024 else 0.0

    by_month: dict[str, dict[str, float]] = defaultdict(lambda: {"revenue": 0.0, "profit": 0.0, "orders": 0})
    by_cat: dict[str, dict[str, float]] = defaultdict(lambda: {"revenue": 0.0, "profit": 0.0, "units": 0, "orders": 0})
    by_prod: dict[tuple[str, str], dict[str, float]] = defaultdict(lambda: {"revenue": 0.0, "profit": 0.0, "units": 0, "orders": 0})
    by_reg: dict[str, dict[str, float]] = defaultdict(lambda: {"revenue": 0.0, "profit": 0.0, "orders": 0, "disc_sum": 0.0})
    by_seg: dict[str, dict[str, float]] = defaultdict(lambda: {"revenue": 0.0, "profit": 0.0, "orders": 0})
    by_disc: dict[float, dict[str, float]] = defaultdict(lambda: {"orders": 0, "revenue": 0.0, "profit": 0.0})

    for r in rows:
        for bucket, key in [
            (by_month, r["year_month"]),
            (by_cat, r["category"]),
            (by_prod, (r["category"], r["product_name"])),
            (by_seg, r["segment"]),
        ]:
            bucket[key]["revenue"] += r["net_revenue"]
            bucket[key]["profit"] += r["profit"]
            bucket[key]["orders"] += 1
            if "units" in bucket[key]:
                bucket[key]["units"] += r["quantity"]

        by_reg[r["region"]]["revenue"] += r["net_revenue"]
        by_reg[r["region"]]["profit"] += r["profit"]
        by_reg[r["region"]]["orders"] += 1
        by_reg[r["region"]]["disc_sum"] += r["discount_rate"]

        by_disc[r["discount_rate"]]["orders"] += 1
        by_disc[r["discount_rate"]]["revenue"] += r["net_revenue"]
        by_disc[r["discount_rate"]]["profit"] += r["profit"]

    monthly = [
        {
            "year_month": m,
            "revenue": round(v["revenue"], 2),
            "profit": round(v["profit"], 2),
            "orders": int(v["orders"]),
            "margin_pct": round(v["profit"] / v["revenue"] * 100.0, 2),
        }
        for m, v in sorted(by_month.items())
    ]

    categories = sorted(
        [
            {
                "category": c,
                "revenue": round(v["revenue"], 2),
                "profit": round(v["profit"], 2),
                "units": int(v["units"]),
                "orders": int(v["orders"]),
                "margin_pct": round(v["profit"] / v["revenue"] * 100.0, 2),
                "rev_share_pct": round(v["revenue"] / total_rev * 100.0, 2),
            }
            for c, v in by_cat.items()
        ],
        key=lambda x: x["revenue"],
        reverse=True,
    )

    top_products = sorted(
        [
            {
                "category": cat,
                "product_name": prod,
                "revenue": round(v["revenue"], 2),
                "profit": round(v["profit"], 2),
                "units": int(v["units"]),
                "orders": int(v["orders"]),
                "margin_pct": round(v["profit"] / v["revenue"] * 100.0, 2),
            }
            for (cat, prod), v in by_prod.items()
        ],
        key=lambda x: x["revenue"],
        reverse=True,
    )

    regions = sorted(
        [
            {
                "region": reg,
                "revenue": round(v["revenue"], 2),
                "profit": round(v["profit"], 2),
                "orders": int(v["orders"]),
                "margin_pct": round(v["profit"] / v["revenue"] * 100.0, 2),
                "avg_discount_pct": round((v["disc_sum"] / v["orders"]) * 100.0, 2),
            }
            for reg, v in by_reg.items()
        ],
        key=lambda x: x["revenue"],
        reverse=True,
    )

    segments = sorted(
        [
            {
                "segment": seg,
                "revenue": round(v["revenue"], 2),
                "profit": round(v["profit"], 2),
                "orders": int(v["orders"]),
                "aov": round(v["revenue"] / v["orders"], 2),
                "margin_pct": round(v["profit"] / v["revenue"] * 100.0, 2),
            }
            for seg, v in by_seg.items()
        ],
        key=lambda x: x["revenue"],
        reverse=True,
    )

    discount_impact = [
        {
            "discount_rate": d,
            "discount_label": f"{int(round(d * 100))}% Discount",
            "orders": int(v["orders"]),
            "revenue": round(v["revenue"], 2),
            "profit": round(v["profit"], 2),
            "margin_pct": round(v["profit"] / v["revenue"] * 100.0, 2),
        }
        for d, v in sorted(by_disc.items())
    ]

    return {
        "audit": audit,
        "kpis": {
            "total_net_revenue": round(total_rev, 2),
            "total_gross_sales": round(total_gross, 2),
            "total_profit": round(total_profit, 2),
            "overall_margin_pct": round(margin_pct, 2),
            "total_orders": total_orders,
            "total_units_sold": total_units,
            "unique_customers": unique_customers,
            "average_order_value": round(aov, 2),
            "revenue_2024": round(rev_2024, 2),
            "revenue_2025": round(rev_2025, 2),
            "yoy_revenue_growth_pct": round(yoy_growth, 2),
        },
        "monthly": monthly,
        "categories": categories,
        "top_products": top_products,
        "regions": regions,
        "segments": segments,
        "discount_impact": discount_impact,
    }


def export_excel_workbook(rows: list[dict[str, Any]], metrics: dict[str, Any], out_path: str) -> None:
    """Create a multi-tab styled Excel workbook with native openpyxl charts."""
    wb = openpyxl.Workbook()
    ws_kpi = wb.active
    ws_kpi.title = "Executive Summary"

    header_fill = PatternFill("solid", fgColor="1E3A8A")
    sub_fill = PatternFill("solid", fgColor="EFF6FF")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    title_font = Font(name="Calibri", size=16, bold=True, color="0F172A")
    bold_font = Font(name="Calibri", size=11, bold=True, color="0F172A")

    ws_kpi["A1"] = "Business Sales Performance Analytics — Executive Summary"
    ws_kpi["A1"].font = title_font
    ws_kpi["A2"] = "Prepared for Future Interns Data Science & Analytics Track (FUTURE_DS_01)"

    kpis = metrics["kpis"]
    kpi_rows = [
        ("Total Net Revenue", kpis["total_net_revenue"], "$#,##0.00"),
        ("Total Gross Profit", kpis["total_profit"], "$#,##0.00"),
        ("Overall Profit Margin", kpis["overall_margin_pct"] / 100.0, "0.00%"),
        ("Total Orders", kpis["total_orders"], "#,##0"),
        ("Total Units Sold", kpis["total_units_sold"], "#,##0"),
        ("Average Order Value (AOV)", kpis["average_order_value"], "$#,##0.00"),
        ("2024 Net Revenue", kpis["revenue_2024"], "$#,##0.00"),
        ("2025 Net Revenue", kpis["revenue_2025"], "$#,##0.00"),
        ("YoY Revenue Growth", kpis["yoy_revenue_growth_pct"] / 100.0, "0.00%"),
    ]

    ws_kpi["A4"], ws_kpi["B4"] = "Key Performance Indicator", "Value"
    for cell in (ws_kpi["A4"], ws_kpi["B4"]):
        cell.fill, cell.font = header_fill, header_font

    for idx, (label, val, num_fmt) in enumerate(kpi_rows, start=5):
        ws_kpi.cell(idx, 1, label).font = bold_font
        c = ws_kpi.cell(idx, 2, val)
        c.number_format = num_fmt
        if idx % 2 == 1:
            ws_kpi.cell(idx, 1).fill = sub_fill
            c.fill = sub_fill

    ws_kpi.column_dimensions["A"].width = 32
    ws_kpi.column_dimensions["B"].width = 20

    def write_table_sheet(title: str, t_rows: list[dict[str, Any]], cols: list[tuple[str, str, str]]) -> openpyxl.worksheet.worksheet.Worksheet:
        ws = wb.create_sheet(title)
        for c_idx, (_, hdr, _) in enumerate(cols, start=1):
            cell = ws.cell(1, c_idx, hdr)
            cell.fill, cell.font = header_fill, header_font
            cell.alignment = Alignment(horizontal="center")
        for r_idx, row in enumerate(t_rows, start=2):
            for c_idx, (key, _, fmt) in enumerate(cols, start=1):
                cell = ws.cell(r_idx, c_idx, row[key])
                if fmt:
                    cell.number_format = fmt
        for c_idx in range(1, len(cols) + 1):
            ws.column_dimensions[get_column_letter(c_idx)].width = 22
        return ws

    ws_mon = write_table_sheet(
        "Monthly Trend",
        metrics["monthly"],
        [("year_month", "Month", "@"), ("revenue", "Net Revenue", "$#,##0"), ("profit", "Profit", "$#,##0"), ("orders", "Orders", "#,##0"), ("margin_pct", "Margin (%)", "0.00")],
    )
    lc = LineChart()
    lc.title = "Monthly Net Revenue & Profit (2024-2025)"
    lc.y_axis.title = "USD"
    lc.add_data(Reference(ws_mon, min_col=2, min_row=1, max_col=3, max_row=len(metrics["monthly"]) + 1), titles_from_data=True)
    lc.set_categories(Reference(ws_mon, min_col=1, min_row=2, max_row=len(metrics["monthly"]) + 1))
    lc.width, lc.height = 20, 11
    ws_mon.add_chart(lc, "G2")

    ws_reg = write_table_sheet(
        "Regional Performance",
        metrics["regions"],
        [("region", "Region", "@"), ("revenue", "Net Revenue", "$#,##0"), ("profit", "Profit", "$#,##0"), ("orders", "Orders", "#,##0"), ("margin_pct", "Margin (%)", "0.00"), ("avg_discount_pct", "Avg Discount (%)", "0.00")],
    )
    bc = BarChart()
    bc.title = "Net Revenue vs Profit by Region"
    bc.add_data(Reference(ws_reg, min_col=2, min_row=1, max_col=3, max_row=len(metrics["regions"]) + 1), titles_from_data=True)
    bc.set_categories(Reference(ws_reg, min_col=1, min_row=2, max_row=len(metrics["regions"]) + 1))
    bc.width, bc.height = 18, 11
    ws_reg.add_chart(bc, "H2")

    write_table_sheet(
        "Product Performance",
        metrics["top_products"],
        [("category", "Category", "@"), ("product_name", "Product Name", "@"), ("revenue", "Net Revenue", "$#,##0"), ("profit", "Profit", "$#,##0"), ("units", "Units Sold", "#,##0"), ("margin_pct", "Margin (%)", "0.00")],
    )

    write_table_sheet(
        "Discount Impact",
        metrics["discount_impact"],
        [("discount_label", "Discount Tier", "@"), ("orders", "Orders", "#,##0"), ("revenue", "Net Revenue", "$#,##0"), ("profit", "Profit", "$#,##0"), ("margin_pct", "Margin (%)", "0.00")],
    )

    ws_raw = wb.create_sheet("Cleaned Orders Sample")
    sample = rows[:500]
    cols_list = list(sample[0].keys())
    for c_idx, col_name in enumerate(cols_list, start=1):
        cell = ws_raw.cell(1, c_idx, col_name)
        cell.fill, cell.font = header_fill, header_font
    for r_idx, row in enumerate(sample, start=2):
        for c_idx, col_name in enumerate(cols_list, start=1):
            ws_raw.cell(r_idx, c_idx, row[col_name])

    wb.save(out_path)


def export_pdf_report(metrics: dict[str, Any], chart_paths: list[str], out_pdf: str) -> None:
    """Generate a client-ready PDF Executive Sales Report."""
    doc = SimpleDocTemplate(out_pdf, pagesize=letter, rightMargin=42, leftMargin=42, topMargin=42, bottomMargin=42)
    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=20, textColor=colors.HexColor("#0F172A"), spaceAfter=6)
    h2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=13, textColor=colors.HexColor("#1E3A8A"), spaceBefore=12, spaceAfter=6)
    body = ParagraphStyle("Body", parent=styles["BodyText"], fontSize=10, leading=14, textColor=colors.HexColor("#334155"))

    k = metrics["kpis"]
    top_cat = metrics["categories"][0]
    top_prod = metrics["top_products"][0]
    top_reg = metrics["regions"][0]
    latam = [r for r in metrics["regions"] if r["region"] == "Latin America"][0]

    story = [
        Paragraph("Business Sales Performance Analytics", h1),
        Paragraph("Client-Ready Executive Report | Future Interns Data Science & Analytics (FUTURE_DS_01)", body),
        Spacer(1, 12),
        Paragraph("1. Executive KPI Overview", h2),
    ]

    kpi_table_data = [
        ["Metric", "2024-2025 Performance", "Metric", "2024-2025 Performance"],
        ["Total Net Revenue", f"${k['total_net_revenue']:,.2f}", "Total Gross Profit", f"${k['total_profit']:,.2f}"],
        ["Overall Profit Margin", f"{k['overall_margin_pct']:.2f}%", "YoY Revenue Growth", f"+{k['yoy_revenue_growth_pct']:.2f}%"],
        ["Total Orders", f"{k['total_orders']:,}", "Average Order Value", f"${k['average_order_value']:,.2f}"],
        ["Unique Customers", f"{k['unique_customers']:,}", "Total Units Sold", f"{k['total_units_sold']:,}"],
    ]
    tbl = Table(kpi_table_data, colWidths=[1.6 * inch, 1.8 * inch, 1.6 * inch, 1.8 * inch])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A8A")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#F8FAFC")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    story.extend([tbl, Spacer(1, 10), Paragraph("2. Key Findings & Strategic Insights", h2)])

    bullets = [
        f"• <b>Strong YoY Expansion:</b> Net revenue climbed +{k['yoy_revenue_growth_pct']:.1f}% from ${k['revenue_2024']:,.0f} (2024) to ${k['revenue_2025']:,.0f} (2025), driven by Q4 holiday demand spikes.",
        f"• <b>Category Leader:</b> {top_cat['category']} dominates revenue share at {top_cat['rev_share_pct']:.1f}% (${top_cat['revenue']:,.0f}), anchored by {top_prod['product_name']} (${top_prod['revenue']:,.0f}).",
        f"• <b>Regional Powerhouse vs Margin Drag:</b> {top_reg['region']} leads in both revenue (${top_reg['revenue']:,.0f}) and margin ({top_reg['margin_pct']:.1f}%). By contrast, Latin America shows the lowest margin ({latam['margin_pct']:.1f}%) due to elevated average discounts ({latam['avg_discount_pct']:.1f}%).",
        "• <b>Discount Threshold Alert:</b> Orders with 0%–10% discounts sustain healthy margins, whereas 20%–30% promotional discounts sharply compress profit margins.",
    ]
    for b in bullets:
        story.append(Paragraph(b, body))
        story.append(Spacer(1, 4))

    story.append(Paragraph("3. Visual Analytics", h2))
    for path in chart_paths:
        story.append(RLImage(path, width=6.7 * inch, height=3.3 * inch))
        story.append(Spacer(1, 8))

    story.append(Paragraph("4. Actionable Recommendations", h2))
    recs = [
        "1. <b>Cap Deep Discounts at 15%:</b> Replace blanket 20–30% discounts (especially in Latin America) with tiered bundle pricing to recover margin.",
        "2. <b>Pre-Position Q4 Inventory:</b> Increase Technology stock allocation by 25% ahead of Oct–Dec peak season to prevent stockouts on laptops and monitors.",
        "3. <b>Cross-Sell High-Margin Supplies:</b> Attach Office Supplies (39%–52% base margins) as checkout add-ons to Corporate Technology orders.",
    ]
    for r in recs:
        story.append(Paragraph(r, body))
        story.append(Spacer(1, 4))

    doc.build(story)


def export_interactive_dashboard(rows: list[dict[str, Any]], out_html: str) -> None:
    """Export a self-contained Power BI-style interactive HTML dashboard."""
    agg: dict[tuple[Any, ...], dict[str, Any]] = {}
    for r in rows:
        key = (r["year"], r["region"], r["category"], r["year_month"], r["product_name"])
        if key not in agg:
            agg[key] = {
                "year": r["year"], "region": r["region"], "category": r["category"],
                "year_month": r["year_month"], "product_name": r["product_name"],
                "revenue": 0.0, "profit": 0.0, "orders": 0, "units": 0,
            }
        agg[key]["revenue"] += r["net_revenue"]
        agg[key]["profit"] += r["profit"]
        agg[key]["orders"] += 1
        agg[key]["units"] += r["quantity"]

    records = [
        {**v, "revenue": round(v["revenue"], 2), "profit": round(v["profit"], 2)}
        for v in agg.values()
    ]
    records_json = json.dumps(records)

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Business Sales Performance Dashboard | FUTURE_DS_01</title>
<style>
  :root {{ --bg:#f1f5f9; --card:#ffffff; --ink:#0f172a; --muted:#64748b; --primary:#2563eb; --accent:#10b981; --border:#e2e8f0; }}
  * {{ box-sizing:border-box; font-family:"Segoe UI",system-ui,sans-serif; }}
  body {{ margin:0; background:var(--bg); color:var(--ink); }}
  header {{ background:linear-gradient(135deg,#0f172a,#1e3a8a); color:#fff; padding:22px 32px; display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:16px; }}
  header h1 {{ margin:0; font-size:22px; }}
  header p {{ margin:4px 0 0; color:#cbd5e1; font-size:13px; }}
  .filters {{ display:flex; gap:12px; flex-wrap:wrap; }}
  select {{ padding:8px 12px; border-radius:8px; border:1px solid #334155; background:#1e293b; color:#fff; font-size:13px; cursor:pointer; }}
  main {{ max-width:1280px; margin:24px auto; padding:0 20px 40px; }}
  .kpi-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(210px,1fr)); gap:16px; margin-bottom:20px; }}
  .card {{ background:var(--card); border:1px solid var(--border); border-radius:12px; padding:18px 20px; box-shadow:0 1px 3px rgba(15,23,42,0.05); }}
  .kpi-label {{ font-size:12px; font-weight:600; text-transform:uppercase; color:var(--muted); }}
  .kpi-val {{ font-size:28px; font-weight:700; margin-top:6px; }}
  .kpi-sub {{ font-size:12px; color:var(--accent); margin-top:4px; font-weight:600; }}
  .grid-2 {{ display:grid; grid-template-columns:1.35fr 1fr; gap:16px; margin-bottom:20px; }}
  @media (max-width:920px) {{ .grid-2 {{ grid-template-columns:1fr; }} }}
  h2 {{ font-size:15px; margin:0 0 14px; }}
  table {{ width:100%; border-collapse:collapse; font-size:13px; }}
  th, td {{ text-align:left; padding:9px 10px; border-bottom:1px solid var(--border); }}
  th {{ color:var(--muted); font-size:11px; text-transform:uppercase; }}
  .num {{ text-align:right; font-variant-numeric:tabular-nums; }}
  .pill {{ display:inline-block; padding:2px 8px; border-radius:999px; font-size:11px; font-weight:600; background:#dbeafe; color:#1d4ed8; }}
</style>
</head>
<body>
<header>
  <div>
    <h1>Business Sales Performance Analytics</h1>
    <p>Future Interns — Data Science & Analytics (FUTURE_DS_01) | Interactive BI Dashboard</p>
  </div>
  <div class="filters">
    <select id="fYear"><option value="ALL">All Years (2024–2025)</option><option value="2024">2024</option><option value="2025">2025</option></select>
    <select id="fRegion"><option value="ALL">All Regions</option><option value="North America">North America</option><option value="Europe">Europe</option><option value="Asia-Pacific">Asia-Pacific</option><option value="Latin America">Latin America</option></select>
    <select id="fCat"><option value="ALL">All Categories</option><option value="Technology">Technology</option><option value="Office Furniture">Office Furniture</option><option value="Office Supplies">Office Supplies</option></select>
  </div>
</header>
<main>
  <section class="kpi-grid">
    <div class="card"><div class="kpi-label">Net Revenue</div><div class="kpi-val" id="kRev">-</div><div class="kpi-sub" id="kOrders">-</div></div>
    <div class="card"><div class="kpi-label">Gross Profit</div><div class="kpi-val" id="kProf">-</div><div class="kpi-sub" id="kMargin">-</div></div>
    <div class="card"><div class="kpi-label">Average Order Value</div><div class="kpi-val" id="kAov">-</div><div class="kpi-sub" id="kUnits">-</div></div>
    <div class="card"><div class="kpi-label">Top Category</div><div class="kpi-val" id="kTopCat" style="font-size:22px">-</div><div class="kpi-sub" id="kTopReg">-</div></div>
  </section>
  <section class="grid-2">
    <div class="card"><h2>Monthly Revenue & Profit Trajectory</h2><svg id="trendSvg" viewBox="0 0 700 300" style="width:100%;height:auto"></svg></div>
    <div class="card"><h2>Revenue by Region</h2><svg id="regionSvg" viewBox="0 0 500 300" style="width:100%;height:auto"></svg></div>
  </section>
  <section class="card">
    <h2>Top Products Performance</h2>
    <table><thead><tr><th>Product</th><th>Category</th><th class="num">Units</th><th class="num">Net Revenue</th><th class="num">Profit</th><th class="num">Margin %</th></tr></thead><tbody id="prodBody"></tbody></table>
  </section>
</main>
<script>
const DATA = {records_json};
const fmtM = v => v >= 1e6 ? "$" + (v/1e6).toFixed(2) + "M" : v >= 1e3 ? "$" + (v/1e3).toFixed(1) + "K" : "$" + v.toFixed(0);
const fmtFull = v => "$" + v.toLocaleString("en-US", {{maximumFractionDigits: 0}});

function render() {{
  const yr = document.getElementById("fYear").value;
  const reg = document.getElementById("fRegion").value;
  const cat = document.getElementById("fCat").value;
  const rows = DATA.filter(d => (yr==="ALL"||String(d.year)===yr) && (reg==="ALL"||d.region===reg) && (cat==="ALL"||d.category===cat));
  let rev=0, prof=0, orders=0, units=0;
  const byMonth={{}}, byReg={{}}, byCat={{}}, byProd={{}};
  for (const r of rows) {{
    rev += r.revenue; prof += r.profit; orders += r.orders; units += r.units;
    byMonth[r.year_month] = byMonth[r.year_month] || {{rev:0, prof:0}};
    byMonth[r.year_month].rev += r.revenue; byMonth[r.year_month].prof += r.profit;
    byReg[r.region] = (byReg[r.region]||0) + r.revenue;
    byCat[r.category] = (byCat[r.category]||0) + r.revenue;
    if (!byProd[r.product_name]) byProd[r.product_name] = {{cat:r.category, rev:0, prof:0, units:0}};
    byProd[r.product_name].rev += r.revenue; byProd[r.product_name].prof += r.profit; byProd[r.product_name].units += r.units;
  }}
  const margin = rev > 0 ? (prof/rev*100) : 0;
  const aov = orders > 0 ? (rev/orders) : 0;
  document.getElementById("kRev").textContent = fmtM(rev);
  document.getElementById("kOrders").textContent = orders.toLocaleString() + " orders";
  document.getElementById("kProf").textContent = fmtM(prof);
  document.getElementById("kMargin").textContent = margin.toFixed(1) + "% profit margin";
  document.getElementById("kAov").textContent = fmtFull(aov);
  document.getElementById("kUnits").textContent = units.toLocaleString() + " units sold";
  document.getElementById("kTopCat").textContent = Object.entries(byCat).sort((a,b)=>b[1]-a[1])[0]?.[0] || "-";
  document.getElementById("kTopReg").textContent = "Top region: " + (Object.entries(byReg).sort((a,b)=>b[1]-a[1])[0]?.[0] || "-");

  const months = Object.keys(byMonth).sort();
  if (months.length) {{
    const maxV = Math.max(...months.map(m=>byMonth[m].rev))*1.15;
    const pl=62, pr=20, pt=20, pb=36, w=700-pl-pr, h=300-pt-pb;
    let html = "";
    for (let i=0; i<=4; i++) {{
      const y = pt + h - (i/4)*h;
      html += `<line x1="${{pl}}" y1="${{y}}" x2="${{pl+w}}" y2="${{y}}" stroke="#e2e8f0"/>`;
      html += `<text x="${{pl-8}}" y="${{y+4}}" text-anchor="end" font-size="11" fill="#64748b">${{fmtM(maxV*i/4)}}</text>`;
    }}
    html += `<polyline fill="none" stroke="#2563eb" stroke-width="3" points="${{months.map((m,i)=>`${{pl+(i/Math.max(1,months.length-1))*w}},${{pt+h-(byMonth[m].rev/maxV)*h}}`).join(" ")}}"/>`;
    html += `<polyline fill="none" stroke="#10b981" stroke-width="3" points="${{months.map((m,i)=>`${{pl+(i/Math.max(1,months.length-1))*w}},${{pt+h-(byMonth[m].prof/maxV)*h}}`).join(" ")}}"/>`;
    months.forEach((m,i) => {{ if (i % Math.max(1, Math.floor(months.length/6)) === 0) html += `<text x="${{pl+(i/Math.max(1,months.length-1))*w}}" y="${{pt+h+20}}" text-anchor="middle" font-size="10" fill="#64748b">${{m}}</text>`; }});
    document.getElementById("trendSvg").innerHTML = html;
  }}

  const regs = Object.entries(byReg).sort((a,b)=>b[1]-a[1]);
  const maxR = Math.max(...regs.map(r=>r[1]), 1)*1.18;
  document.getElementById("regionSvg").innerHTML = regs.map(([name,val], i) => {{
    const y = 26 + i*62, bw = (val/maxR)*260;
    return `<text x="125" y="${{y+18}}" text-anchor="end" font-size="12" font-weight="600" fill="#0f172a">${{name}}</text><rect x="135" y="${{y}}" width="260" height="28" rx="6" fill="#f1f5f9"/><rect x="135" y="${{y}}" width="${{bw}}" height="28" rx="6" fill="#2563eb"/><text x="${{143+bw}}" y="${{y+18}}" font-size="12" font-weight="700" fill="#334155">${{fmtM(val)}}</text>`;
  }}).join("");

  document.getElementById("prodBody").innerHTML = Object.entries(byProd).sort((a,b)=>b[1].rev-a[1].rev).slice(0,10).map(([name,p]) => {{
    const m = p.rev > 0 ? (p.prof/p.rev*100) : 0;
    return `<tr><td><strong>${{name}}</strong></td><td><span class="pill">${{p.cat}}</span></td><td class="num">${{p.units.toLocaleString()}}</td><td class="num">${{fmtFull(p.rev)}}</td><td class="num">${{fmtFull(p.prof)}}</td><td class="num">${{m.toFixed(1)}}%</td></tr>`;
  }}).join("");
}}
["fYear","fRegion","fCat"].forEach(id => document.getElementById(id).addEventListener("change", render));
render();
</script>
</body>
</html>
"""
    os.makedirs(os.path.dirname(out_html), exist_ok=True)
    with open(out_html, "w", encoding="utf-8") as f:
        f.write(html)


def run_pipeline() -> dict[str, Any]:
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(VIS_DIR, exist_ok=True)
    os.makedirs(DASH_DIR, exist_ok=True)

    raw_path = os.path.join(DATA_DIR, "raw_business_sales.csv")
    generate_sales_dataset(raw_path)
    raw_rows = load_raw_csv(raw_path)

    rows, audit = clean_sales_data(raw_rows)
    cleaned_path = os.path.join(DATA_DIR, "cleaned_business_sales.csv")
    with open(cleaned_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    metrics = compute_metrics(rows, audit)
    with open(os.path.join(OUT_DIR, "sales_metrics.json"), "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    m_data = metrics["monthly"]
    c1_png = os.path.join(VIS_DIR, "01_monthly_revenue_profit_trend.png")
    save_dual_line_chart(
        c1_png,
        os.path.join(VIS_DIR, "01_monthly_revenue_profit_trend.svg"),
        "Monthly Net Revenue & Gross Profit Trend (2024-2025)",
        "Strong Q4 seasonal surges with steady YoY baseline expansion",
        [r["year_month"] for r in m_data],
        [r["revenue"] for r in m_data],
        [r["profit"] for r in m_data],
        "Net Revenue",
        "Gross Profit",
    )

    top8 = metrics["top_products"][:8]
    c2_png = os.path.join(VIS_DIR, "02_top_products_revenue.png")
    save_horizontal_bar_chart(
        c2_png,
        os.path.join(VIS_DIR, "02_top_products_revenue.svg"),
        "Top 8 Products by Net Revenue",
        "Annotated with net revenue and realized profit margin %",
        [r["product_name"] for r in top8],
        [r["revenue"] for r in top8],
        secondary_labels=[f"{r['margin_pct']:.1f}% margin" for r in top8],
    )

    reg_data = metrics["regions"]
    c3_png = os.path.join(VIS_DIR, "03_regional_revenue_profit.png")
    save_grouped_bar_chart(
        c3_png,
        os.path.join(VIS_DIR, "03_regional_revenue_profit.svg"),
        "Regional Revenue vs. Profit Performance",
        "North America leads volume & margin; Latin America shows discount drag",
        [r["region"] for r in reg_data],
        [r["revenue"] for r in reg_data],
        [r["profit"] for r in reg_data],
        "Net Revenue",
        "Gross Profit",
    )

    disc_data = metrics["discount_impact"]
    c4_png = os.path.join(VIS_DIR, "04_discount_margin_impact.png")
    save_horizontal_bar_chart(
        c4_png,
        os.path.join(VIS_DIR, "04_discount_margin_impact.svg"),
        "Profit Margin Compression by Discount Tier",
        "Deep discounts (>=20%) erode realized profitability across categories",
        [r["discount_label"] for r in disc_data],
        [r["margin_pct"] for r in disc_data],
        value_formatter=lambda v: f"{v:.1f}%",
        bar_color=PALETTE["warning"],
        secondary_labels=[f"{r['orders']:,} orders" for r in disc_data],
    )

    export_excel_workbook(rows, metrics, os.path.join(OUT_DIR, "Business_Sales_Performance_Workbook.xlsx"))
    export_pdf_report(metrics, [c1_png, c2_png, c3_png, c4_png], os.path.join(OUT_DIR, "Executive_Sales_Report.pdf"))
    export_interactive_dashboard(rows, os.path.join(DASH_DIR, "index.html"))

    print("FUTURE_DS_01 pipeline complete.")
    print(json.dumps(metrics["kpis"], indent=2))
    return metrics


if __name__ == "__main__":
    run_pipeline()
