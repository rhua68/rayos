"""The morning huddle list.

For every patient already on today's schedule, find diagnosed treatment that was never
scheduled and that this office can print. Try to fit it in today, right after their visit.
If today won't work, line up the next three dates when everything is ready.

Matches are planned in order of value, and each chosen slot is held, so two matches are
never given the same dentist, chair, printer time or resin.
"""
from __future__ import annotations

from datetime import timedelta

from sqlalchemy import select

from ..models import Appointment, Offer, TreatmentItem
from .context import Ctx, day_bounds
from .feasibility import Holds, next_slots, search_day
from .insurance import estimate

SAME_DAY_WINDOW = timedelta(hours=3)  # how long after their visit we'd ask a patient to stay or come back


def _tags(ctx: Ctx, item: TreatmentItem, est: dict) -> tuple[list[dict], int]:
    tags = []
    if est["plan"] and ctx.today.month == 12 and est["insurance_pays"] > 0:
        tags.append({"kind": "benefits", "text": f"${est['benefits_remaining']:,.0f} in benefits expire Dec 31"})
    waiting = (ctx.today - item.diagnosed_on).days
    if waiting >= 90:
        tags.append({"kind": "waiting", "text": f"Diagnosed {waiting} days ago"})
    if item.patient.alerts:
        tags.append({"kind": "alert", "text": item.patient.alerts})
    return tags, waiting


def score(item: TreatmentItem, tags: list[dict], waiting: int) -> float:
    bonus = 300 if any(t["kind"] == "benefits" for t in tags) else 0
    return item.procedure.fee + bonus + min(waiting, 365) * 0.5


def _card(ctx: Ctx, item: TreatmentItem, visit: Appointment | None) -> dict:
    est = estimate(item.patient, item.procedure, ctx.today)
    tags, waiting = _tags(ctx, item, est)
    p = item.patient
    return {
        "treatment_item_id": item.id,
        "status": item.status,
        "patient": {"id": p.id, "name": p.name, "phone": p.phone, "alerts": p.alerts},
        "visit": ({"start": visit.start.isoformat(), "end": visit.end.isoformat(), "kind": visit.kind,
                   "provider": visit.provider.name} if visit else None),
        "procedure": {"code": item.procedure.code, "name": item.procedure.name, "tooth": item.tooth,
                      "fee": item.procedure.fee, "chair_minutes": item.procedure.chair_minutes,
                      "printable": item.procedure.printable},
        "diagnosed_on": item.diagnosed_on.isoformat(),
        "days_waiting": waiting,
        "note": item.note,
        "estimate": est,
        "tags": tags,
        "same_day": None, "why_not_today": [], "later_slots": [], "why_no_later": [],
        "score": round(score(item, tags, waiting), 1),
    }


def evaluate(ctx: Ctx, item: TreatmentItem, visit: Appointment | None, holds: Holds | None = None) -> dict:
    """Everything the front desk needs to offer one treatment: price, today's slot or the next dates."""
    card = _card(ctx, item, visit)
    same_day = None
    if visit is not None:
        r = search_day(ctx, item, ctx.today, earliest=visit.end, latest_start=visit.end + SAME_DAY_WINDOW, holds=holds)
        same_day = r.slot
        card["why_not_today"] = [x for x, _ in r.reasons.most_common(2)] if not r.slot else []
    later = []
    if same_day is None:
        later, later_reasons = next_slots(ctx, item, count=3, holds=holds)
        card["why_no_later"] = [x for x, _ in later_reasons.most_common(1)] if not later else []
    if holds is not None:
        if same_day:
            holds.add(same_day)
        elif later:
            holds.add(later[0])
    card["same_day"] = same_day.as_dict() if same_day else None
    card["later_slots"] = [s.as_dict() for s in later]
    return card


def todays_visit(ctx: Ctx, patient_id: int) -> Appointment | None:
    start, end = day_bounds(ctx.today)
    visits = [a for a in ctx.pms.appointments_between(start, end)
              if a.patient_id == patient_id and not a.booked_by_readychair and a.end > ctx.now]
    return visits[0] if visits else None


def build_huddle(ctx: Ctx) -> dict:
    start, end = day_bounds(ctx.today)
    visits = [a for a in ctx.pms.appointments_between(start, end) if not a.booked_by_readychair]
    first_visit: dict[int, Appointment] = {}
    for a in visits:
        first_visit.setdefault(a.patient_id, a)

    # Offers handled today (booked or declined) stay on the list, showing what happened.
    handled = {o.treatment_item_id: o for o in ctx.session.scalars(select(Offer))
               if o.created_at.date() == ctx.today}

    candidates = []
    for pid, visit in first_visit.items():
        if visit.end <= ctx.now:
            continue  # already gone for the day
        for item in ctx.pms.treatment_items(patient_id=pid):
            if not item.procedure.printable:
                continue
            if item.status != "proposed" and item.id not in handled:
                continue
            est = estimate(item.patient, item.procedure, ctx.today)
            tags, waiting = _tags(ctx, item, est)
            candidates.append((score(item, tags, waiting), item, visit))
    candidates.sort(key=lambda c: -c[0])

    holds = Holds()
    matches = []
    for _, item, visit in candidates:
        offer = handled.get(item.id)
        if offer is None:
            m = evaluate(ctx, item, visit, holds)
        else:
            m = _card(ctx, item, visit)
            appt = ctx.session.get(Appointment, offer.appointment_id) if offer.appointment_id else None
            if appt:
                m["booked"] = {"start": appt.start.isoformat(), "end": appt.end.isoformat(),
                               "provider": appt.provider.name, "operatory": appt.operatory.name}
        m["offer_outcome"] = offer.outcome if offer else None
        matches.append(m)

    order = {None: 0, "booked_today": 1, "booked_later": 2, "declined": 3}
    matches.sort(key=lambda m: (order[m["offer_outcome"]], m["same_day"] is None, -m["score"]))
    open_matches = [m for m in matches if m["offer_outcome"] is None]
    same_day = [m for m in open_matches if m["same_day"]]
    booked = [m for m in matches if m["offer_outcome"] in ("booked_today", "booked_later")]
    return {
        "date": ctx.today.isoformat(),
        "generated_at": ctx.now.isoformat(),
        "summary": {
            "patients_today": len(first_visit),
            "matches": len(open_matches),
            "same_day": len(same_day),
            "same_day_value": sum(m["procedure"]["fee"] for m in same_day),
            "total_value": sum(m["procedure"]["fee"] for m in open_matches),
            "booked": len(booked),
            "booked_value": sum(m["procedure"]["fee"] for m in booked),
        },
        "matches": matches,
    }
