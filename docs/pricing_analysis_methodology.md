
# Marketplace Pricing Analysis

## Objective
Compare product MRP across marketplaces, identify price-parity gaps above 10%, and estimate an indicative margin using transfer price as a cost proxy.

## Source
- Dataset: May-2022.csv
- Source records: 1,330 SKU-size combinations
- Marketplaces: Ajio, Amazon, Amazon FBA, Flipkart, Limeroad, Myntra, Paytm and Snapdeal.

## Methodology

### Price parity
For each SKU, compare valid positive marketplace prices.

Price spread percentage:

((Highest listed price - Lowest listed price) / Lowest listed price) * 100

A SKU is flagged when its price spread exceeds 10%. SKUs with fewer than two valid marketplace prices are excluded from the comparison.

### Indicative margin proxy
Amazon MRP margin proxy:

((Amazon MRP - Transfer Price) / Amazon MRP) * 100

Only positive, valid Amazon MRP and transfer-price values are included.

This is an indicative proxy, not actual net profit margin. Marketplace commissions, logistics, taxes, discounts, returns and other operating costs are not included.

## Results
- Total SKUs: 1,330
- SKUs with at least two valid marketplace prices: 1,293
- SKUs with price spread above 10%: 80
- Mean price spread: 1.86%
- Median price spread: 0%
- Maximum price spread: 47.20%
- SKUs with valid Amazon MRP and transfer price: 1,293
- Mean indicative margin proxy: 74.24%

## Notable observations
- Os168 size variants show a maximum price spread of approximately 47.20%, between ₹1,695 and ₹2,495.
- Os291 size variants show a price spread of approximately 27.86%, between ₹1,795 and ₹2,295.
- 80 SKUs exceed the project's 10% price-parity threshold.

## Limitations
- The marketplace pricing file uses SKU identifiers that do not directly match the Amazon order dataset.
- Therefore, these pricing results cannot be reliably attributed to individual Amazon order lines.
- The pricing reference is from May 2022 and should not be interpreted as current marketplace pricing.
- The margin proxy does not represent actual realized profitability.

## Output
`data/processed/marketplace_pricing_analysis.csv`
