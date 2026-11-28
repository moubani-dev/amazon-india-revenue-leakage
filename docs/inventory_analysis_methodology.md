
# Inventory Analysis Methodology

## Source
- Inventory: Sale Report.csv
- Sales demand: Amazon Sale Report.csv
- Analysis period: 31 March 2022 to 29 June 2022
- Observation window: 91 days

## Demand Calculation
Demand is calculated using order lines classified as delivered with positive quantity.

Average daily demand = Delivered units / 91

## Days of Inventory Cover
Days of cover = Available stock / Average daily demand

## ABC Classification
SKUs are ranked by delivered revenue:
- A: cumulative revenue contribution up to 80%
- B: cumulative revenue contribution above 80% and up to 95%
- C: remaining revenue contribution

This is revenue-based ABC classification, not inventory-cost-based classification.

## Stock-out Risk Thresholds
- Critical: less than 7 days of cover
- High: 7 to less than 14 days
- Medium: 14 to less than 30 days
- Low: 30 days or more
- No recorded demand: zero delivered units in the observation period

## Data Limitations
- The inventory source does not provide a verified snapshot date.
- Days of cover is a historical estimate, not a live forecast.
- SKUs without delivered demand are not automatically considered obsolete.
- ABC classification uses delivered revenue because validated SKU-level inventory costs are unavailable.
- Some inventory SKUs could not be matched to the Amazon product dimension.

## ABC Inventory Classification and Dead-Stock Candidates

### Objective
Classify inventory SKUs based on cumulative delivered revenue and identify products that have available stock but no recorded delivered sales.

### Methodology
- Joined inventory records with delivered sales using the normalized SKU key.
- Aggregated delivered revenue and delivered units at SKU level.
- Sorted SKUs by delivered revenue in descending order.
- Calculated cumulative revenue contribution.
- Classified SKUs into:
  - **A:** First 80% of cumulative delivered revenue.
  - **B:** Next 15% of cumulative delivered revenue.
  - **C:** Remaining 5% of cumulative delivered revenue.
- Identified dead-stock candidates as SKUs with positive available stock and zero recorded delivered units.

### Results
| Metric | Result |
|---|---:|
| Inventory SKUs | 9,165 |
| Matched SKUs with delivered sales | 4,102 |
| Total stock units | 242,037 |
| A-class SKUs | 1,327 |
| B-class SKUs | 1,342 |
| C-class SKUs | 6,496 |
| Dead-stock candidates | 4,616 |

### Output Files
- `data/processed/abc_inventory_analysis.csv`
- `data/processed/dead_stock_candidates.csv`

### Limitations
No recorded delivered sales does not prove that a product is obsolete. These SKUs are candidates for further investigation. Inventory snapshot dates and the available sales-history period may affect the classification and stock assessment.