# Definitions and formulas

## Days of supply

Units on hand divided by average daily demand. It answers: at the current rate of demand, how many days until this stock runs out?

When average daily demand is zero, days of supply is not defined. The report shows "no demand" and flags the SKU as dead stock if units are on hand.

## Inventory value

Units on hand multiplied by unit cost. This is the money tied up in that SKU.

## Annual usage value

Average daily demand multiplied by 365, multiplied by unit cost. It measures how much value flows through a SKU in a year, which is different from how much is sitting on the shelf today.

## ABC class

SKUs are ranked by annual usage value, highest first.

- Class A: the SKUs that make up the first 80 percent of total annual usage value.
- Class B: the next 15 percent.
- Class C: the remaining 5 percent.

The SKU that crosses a boundary is counted in the class it completes, so one dominant SKU is class A even if it alone passes 80 percent. If total annual usage value is zero, every SKU is class C.

Class A items deserve the closest control, because a small percentage error there is a large amount of money. Class C items can usually be managed with simple rules.

## Excess units and excess value

Excess units are units on hand beyond the target days of supply:

```text
excess units = max(0, on hand - avg daily demand x target days)
```

Excess value is excess units multiplied by unit cost. With no demand, every unit on hand counts as excess, and the SKU is also flagged as dead stock.

The target is yours to set with `--target-days`. Sixty days is the default. A fast moving item with a short lead time may need far less. A slow item with a long lead time may need more.

## Dead stock

Stock on hand where either:

- average daily demand is zero, or
- the last sale was 180 days ago or more, when `last_sale_days_ago` is provided.

Dead stock value in the summary is the full inventory value of those SKUs.

## Understock

Days of supply below the lead time. Even if you order today, the new stock arrives after the shelf is empty. The fix is some mix of ordering earlier, ordering more, shortening lead time, or accepting the gap with open eyes.

## Out of stock

Nothing on hand while demand continues. These SKUs also count as understock.
