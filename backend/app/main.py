"""ReadyChair API. Run:  uvicorn app.main:app --reload --port 8810"""
from __future__ import annotations

from datetime import date, datetime, time
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import clock
from .ai.script import write_script
from .db import Base, engine, get_session
from .engine.booking import BookingError, book, decline
from .engine.context import Ctx, business_days, day_bounds
from .engine.huddle import build_huddle, evaluate, todays_visit
from .engine.insurance import estimate
from .engine.inventory import auto_reorder, forecast, materials
from .engine.metrics import fleet, practice_dashboard
from .models import Appointment, Material, Office, PrintJob, Printer, TreatmentItem
from .pms.mock import MockPMS
from .seed import build

app = FastAPI(title="ReadyChair", version="0.1.0")


@app.on_event("startup")
def _ensure_db() -> None:
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        if s.scalar(select(Office).limit(1)) is None:
            build()


def get_ctx(s: Session = Depends(get_session)) -> Ctx:
    office = s.scalar(select(Office).where(Office.is_demo.is_(True)))
    if office is not None and office.seeded_on != clock.today():
        s.close()  # release SQLite before the rebuild drops the tables
        build()  # demo data is relative to the day it was built; a new day needs a new "today"
        office = s.scalar(select(Office).where(Office.is_demo.is_(True)))
    if office is None:
        raise HTTPException(503, "No demo office. POST /api/reset to build the demo data.")
    return Ctx(s, MockPMS(s, office.id), clock.now())


# ---------------------------------------------------------------- huddle and offers
@app.get("/api/huddle")
def huddle(ctx: Ctx = Depends(get_ctx)):
    office = ctx.session.get(Office, ctx.office_id)
    return {**build_huddle(ctx), "office": {"name": office.name, "city": office.city}}


def _offer(ctx: Ctx, item_id: int) -> dict:
    """The offer for one treatment. If it is on today's huddle list, use the huddle's plan,
    so the panel never offers a time the huddle set aside for another patient."""
    item = ctx.pms.treatment_item(item_id)
    if item is None:
        raise HTTPException(404, "Treatment not found")
    for m in build_huddle(ctx)["matches"]:
        if m["treatment_item_id"] == item_id and m["offer_outcome"] is None:
            return m
    return evaluate(ctx, item, todays_visit(ctx, item.patient_id))


@app.get("/api/treatment/{item_id}/options")
def options(item_id: int, ctx: Ctx = Depends(get_ctx)):
    return _offer(ctx, item_id)


@app.post("/api/treatment/{item_id}/script")
def script(item_id: int, ctx: Ctx = Depends(get_ctx)):
    return write_script(_offer(ctx, item_id))


class BookIn(BaseModel):
    start: datetime


@app.post("/api/treatment/{item_id}/book")
def book_item(item_id: int, body: BookIn, ctx: Ctx = Depends(get_ctx)):
    try:
        return book(ctx, item_id, body.start)
    except BookingError as e:
        raise HTTPException(409, {"message": str(e), "reasons": e.reasons})


@app.post("/api/treatment/{item_id}/decline")
def decline_item(item_id: int, ctx: Ctx = Depends(get_ctx)):
    try:
        return decline(ctx, item_id)
    except BookingError as e:
        raise HTTPException(404, str(e))


# ---------------------------------------------------------------- mock PMS screens
@app.get("/api/schedule")
def schedule(day: date | None = None, ctx: Ctx = Depends(get_ctx)):
    d = day or ctx.today
    start, end = day_bounds(d)
    appts = ctx.pms.appointments_between(start, end)
    jobs = ctx.session.scalars(
        select(PrintJob).where(PrintJob.office_id == ctx.office_id, PrintJob.start >= start,
                               PrintJob.start < datetime.combine(d, time.max)).order_by(PrintJob.start)
    )
    printers = ctx.session.scalars(select(Printer).where(Printer.office_id == ctx.office_id))
    return {
        "date": d.isoformat(),
        "days": [x.isoformat() for x in business_days(ctx.today, 14)],
        "operatories": [{"id": o.id, "name": o.name} for o in ctx.pms.operatories()],
        "printers": [{"id": p.id, "name": p.name, "model": p.model} for p in printers],
        "appointments": [{
            "id": a.id, "start": a.start.isoformat(), "end": a.end.isoformat(), "kind": a.kind,
            "patient": a.patient.name, "patient_id": a.patient_id, "provider": a.provider.name,
            "provider_role": a.provider.role, "operatory_id": a.operatory_id,
            "booked_by_readychair": a.booked_by_readychair,
        } for a in appts],
        "print_jobs": [{
            "id": j.id, "printer_id": j.printer_id, "start": j.start.isoformat(), "end": j.end.isoformat(),
            "label": j.label, "material": j.material.name, "ml": j.material_ml, "status": j.status,
        } for j in jobs],
    }


