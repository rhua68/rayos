"""Numbers for the practice dashboard and the SprintRay fleet view."""
from __future__ import annotations

from datetime import datetime, time

from sqlalchemy import select

from ..models import Offer, Office, PrintJob, Printer, TreatmentItem
from .context import DAY_MINUTES, Ctx, business_days
from .inventory import forecast, materials


def printer_utilization(ctx: Ctx, office_id: int, days: list) -> dict:
    printers = list(ctx.session.scalars(select(Printer).where(Printer.office_id == office_id)))
    if not printers:
        return {"printers": 0, "pct": 0.0, "per_printer": []}
    start = datetime.combine(days[0], time.min)
    end = datetime.combine(days[-1], time.max)
    jobs = list(ctx.session.scalars(
        select(PrintJob).where(PrintJob.office_id == office_id, PrintJob.status == "scheduled",
                               PrintJob.start >= start, PrintJob.start <= end)
    ))
    capacity = DAY_MINUTES * len(days)
    per = []
    for p in printers:
        used = sum((j.end - j.start).total_seconds() / 60 for j in jobs if j.printer_id == p.id)
        per.append({"id": p.id, "name": p.name, "model": p.model, "pct": round(min(used / capacity, 1) * 100, 1)})
    total = sum(x["pct"] for x in per) / len(per)
    return {"printers": len(printers), "pct": round(total, 1), "per_printer": per}


def practice_dashboard(ctx: Ctx, huddle: dict | None = None) -> dict:
    items = ctx.pms.treatment_items(status="proposed")
    backlog = sum(i.procedure.fee for i in items)
    printable = [i for i in items if i.procedure.printable]
    by_proc: dict[str, dict] = {}
    for i in printable:
        row = by_proc.setdefault(i.procedure.code, {"code": i.procedure.code, "name": i.procedure.name, "count": 0, "value": 0.0})
        row["count"] += 1
        row["value"] += i.procedure.fee

    offers = list(ctx.session.scalars(select(Offer).join(TreatmentItem).order_by(Offer.created_at.desc())))
    booked = [o for o in offers if o.outcome in ("booked_today", "booked_later")]
    asked = len(offers)
    return {
        "backlog": {
            "unscheduled_items": len(items),
            "unscheduled_value": backlog,
            "printable_items": len(printable),
            "printable_value": sum(i.procedure.fee for i in printable),
            "by_procedure": sorted(by_proc.values(), key=lambda r: -r["value"]),
        },
        "today": huddle["summary"] if huddle else None,
        "recovered": {
            "booked_today_value": sum(o.value for o in booked if o.outcome == "booked_today"),
            "booked_later_value": sum(o.value for o in booked if o.outcome == "booked_later"),
            "offers": asked,
            "accepted": len(booked),
            "acceptance_pct": round(len(booked) / asked * 100, 1) if asked else None,
        },
        "printers_today": printer_utilization(ctx, ctx.office_id, [ctx.today]),
        "printers_14d": printer_utilization(ctx, ctx.office_id, business_days(ctx.today, 13)),
    }


def fleet(ctx: Ctx) -> dict:
    """What SprintRay sees across every connected office."""
    days = business_days(ctx.today, 13)
    offices = list(ctx.session.scalars(select(Office).order_by(Office.id)))
    rows = []
    demand: dict[str, dict] = {}
    for o in offices:
        util = printer_utilization(ctx, o.id, days)
        mats = [forecast(ctx, m) for m in materials(ctx, o.id)]
        for f in mats:
            d = demand.setdefault(f["sku"], {"sku": f["sku"], "name": f["name"], "demand_ml": 0.0,
                                             "bottle_ml": f["bottle_ml"], "bottle_price": f["bottle_price"],
                                             "offices_short": 0, "bottles_to_ship": 0})
            d["demand_ml"] += f["reserved_14d_ml"]
            d["bottles_to_ship"] += f["suggested_bottles"]
            if f["status"] == "shortage":
                d["offices_short"] += 1
        at_risk = [f for f in mats if f["status"] == "shortage"]
        rows.append({
            "office_id": o.id, "name": o.name, "city": o.city, "is_demo": o.is_demo,
            "printers": util["printers"], "utilization_pct": util["pct"],
            "stockouts": [{"sku": f["sku"], "name": f["name"], "on": f["shortage_on"], "reorder_by": f["reorder_by"]} for f in at_risk],
            "low_usage": util["pct"] < 10,
            "bottles_to_ship": sum(f["suggested_bottles"] for f in mats),
            "order_value": sum(f["suggested_bottles"] * f["bottle_price"] for f in mats),
        })
    for d in demand.values():
        d["demand_ml"] = round(d["demand_ml"], 1)
        d["order_value"] = d["bottles_to_ship"] * d["bottle_price"]
    util_values = [r["utilization_pct"] for r in rows if r["printers"]]
    return {
        "window": {"from": days[0].isoformat(), "to": days[-1].isoformat(), "business_days": len(days)},
        "summary": {
            "offices": len(rows),
            "printers": sum(r["printers"] for r in rows),
            "avg_utilization_pct": round(sum(util_values) / len(util_values), 1) if util_values else 0,
            "offices_at_risk": sum(1 for r in rows if r["stockouts"]),
            "low_usage_offices": sum(1 for r in rows if r["low_usage"]),
            "resin_order_value": sum(r["order_value"] for r in rows),
        },
        "demand": sorted(demand.values(), key=lambda d: -d["demand_ml"]),
        "offices": sorted(rows, key=lambda r: (not r["stockouts"], r["utilization_pct"])),
    }
