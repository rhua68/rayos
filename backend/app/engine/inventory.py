"""Printing materials: reservations and shortage forecasting.

Every scheduled print job reserves its resin. A booking on day D is allowed only if the
resin on hand, minus everything reserved through day D, still covers it. Jobs after D that
would run short are reported as a shortage with a "reorder by" date.
"""
from __future__ import annotations

import math
from datetime import date, datetime, time, timedelta

from sqlalchemy import func, select

from ..models import Material, PrintJob
from .context import Ctx, business_days, is_open


def materials(ctx: Ctx, office_id: int | None = None) -> list[Material]:
    oid = office_id or ctx.office_id
    return list(ctx.session.scalars(select(Material).where(Material.office_id == oid).order_by(Material.id)))


def material_by_sku(ctx: Ctx, sku: str, office_id: int | None = None) -> Material | None:
    oid = office_id or ctx.office_id
    return ctx.session.scalar(select(Material).where(Material.office_id == oid, Material.sku == sku))


def reserved_ml(ctx: Ctx, material: Material, through: date) -> float:
    """Resin reserved by scheduled jobs from now through the end of `through`."""
    end = datetime.combine(through, time.max)
    total = ctx.session.scalar(
        select(func.coalesce(func.sum(PrintJob.material_ml), 0.0)).where(
            PrintJob.material_id == material.id, PrintJob.status == "scheduled", PrintJob.end <= end,
        )
    )
    return float(total or 0.0)


def available_ml(ctx: Ctx, material: Material, on: date) -> float:
    return material.on_hand_ml - reserved_ml(ctx, material, on)


def forecast(ctx: Ctx, material: Material, horizon: int = 14) -> dict:
    """Day-by-day balance if nothing is reordered."""
    days = business_days(ctx.today, horizon)
    jobs = list(ctx.session.scalars(
        select(PrintJob).where(PrintJob.material_id == material.id, PrintJob.status == "scheduled")
    ))
    by_day: dict[date, float] = {}
    for j in jobs:
        by_day[j.start.date()] = by_day.get(j.start.date(), 0.0) + j.material_ml

    balance = material.on_hand_ml
    rows, shortage_on, below_reorder_on = [], None, None
    for d in days:
        use = by_day.get(d, 0.0)
        balance -= use
        rows.append({"date": d.isoformat(), "use_ml": round(use, 1), "end_ml": round(balance, 1)})
        if shortage_on is None and balance < 0:
            shortage_on = d
        if below_reorder_on is None and balance < material.reorder_point_ml:
            below_reorder_on = d

    demand = sum(by_day.get(d, 0.0) for d in days)
    reorder_by = None
    if shortage_on is not None:
        reorder_by = max(shortage_on - timedelta(days=material.lead_days), ctx.today)
    elif below_reorder_on is not None:
        reorder_by = max(below_reorder_on - timedelta(days=material.lead_days), ctx.today)
    while reorder_by is not None and reorder_by > ctx.today and not is_open(reorder_by):
        reorder_by -= timedelta(days=1)  # place orders on a day the office is open
    need = demand + material.reorder_point_ml - material.on_hand_ml
    bottles = max(math.ceil(need / material.bottle_ml), 0)

    if shortage_on is not None:
        status = "shortage"
    elif below_reorder_on is not None:
        status = "reorder"
    else:
        status = "ok"
    return {
        "material_id": material.id, "sku": material.sku, "name": material.name,
        "on_hand_ml": material.on_hand_ml, "reorder_point_ml": material.reorder_point_ml,
        "auto_order": material.auto_order,
        "reserved_14d_ml": round(demand, 1), "status": status,
        "shortage_on": shortage_on.isoformat() if shortage_on else None,
        "reorder_by": reorder_by.isoformat() if reorder_by else None,
        "suggested_bottles": bottles, "bottle_ml": material.bottle_ml, "bottle_price": material.bottle_price,
        "days": rows,
    }


def auto_reorder(ctx: Ctx) -> list[str]:
    """Order from SprintRay for every auto-order resin whose forecast drops below its reorder point.
    Does not commit; the caller does."""
    ordered = []
    for m in materials(ctx):
        if not m.auto_order:
            continue
        bottles = forecast(ctx, m)["suggested_bottles"]
        if bottles > 0:
            # shortcut: demo orders arrive instantly; a real order lands after lead_days, track it as incoming stock then.
            m.on_hand_ml += bottles * m.bottle_ml
            ordered.append(f"Auto-ordered {bottles} {'bottle' if bottles == 1 else 'bottles'} of {m.name.lower()} from SprintRay.")
    return ordered
