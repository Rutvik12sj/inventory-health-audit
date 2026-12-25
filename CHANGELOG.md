# Changelog

## 0.1.0

First release.

- Audit a CSV of SKUs for days of supply, inventory value, and ABC class by annual usage value.
- Excess units and excess value beyond a target days of supply, set with `--target-days`.
- Dead stock flags for no demand or no sale in 180 days or more.
- Understock flags when days of supply falls below lead time, plus out of stock flags.
- Markdown and JSON reports from the `audit` command.
