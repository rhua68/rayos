from datetime import date, datetime, timedelta

import pytest

from app.engine.booking import BookingError, book
from app.engine.context import business_days, holidays, overlaps
from app.engine.feasibility import search_day
from app.engine.huddle import build_huddle
from app.engine.insurance import estimate
from app.engine.inventory import available_ml, forecast, material_by_sku
from app.models import InsurancePlan, Material, Patient, PrintJob, Procedure, TreatmentItem


def maria_crown(ctx) -> TreatmentItem:
    return next(i for i in ctx.pms.treatment_items(status="proposed")
                if i.patient.name == "Maria Lopez" and i.procedure_code == "D2740")


# ------------------------------------------------------------------ insurance
def test_estimate_major_after_deductible():
    plan = InsurancePlan(name="T", annual_max=1500, deductible=50, preventive_pct=1, basic_pct=0.8, major_pct=0.5)
    p = Patient(first_name="A", last_name="B", benefits_used=0, deductible_met=False)
    p.insurance_plan = plan
    proc = Procedure(code="D2740", name="Crown", category="major", fee=1250, chair_minutes=90)
    e = estimate(p, proc, date(2026, 12, 18))
    assert e["insurance_pays"] == pytest.approx((1250 - 50) * 0.5)
    assert e["patient_pays"] == pytest.approx(1250 - 600)


def test_estimate_capped_by_remaining_benefits():
    plan = InsurancePlan(name="T", annual_max=1500, deductible=50, preventive_pct=1, basic_pct=0.8, major_pct=0.5)
    p = Patient(first_name="A", last_name="B", benefits_used=1400, deductible_met=True)
    p.insurance_plan = plan
    proc = Procedure(code="D2740", name="Crown", category="major", fee=1250, chair_minutes=90)
    assert estimate(p, proc, date(2026, 12, 18))["insurance_pays"] == 100


def test_uninsured_pays_full_fee():
    p = Patient(first_name="A", last_name="B")
    proc = Procedure(code="D9944", name="Guard", category="major", fee=550, chair_minutes=75)
    assert estimate(p, proc, date(2026, 12, 18))["patient_pays"] == 550


# ------------------------------------------------------------------ calendar
def test_business_days_skip_weekends_and_holidays():
    days = business_days(date(2026, 12, 18), 10)
    assert date(2026, 12, 25) not in days and date(2027, 1, 1) not in days
    assert all(d.weekday() < 5 for d in days[1:])
    assert date(2026, 11, 26) in holidays(2026)  # Thanksgiving 2026


# ------------------------------------------------------------------ feasibility
def test_slot_respects_every_resource(ctx):
    item = maria_crown(ctx)
    r = search_day(ctx, item, ctx.today)
    slot = r.slot
    assert slot is not None
    appts = ctx.pms.appointments_between(slot.start, slot.end)
    assert not any(a.provider_id == slot.provider_id for a in appts), "dentist double-booked"
    assert not any(a.operatory_id == slot.operatory_id for a in appts), "chair double-booked"
    assert not any(a.patient_id == item.patient_id for a in appts), "patient double-booked"
    jobs = ctx.session.query(PrintJob).filter_by(printer_id=slot.printer_id, status="scheduled").all()
    assert not any(overlaps(slot.print_start, slot.print_end, j.start, j.end) for j in jobs), "printer double-booked"
    proc = item.procedure
    assert slot.ready_at <= slot.end - timedelta(minutes=proc.seat_minutes), "print not ready before seating"


def test_no_slot_when_resin_runs_out(ctx):
    item = maria_crown(ctx)
    mat = material_by_sku(ctx, "SR-CERAMIC")
    mat.on_hand_ml = 0
    ctx.session.flush()
    r = search_day(ctx, item, ctx.today)
    assert r.slot is None
    assert any("resin" in reason for reason in r.reasons)


def test_huddle_never_double_books(ctx):
    h = build_huddle(ctx)
    chosen = [m["same_day"] for m in h["matches"] if m["same_day"]]
    assert chosen, "demo should have same-day matches"
    for i, a in enumerate(chosen):
        for b in chosen[i + 1:]:
            sa, ea = datetime.fromisoformat(a["start"]), datetime.fromisoformat(a["end"])
            sb, eb = datetime.fromisoformat(b["start"]), datetime.fromisoformat(b["end"])
            if overlaps(sa, ea, sb, eb):
                assert a["provider_id"] != b["provider_id"] and a["operatory_id"] != b["operatory_id"]
            if a["printer_id"] == b["printer_id"]:
                assert not overlaps(datetime.fromisoformat(a["print_start"]), datetime.fromisoformat(a["print_end"]),
                                    datetime.fromisoformat(b["print_start"]), datetime.fromisoformat(b["print_end"]))


def test_maria_is_offered_same_day(ctx):
    h = build_huddle(ctx)
    m = next(m for m in h["matches"] if m["patient"]["name"] == "Maria Lopez")
    assert m["same_day"] is not None
    assert datetime.fromisoformat(m["same_day"]["start"]) >= datetime.fromisoformat(m["visit"]["end"])


# ------------------------------------------------------------------ booking and inventory
def test_booking_reserves_resin_and_schedules(ctx):
    item = maria_crown(ctx)
    mat = material_by_sku(ctx, "SR-CERAMIC")
    before = available_ml(ctx, mat, ctx.today)
    slot = search_day(ctx, item, ctx.today).slot
    result = book(ctx, item.id, slot.start)
    assert result["outcome"] == "booked_today"
    assert ctx.session.get(TreatmentItem, item.id).status == "scheduled"
    assert available_ml(ctx, mat, ctx.today) == pytest.approx(before - item.procedure.material_ml)


def test_booking_same_slot_twice_fails(ctx):
    item = maria_crown(ctx)
    slot = search_day(ctx, item, ctx.today).slot
    book(ctx, item.id, slot.start)
    with pytest.raises(BookingError):
        book(ctx, item.id, slot.start)


def test_forecast_flags_shortage(ctx):
    mat = material_by_sku(ctx, "SR-GUARD")
    mat.on_hand_ml = 20
    ctx.session.flush()
    f = forecast(ctx, mat)
    assert f["status"] == "shortage" and f["reorder_by"] is not None and f["suggested_bottles"] >= 1


def test_auto_order_tops_up_when_a_booking_drops_resin_below_reorder_point(ctx):
    item = maria_crown(ctx)
    slot = search_day(ctx, item, ctx.today).slot
    mat = ctx.session.get(Material, slot.material_id)
    mat.auto_order = True
    low = min(d["end_ml"] for d in forecast(ctx, mat)["days"])
    mat.reorder_point_ml = low - slot.material_ml / 2  # fine before booking, only this booking crosses it
    assert forecast(ctx, mat)["status"] == "ok"
    before = mat.on_hand_ml
    result = book(ctx, item.id, slot.start)
    assert result["auto_ordered"] and mat.on_hand_ml > before
    assert forecast(ctx, mat)["status"] == "ok"
