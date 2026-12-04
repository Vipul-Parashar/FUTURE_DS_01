# FUTURE_DS_01 — Business Sales Performance Analytics

**Track:** Data Science & Analytics (`DS`)  
**Program:** Future Interns  
**Deliverables:** Exploratory Analysis, KPI & Margin Diagnostics, Executive PDF Report, Excel BI Workbook, Interactive HTML Dashboard, and Visual Insights.

---

## 1. Project Overview

This project analyzes **4,200 cleaned B2B/B2C sales transactions** across **2024–2025** (`4,218` raw records before deduplication and imputation) to uncover revenue trajectories, top-performing products, category profitability, regional dynamics, and the margin impact of promotional discounting.

### Key Performance Indicators (2024–2025)

| KPI Metric | Value |
| --- | ---: |
| **Total Net Revenue** | **$5,361,497.02** |
| **Total Gross Profit** | **$1,216,178.56** |
| **Overall Profit Margin** | **22.68%** |
| **Total Orders / Units Sold** | **4,200 orders / 14,942 units** |
| **Average Order Value (AOV)** | **$1,276.55** |
| **2024 vs. 2025 YoY Revenue Growth** | **+2.55%** ($2.65M -> $2.71M) |

---

## 2. Visual Insights

### Monthly Revenue & Profit Trajectory
![Monthly Revenue & Profit Trend](visuals/01_monthly_revenue_profit_trend.svg)

### Top 8 Products by Net Revenue
![Top 8 Products](visuals/02_top_products_revenue.svg)

### Regional Revenue vs. Profit Performance
![Regional Performance](visuals/03_regional_revenue_profit.svg)

### Discount Tier Margin Compression
![Discount Margin Impact](visuals/04_discount_margin_impact.svg)

---

## 3. Core Findings & Actionable Recommendations

1. **Technology Anchors Revenue, Supplies Anchor Margin:** Technology generates **72.21%** of total net revenue ($3.87M at 22.31% margin), led by **ProBook 15 Ultra Laptop** ($1.46M) and **AeroTab Pro 12 Tablet** ($1.08M). Office Supplies delivers the highest margin (**35.71%**) despite only **4.44%** revenue share.
   - *Recommendation:* Bundle high-margin Office Supplies (33%–41% margin) at checkout on Corporate Technology orders ($1,991 AOV).
2. **Deep Discounts (>=20%) Destroy Profitability:** Orders with 0% discount realize **28.72%** profit margin, whereas 20% discounts drop to **10.30%** and 30% discounts turn **margin-negative (-2.50%, -$4,664 loss)**.
   - *Recommendation:* Cap promotional discounts at **15%** and replace 20%–30% markdowns with volume bundle pricing.
3. **Latin America Margin Drag:** North America leads both revenue (**$2.05M**) and margin (**23.42%**), while Latin America trails at **18.27%** margin driven by an elevated **12.62%** average discount rate.
   - *Recommendation:* Enforce regional discount approval guardrails in Latin America to recover 3–5 percentage points of gross margin.
4. **Strong Q4 Seasonality:** November–December consistently represent peak revenue months (Nov 2025 peaked at **$332,273**), requiring pre-Q4 stock allocation for Technology SKUs.

---

## 4. Repository Structure

```text
FUTURE_DS_01/
├── data/
│   ├── raw_business_sales.csv          # Raw dataset with realistic ETL noise
│   └── cleaned_business_sales.csv      # Cleaned, deduplicated, imputed dataset
├── dashboard/
│   └── index.html                      # Interactive BI Dashboard (filter by Year/Region/Category)
├── notebooks/
│   └── FUTURE_DS_01_Sales_Analysis.ipynb
├── outputs/
│   ├── Business_Sales_Performance_Workbook.xlsx  # Multi-tab Excel BI workbook + native charts
│   ├── Executive_Sales_Report.pdf                # Client-ready PDF report
│   └── sales_metrics.json                        # Structured KPI & breakdown metrics
├── src/
│   ├── generate_data.py                # Reproducible dataset generator
│   ├── charts.py                       # Dual PNG (2x) + SVG chart renderer
│   └── analyze.py                      # End-to-end ETL, analytics & export pipeline
├── visuals/                            # Publication-ready PNG & SVG charts
├── REPORT.md                           # Detailed client-ready executive report
├── LINKEDIN_POST.md                    # LinkedIn project summary draft
└── requirements.txt
```

---

## 5. How to Reproduce

```bash
pip install -r requirements.txt
python src/analyze.py
```

Open `dashboard/index.html` in any browser to explore the interactive sales dashboard, or open `outputs/Executive_Sales_Report.pdf` and `outputs/Business_Sales_Performance_Workbook.xlsx` for client-ready deliverables.
