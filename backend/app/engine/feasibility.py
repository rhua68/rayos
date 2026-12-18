"""Can this treatment be done at this time? The core of ReadyChair.

A slot works only when all of these are true at once:
  * a dentist is free for the whole appointment (the diagnosing dentist is tried first)
  * a chair (operatory) is free for the whole appointment
  * the patient has no other appointment then
  * a printer that runs the right resin is free for the print step
  * the print, wash and cure finish before the restoration is seated
  * enough resin is on hand after everything already reserved

These are plain rules, not AI, so every suggestion can be checked and explained.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from sqlalchemy import select

from ..models import Appointment, PrintJob, Printer, Procedure, Provider, TreatmentItem
from .context import GRID, Ctx, business_days, ceil_to_grid, day_bounds, overlaps
from .inventory import available_ml, material_by_sku


@dataclass
class Holds:
    """Tentative bookings that are not in the database yet (used to plan the huddle list
    without double-booking the same dentist, chair, printer or resin)."""
    busy: list[tuple[str, int, datetime, datetime]] = field(default_factory=list)
    resin: Counter = field(default_factory=Counter)  # (material_id, date) -> ml

    def add(self, slot: "Slot") -> None:
        self.busy.append(("provider", slot.provider_id, slot.start, slot.end))
        self.busy.append(("operatory", slot.operatory_id, slot.start, slot.end))
        self.busy.append(("patient", slot.patient_id, slot.start, slot.end))
        if slot.printer_id:
            self.busy.append(("printer", slot.printer_id, slot.print_start, slot.print_end))
            self.resin[(slot.material_id, slot.start.date())] += slot.material_ml


@dataclass
class Slot:
    treatment_item_id: int
    patient_id: int
    start: datetime
    end: datetime
    provider_id: int
    provider_name: str
    operatory_id: int
    operatory_name: str
    printer_id: int | None = None
    printer_name: str | None = None
    print_start: datetime | None = None
    print_end: datetime | None = None
    ready_at: datetime | None = None  # print + wash + cure done
    material_id: int | None = None
    material_name: str | None = None
    material_ml: float = 0.0
    resin_left_after_ml: float | None = None

    def as_dict(self) -> dict:
        iso = lambda t: t.isoformat() if t else None
        return {
            "treatment_item_id": self.treatment_item_id, "patient_id": self.patient_id,
            "start": iso(self.start), "end": iso(self.end),
            "provider_id": self.provider_id, "provider_name": self.provider_name,
            "operatory_id": self.operatory_id, "operatory_name": self.operatory_name,
            "printer_id": self.printer_id, "printer_name": self.printer_name,
            "print_start": iso(self.print_start), "print_end": iso(self.print_end), "ready_at": iso(self.ready_at),
            "material_id": self.material_id, "material_name": self.material_name, "material_ml": self.material_ml,
            "resin_left_after_ml": self.resin_left_after_ml,
        }


class DayBook:
    """Everything already booked on one day, indexed for quick conflict checks."""

    def __init__(self, ctx: Ctx, d: date, holds: Holds | None):
        start, end = day_bounds(d)
        self.d = d
        self.busy: dict[tuple[str, int], list[tuple[datetime, datetime]]] = defaultdict(list)
        for a in ctx.pms.appointments_between(start, end):
            self.busy[("provider", a.provider_id)].append((a.start, a.end))
            self.busy[("operatory", a.operatory_id)].append((a.start, a.end))
            self.busy[("patient", a.patient_id)].append((a.start, a.end))
        day_jobs = ctx.session.scalars(
            select(PrintJob).where(PrintJob.office_id == ctx.office_id, PrintJob.status == "scheduled",
                                   PrintJob.start < end + timedelta(hours=3), PrintJob.end > start)
        )
        for j in day_jobs:
            if j.printer_id:
                self.busy[("printer", j.printer_id)].append((j.start, j.end))
        if holds:
            for kind, rid, s, e in holds.busy:
                if s.date() == d:
                    self.busy[(kind, rid)].append((s, e))

    def free(self, kind: str, rid: int, s: datetime, e: datetime) -> bool:
        return not any(overlaps(s, e, bs, be) for bs, be in self.busy.get((kind, rid), []))


@dataclass
class SearchResult:
    slot: Slot | None
    reasons: Counter  # why candidate times failed, most common first


def _dentists_in_order(ctx: Ctx, item: TreatmentItem) -> list[Provider]:
    dentists = [p for p in ctx.pms.providers() if p.role == "dentist"]
    return sorted(dentists, key=lambda p: p.id != item.provider_id)


def search_day(ctx: Ctx, item: TreatmentItem, d: date, earliest: datetime | None = None,
               latest_start: datetime | None = None, holds: Holds | None = None) -> SearchResult:
    """Earliest workable slot on day d, or the reasons nothing worked."""
    proc: Procedure = item.procedure
    open_t, close_t = day_bounds(d)
    t = ceil_to_grid(max(earliest or open_t, open_t, ctx.now))
    last = min(latest_start or close_t, close_t - timedelta(minutes=proc.chair_minutes))
    book = DayBook(ctx, d, holds)
    reasons: Counter = Counter()

    material = material_by_sku(ctx, proc.material_sku) if proc.printable else None
    printers: list[Printer] = []
    resin_free = None
    if proc.printable:
        printers = [p for p in ctx.session.scalars(select(Printer).where(Printer.office_id == ctx.office_id))
                    if p.runs(proc.material_sku)]
        if material is None or not printers:
            reasons["This office has no printer or resin for it"] += 1
            return SearchResult(None, reasons)
        held = sum(v for (mid, hd), v in holds.resin.items() if mid == material.id and hd <= d) if holds else 0.0
        resin_free = available_ml(ctx, material, d) - held
        if resin_free < proc.material_ml:
            reasons[f"Not enough {material.name.lower()} after reserved jobs"] += 1
            return SearchResult(None, reasons)

    dentists = _dentists_in_order(ctx, item)
    ops = ctx.pms.operatories()
    while t <= last:
        end = t + timedelta(minutes=proc.chair_minutes)
        if not book.free("patient", item.patient_id, t, end):
            reasons["Patient is in another appointment"] += 1
            t += GRID
            continue
        dentist = next((p for p in dentists if book.free("provider", p.id, t, end)), None)
        if dentist is None:
            reasons["No dentist free long enough"] += 1
            t += GRID
            continue
        op = next((o for o in ops if book.free("operatory", o.id, t, end)), None)
        if op is None:
            reasons["No chair free long enough"] += 1
            t += GRID
            continue
        slot = Slot(item.id, item.patient_id, t, end, dentist.id, dentist.name, op.id, op.name)
        if proc.printable:
            ps = t + timedelta(minutes=proc.lead_minutes)
            pe = ps + timedelta(minutes=proc.print_minutes)
            ready = pe + timedelta(minutes=proc.post_minutes)
            if ready > end - timedelta(minutes=proc.seat_minutes):
                reasons["Print would not be ready in time"] += 1
                t += GRID
                continue
            printer = next((p for p in printers if book.free("printer", p.id, ps, pe)), None)
            if printer is None:
                reasons["Printer is busy then"] += 1
                t += GRID
                continue
            slot.printer_id, slot.printer_name = printer.id, printer.name
            slot.print_start, slot.print_end, slot.ready_at = ps, pe, ready
            slot.material_id, slot.material_name, slot.material_ml = material.id, material.name, proc.material_ml
            slot.resin_left_after_ml = round(resin_free - proc.material_ml, 1)
        return SearchResult(slot, reasons)
    if not reasons:
        reasons["No time left in the day"] += 1
    return SearchResult(None, reasons)


def next_slots(ctx: Ctx, item: TreatmentItem, count: int = 3, horizon: int = 14,
               holds: Holds | None = None, skip_today: bool = True) -> tuple[list[Slot], Counter]:
    """The earliest workable slot on each of the next few business days, plus why other days failed."""
    out, reasons = [], Counter()
    for d in business_days(ctx.today, horizon):
        if skip_today and d == ctx.today:
            continue
        r = search_day(ctx, item, d, holds=holds)
        if r.slot:
            out.append(r.slot)
            if len(out) >= count:
                break
        else:
            reasons.update(r.reasons)
    return out, reasons
