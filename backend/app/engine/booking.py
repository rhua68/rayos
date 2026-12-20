"""Turning an offer into a booking. Nothing is booked without a staff member confirming."""
from __future__ import annotations

from datetime import datetime

from ..models import Offer, PrintJob
from .context import Ctx
from .feasibility import search_day
from .inventory import auto_reorder


class BookingError(Exception):
    def __init__(self, message: str, reasons: list[str] | None = None):
        super().__init__(message)
        self.reasons = reasons or []


def book(ctx: Ctx, item_id: int, start: datetime) -> dict:
    item = ctx.pms.treatment_item(item_id)
    if item is None:
        raise BookingError("Treatment not found")
    if item.status != "proposed":
        raise BookingError(f"This treatment is already {item.status}")

    # Check the exact slot again: the schedule may have changed since the offer was shown.
    r = search_day(ctx, item, start.date(), earliest=start, latest_start=start)
    if r.slot is None or r.slot.start != start:
        raise BookingError("That time is no longer available", [x for x, _ in r.reasons.most_common(3)])
    slot = r.slot

    appt = ctx.pms.book_appointment(
        patient_id=item.patient_id, provider_id=slot.provider_id, operatory_id=slot.operatory_id,
        start=slot.start, end=slot.end, kind=item.procedure.name, treatment_item_id=item.id,
    )
    job = None
    if item.procedure.printable:
        job = PrintJob(
            office_id=ctx.office_id, printer_id=slot.printer_id, material_id=slot.material_id,
            treatment_item_id=item.id, start=slot.print_start, end=slot.print_end,
            material_ml=slot.material_ml, label=f"{item.procedure.name.split(' (')[0]} #{item.tooth or ''}".strip(" #"),
        )
        ctx.session.add(job)
    ctx.pms.set_treatment_status(item.id, "scheduled")
    outcome = "booked_today" if slot.start.date() == ctx.today else "booked_later"
    ctx.session.add(Offer(treatment_item_id=item.id, created_at=ctx.now, outcome=outcome,
                          appointment_id=appt.id, value=item.procedure.fee))
    ctx.session.flush()  # the session doesn't autoflush; the forecast must see this print job
    ordered = auto_reorder(ctx)
    ctx.session.commit()
    return {"outcome": outcome, "appointment_id": appt.id, "slot": slot.as_dict(), "auto_ordered": ordered}


def decline(ctx: Ctx, item_id: int) -> dict:
    item = ctx.pms.treatment_item(item_id)
    if item is None:
        raise BookingError("Treatment not found")
    ctx.session.add(Offer(treatment_item_id=item.id, created_at=ctx.now, outcome="declined", value=0))
    ctx.session.commit()
    return {"outcome": "declined"}