@app.get("/api/patients")
def patients(q: str = "", ctx: Ctx = Depends(get_ctx)):
    rows = []
    proposed = {}
    for i in ctx.pms.treatment_items(status="proposed"):
        proposed.setdefault(i.patient_id, []).append(i)
    for p in ctx.pms.patients(q):
        items = proposed.get(p.id, [])
        rows.append({
            "id": p.id, "name": p.name, "phone": p.phone,
            "plan": p.insurance_plan.name if p.insurance_plan else "No insurance",
            "unscheduled_value": sum(i.procedure.fee for i in items),
            "printable_unscheduled": sum(1 for i in items if i.procedure.printable),
        })
    return rows


@app.get("/api/patients/{patient_id}")
def patient(patient_id: int, ctx: Ctx = Depends(get_ctx)):
    p = ctx.pms.patient(patient_id)
    if p is None:
        raise HTTPException(404, "Patient not found")
    items = ctx.pms.treatment_items(patient_id=p.id)
    appts = ctx.session.scalars(select(Appointment).where(Appointment.patient_id == p.id).order_by(Appointment.start))
    plan = p.insurance_plan
    return {
        "id": p.id, "name": p.name, "phone": p.phone, "birth_date": p.birth_date.isoformat(), "alerts": p.alerts,
        "insurance": ({"plan": plan.name, "annual_max": plan.annual_max, "used": p.benefits_used,
                       "remaining": max(plan.annual_max - p.benefits_used, 0), "deductible_met": p.deductible_met}
                      if plan else None),
        "visit_today": bool(todays_visit(ctx, p.id)),
        "treatment": [{
            "id": i.id, "code": i.procedure_code, "name": i.procedure.name, "tooth": i.tooth, "status": i.status,
            "diagnosed_on": i.diagnosed_on.isoformat(), "fee": i.procedure.fee, "printable": i.procedure.printable,
            "note": i.note, "estimate": estimate(p, i.procedure, ctx.today),
        } for i in items],
        "appointments": [{"start": a.start.isoformat(), "end": a.end.isoformat(), "kind": a.kind,
                          "provider": a.provider.name} for a in appts],
    }


# ---------------------------------------------------------------- inventory and dashboards
@app.get("/api/inventory")
def inventory(ctx: Ctx = Depends(get_ctx)):
    return [forecast(ctx, m) for m in materials(ctx)]


@app.post("/api/inventory/{material_id}/order")
def order(material_id: int, bottles: int = 1, ctx: Ctx = Depends(get_ctx)):
    """Demo only: an order from SprintRay arrives instantly."""
    m = ctx.session.get(Material, material_id)
    if m is None or m.office_id != ctx.office_id:
        raise HTTPException(404, "Material not found")
    m.on_hand_ml += bottles * m.bottle_ml
    ctx.session.commit()
    return forecast(ctx, m)


class MaterialIn(BaseModel):
    auto_order: bool | None = None
    reorder_point_ml: float | None = Field(None, ge=0, le=100_000)


@app.patch("/api/inventory/{material_id}")
def update_material(material_id: int, body: MaterialIn, ctx: Ctx = Depends(get_ctx)):
    """Turn auto-order on or off, or change the stock level that triggers it."""
    m = ctx.session.get(Material, material_id)
    if m is None or m.office_id != ctx.office_id:
        raise HTTPException(404, "Material not found")
    if body.auto_order is not None:
        m.auto_order = body.auto_order
    if body.reorder_point_ml is not None:
        m.reorder_point_ml = body.reorder_point_ml
    ordered = auto_reorder(ctx)  # already below the line: order now
    ctx.session.commit()
    return {"auto_ordered": ordered}


@app.get("/api/dashboard")
def dashboard(ctx: Ctx = Depends(get_ctx)):
    return practice_dashboard(ctx, build_huddle(ctx))


@app.get("/api/fleet")
def fleet_view(ctx: Ctx = Depends(get_ctx)):
    return fleet(ctx)


@app.post("/api/reset")
def reset():
    build()
    return {"ok": True}


@app.get("/api/health")
def health():
    return {"ok": True, "now": clock.now().isoformat()}


# ---------------------------------------------------------------- the web app
DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{path:path}")
    def spa(path: str):
        f = DIST / path
        return FileResponse(f if path and f.is_file() else DIST / "index.html")
