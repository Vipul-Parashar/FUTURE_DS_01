# Executive Report: Business Sales Performance Analytics (2024–2025)

**Prepared for:** Executive Leadership & Commercial Strategy Team  
**Track:** Future Interns — Data Science & Analytics (`FUTURE_DS_01`)

---

## 1. Executive Summary

An end-to-end analysis of **4,200 cleaned sales orders** across **1,362 unique customers** and **4 global regions** reveals **$5,361,497.02** in net revenue and **$1,216,178.56** in gross profit (**22.68%** margin). Revenue grew **+2.55% YoY** from **$2,646,957.33 (2024)** to **$2,714,539.69 (2025)**. While top-line growth is healthy, margin leakage from aggressive discounting (20%–30% tiers) and regional pricing inconsistency in Latin America represent immediate profit-recovery opportunities.

---

## 2. Data Quality & ETL Pipeline

Raw transactional data (`4,218` rows) underwent automated validation and cleaning:
- **Deduplication:** Removed **18** duplicate `order_id` records.
- **Standardization:** Trimmed leading/trailing whitespace on `segment` values.
- **Imputation:** Imputed **32** missing `shipping_cost` values using category-level medians.
- **Feature Engineering:** Derived `year`, `quarter`, `year_month`, recalculated `profit`, and `profit_margin_pct`.

---

## 3. Category & Product Performance

| Category | Orders | Units Sold | Net Revenue | Revenue Share | Gross Profit | Margin % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Technology** | 2,130 | 7,713 | $3,871,666.99 | 72.21% | $863,766.46 | 22.31% |
| **Office Furniture** | 1,051 | 3,730 | $1,251,622.07 | 23.34% | $267,343.63 | 21.36% |
| **Office Supplies** | 1,019 | 3,499 | $238,207.96 | 4.44% | $85,068.47 | **35.71%** |

### Top 5 Revenue-Generating Products
1. **ProBook 15 Ultra Laptop** (Technology): **$1,457,791.63** revenue | 1,224 units | 18.52% margin
2. **AeroTab Pro 12 Tablet** (Technology): **$1,079,447.32** revenue | 1,609 units | 22.11% margin
3. **ClearView 27" 4K Monitor** (Technology): **$641,363.98** revenue | 1,577 units | 22.91% margin
4. **StandUp Motorized Desk** (Office Furniture): **$480,601.59** revenue | 779 units | 21.77% margin
5. **ErgoFlex Executive Chair** (Office Furniture): **$469,716.68** revenue | 1,011 units | 25.02% margin

*Note:* **NoiseCancel Studio Headphones** ($460,086.71 revenue) combines high volume (**1,939 units**) with an exceptional **31.73%** profit margin.

---

## 4. Regional & Customer Segment Performance

| Region | Orders | Net Revenue | Gross Profit | Profit Margin % | Avg Discount % |
| --- | ---: | ---: | ---: | ---: | ---: |
| **North America** | 1,426 | $2,049,356.40 | $479,898.18 | **23.42%** | 6.50% |
| **Europe** | 1,132 | $1,419,377.17 | $331,061.26 | 23.32% | 6.92% |
| **Asia-Pacific** | 1,038 | $1,229,585.43 | $284,052.83 | 23.10% | 7.12% |
| **Latin America** | 604 | $663,178.02 | $121,166.29 | **18.27%** | **12.62%** |

| Customer Segment | Orders | Net Revenue | Avg Order Value | Margin % |
| --- | ---: | ---: | ---: | ---: |
| **Corporate** | 1,486 | $2,958,772.14 | **$1,991.10** | 22.95% |
| **Small Business** | 1,406 | $1,493,174.91 | $1,062.00 | 22.48% |
| **Consumer** | 1,308 | $909,549.97 | $695.37 | 22.17% |

---

## 5. Discount Compression Diagnostic

| Discount Tier | Orders | Net Revenue | Gross Profit | Realized Margin % |
| --- | ---: | ---: | ---: | ---: |
| **0% Discount** | 1,418 | $1,902,947.06 | $546,494.73 | **28.72%** |
| **5% Discount** | 990 | $1,387,708.18 | $340,346.00 | 24.53% |
| **10% Discount** | 792 | $959,088.89 | $201,172.31 | 20.98% |
| **15% Discount** | 542 | $629,873.70 | $102,409.18 | 16.26% |
| **20% Discount** | 262 | $295,382.83 | $30,420.47 | 10.30% |
| **30% Discount** | 196 | $186,496.36 | **-$4,664.13** | **-2.50%** |

Every order in the **30% discount tier** operates at a net loss after COGS and shipping costs.

---

## 6. Strategic Recommendations

1. **Enforce a 15% Maximum Discount Cap:** Eliminating 20%–30% blanket discounting immediately stops -$4.6K direct losses and protects contribution margin.
2. **Regional Pricing Governance in Latin America:** Require manager sign-off for discounts >10% and introduce value-added bundles (free accessories/extended warranty) instead of price cuts.
3. **Pre-Position Q4 Peak Inventory:** November and December account for significant revenue spikes (Nov 2025: $332.3K, Dec 2025: $315.2K); ramp Technology procurement in September.
4. **Corporate Cross-Sell Bundles:** Pair Office Supplies (35.71% margin) and NoiseCancel Headphones (31.73% margin) with Corporate laptop/monitor orders.
