"""Audit a CSV of SKUs for inventory health problems."""

import csv
import io
import json
from dataclasses import asdict, dataclass, field
from typing import Dict, List, Optional, TextIO

from .metrics import (
    abc_classes,
    annual_usage_value,
    days_of_supply,
    excess_units,
    inventory_value,
)

REQUIRED_COLUMNS = ["sku", "on_hand", "unit_cost", "avg_daily_demand", "lead_time_days"]
DEAD_STOCK_DAYS = 180


@dataclass
class SkuResult:
    sku: str
    on_hand: float
    unit_cost: float
    avg_daily_demand: float
    lead_time_days: float
    last_sale_days_ago: Optional[float]
    days_of_supply: Optional[float]
    inventory_value: float
    annual_usage_value: float
    abc_class: str
    excess_units: float
    excess_value: float
    flags: List[str] = field(default_factory=list)


@dataclass
class AuditReport:
    target_days: float
    rows: List[SkuResult]
    summary: Dict[str, float]
    findings: List[str]


def _number(row: Dict[str, str], column: str, line: int) -> float:
    raw = (row.get(column) or "").strip()
    if raw == "":
        raise ValueError(f"line {line}: {column} is empty")
    try:
        return float(raw)
    except ValueError:
        raise ValueError(f"line {line}: {column} value {raw!r} is not a number")


def _optional_number(row: Dict[str, str], column: str, line: int) -> Optional[float]:
    raw = (row.get(column) or "").strip()
    if raw == "":
        return None
    try:
        return float(raw)
    except ValueError:
        raise ValueError(f"line {line}: {column} value {raw!r} is not a number")


def audit_rows(rows: List[Dict[str, str]], target_days: float = 60) -> AuditReport:
    """Run the audit on parsed CSV rows."""
    if target_days < 0:
        raise ValueError("target_days cannot be negative")

    parsed = []
    seen = set()
    for index, row in enumerate(rows):
        line = index + 2
        sku = (row.get("sku") or "").strip()
        if not sku:
            raise ValueError(f"line {line}: sku is empty")
        if sku in seen:
            raise ValueError(f"line {line}: duplicate sku {sku!r}")
        seen.add(sku)
        parsed.append(
            {
                "sku": sku,
                "on_hand": _number(row, "on_hand", line),
                "unit_cost": _number(row, "unit_cost", line),
                "avg_daily_demand": _number(row, "avg_daily_demand", line),
                "lead_time_days": _number(row, "lead_time_days", line),
                "last_sale_days_ago": _optional_number(
                    row, "last_sale_days_ago", line
                ),
            }
        )

    annual = {
        item["sku"]: annual_usage_value(item["avg_daily_demand"], item["unit_cost"])
        for item in parsed
    }
    classes = abc_classes(annual)

    results: List[SkuResult] = []
    findings: List[str] = []
    for item in parsed:
        dos = days_of_supply(item["on_hand"], item["avg_daily_demand"])
        excess = excess_units(
            item["on_hand"], item["avg_daily_demand"], target_days
        )
        flags: List[str] = []

        dead = item["on_hand"] > 0 and (
            item["avg_daily_demand"] == 0
            or (
                item["last_sale_days_ago"] is not None
                and item["last_sale_days_ago"] >= DEAD_STOCK_DAYS
            )
        )
        if dead:
            flags.append("dead_stock")
            if item["avg_daily_demand"] == 0:
                findings.append(
                    f"{item['sku']}: dead stock, {item['on_hand']:g} units on hand "
                    f"with no demand, value {inventory_value(item['on_hand'], item['unit_cost']):.2f}."
                )
            else:
                findings.append(
                    f"{item['sku']}: dead stock, no sale in "
                    f"{item['last_sale_days_ago']:g} days, value "
                    f"{inventory_value(item['on_hand'], item['unit_cost']):.2f}."
                )

        if dos is not None and dos < item["lead_time_days"]:
            flags.append("understock")
            findings.append(
                f"{item['sku']}: understock, {dos:.1f} days of supply is below "
                f"the {item['lead_time_days']:g} day lead time."
            )

        if item["on_hand"] == 0 and item["avg_daily_demand"] > 0:
            flags.append("out_of_stock")
            findings.append(
                f"{item['sku']}: out of stock with demand of "
                f"{item['avg_daily_demand']:g} units a day."
            )

        if excess > 0 and not dead:
            flags.append("excess")
            findings.append(
                f"{item['sku']}: {excess:g} excess units beyond "
                f"{target_days:g} days of supply, value "
                f"{excess * item['unit_cost']:.2f}."
            )

        results.append(
            SkuResult(
                sku=item["sku"],
                on_hand=item["on_hand"],
                unit_cost=item["unit_cost"],
                avg_daily_demand=item["avg_daily_demand"],
                lead_time_days=item["lead_time_days"],
                last_sale_days_ago=item["last_sale_days_ago"],
                days_of_supply=dos,
                inventory_value=inventory_value(item["on_hand"], item["unit_cost"]),
                annual_usage_value=annual[item["sku"]],
                abc_class=classes[item["sku"]],
                excess_units=excess,
                excess_value=excess * item["unit_cost"],
                flags=flags,
            )
        )

    summary = {
        "sku_count": float(len(results)),
        "total_value": sum(r.inventory_value for r in results),
        "excess_value": sum(r.excess_value for r in results),
        "dead_value": sum(
            r.inventory_value for r in results if "dead_stock" in r.flags
        ),
        "dead_sku_count": float(
            sum(1 for r in results if "dead_stock" in r.flags)
        ),
        "understock_sku_count": float(
            sum(1 for r in results if "understock" in r.flags)
        ),
    }
    return AuditReport(
        target_days=target_days, rows=results, summary=summary, findings=findings
    )


