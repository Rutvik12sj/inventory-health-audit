# Inventory Health Audit

A small tool that checks the health of your inventory from a simple CSV file. For each SKU it shows days of supply, inventory value, ABC class, excess stock beyond a target, dead stock, and SKUs that will run out before a replenishment can arrive.

No account, no sign up, and no data leaves your computer. The tool reads your CSV and prints a report.

## What you need

A CSV file with one row per SKU and these columns:

| Column | Meaning |
| --- | --- |
| `sku` | Your item code |
| `on_hand` | Units in stock right now |
| `unit_cost` | Cost of one unit |
| `avg_daily_demand` | Average units sold or used per day |
| `lead_time_days` | Days a replenishment order takes to arrive |
| `last_sale_days_ago` | Optional. Days since the last sale |

Example, also in `examples/sample.csv` with made up numbers:

```csv
sku,on_hand,unit_cost,avg_daily_demand,lead_time_days,last_sale_days_ago
A-100,500,20.00,10,14,1
B-200,2000,5.00,10,21,3
C-300,300,50.00,0,30,240
```

## Install

This package is not on PyPI. Clone the repository and install from the clone:

```bash
git clone https://github.com/Rutvik12sj/inventory-health-audit.git
cd inventory-health-audit
pip install .
```

Python 3.9 or later. There are no third party dependencies. You can also skip installing and run it from the clone with `PYTHONPATH=src python -m inventory_health_audit.cli`.

## Run it

```bash
inventory-health-audit audit examples/sample.csv
```

That prints a markdown report. Useful options:

```bash
# Judge excess against 45 days of supply instead of the default 60
inventory-health-audit audit my-stock.csv --target-days 45

# JSON report, saved to a file
inventory-health-audit audit my-stock.csv --format json --output report.json
```

## What the report tells you

- Summary: total inventory value, excess value beyond your target days, and dead stock value.
- One row per SKU: days of supply, value, ABC class, excess units and value, and flags.
- Findings in plain words, for example a SKU with 5 days of supply against a 10 day lead time, or stock with no demand at all.

Flags used in the report:

- `dead_stock`: stock on hand with no demand, or no sale in 180 days or more.
- `understock`: days of supply is below the lead time, so stock runs out before a new order can arrive.
- `out_of_stock`: nothing on hand while demand continues.
- `excess`: stock beyond your target days of supply.

Definitions and formulas are in [docs/definitions.md](docs/definitions.md).

## Limits

Average daily demand is a single average, so seasonal items need a demand figure that matches the season you are planning for. ABC class ranks by annual usage value only. The tool does not forecast demand or place orders. It shows where money is sitting still and where stock will run out, so you can decide what to do.

## Licence

MIT. See [LICENSE](LICENSE).