def audit_csv(stream: TextIO, target_days: float = 60) -> AuditReport:
    reader = csv.DictReader(stream)
    if reader.fieldnames is None:
        raise ValueError("CSV file is empty")
    missing = [c for c in REQUIRED_COLUMNS if c not in reader.fieldnames]
    if missing:
        raise ValueError(f"CSV is missing columns: {', '.join(missing)}")
    return audit_rows(list(reader), target_days=target_days)


def report_to_json(report: AuditReport) -> str:
    payload = {
        "target_days": report.target_days,
        "summary": report.summary,
        "findings": report.findings,
        "rows": [asdict(row) for row in report.rows],
    }
    return json.dumps(payload, indent=2)


def report_to_markdown(report: AuditReport) -> str:
    out = io.StringIO()
    out.write("# Inventory Health Audit\n\n")
    out.write(f"Target days of supply: {report.target_days:g}\n\n")
    out.write("## Summary\n\n")
    out.write(f"- SKUs audited: {int(report.summary['sku_count'])}\n")
    out.write(f"- Total inventory value: {report.summary['total_value']:.2f}\n")
    out.write(f"- Excess value beyond target: {report.summary['excess_value']:.2f}\n")
    out.write(f"- Dead stock value: {report.summary['dead_value']:.2f}\n")
    out.write(f"- Dead stock SKUs: {int(report.summary['dead_sku_count'])}\n")
    out.write(f"- Understock SKUs: {int(report.summary['understock_sku_count'])}\n\n")
    out.write("## SKUs\n\n")
    out.write(
        "| SKU | On hand | Days of supply | Value | ABC | Excess units | Excess value | Flags |\n"
    )
    out.write("| --- | ---: | ---: | ---: | :---: | ---: | ---: | --- |\n")
    for row in report.rows:
        dos = "no demand" if row.days_of_supply is None else f"{row.days_of_supply:.1f}"
        flags = ", ".join(row.flags) if row.flags else "ok"
        out.write(
            f"| {row.sku} | {row.on_hand:g} | {dos} | {row.inventory_value:.2f} "
            f"| {row.abc_class} | {row.excess_units:g} | {row.excess_value:.2f} | {flags} |\n"
        )
    out.write("\n## Findings\n\n")
    if report.findings:
        for finding in report.findings:
            out.write(f"- {finding}\n")
    else:
        out.write("- No problems found at this target.\n")
    return out.getvalue()
