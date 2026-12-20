"""Builds the demo database: one fully populated practice plus a fleet of other offices.

Everything is fake and generated relative to today, so the demo always has a "today".
Run:  python -m app.seed
"""
from __future__ import annotations

import random
from datetime import date, datetime, time, timedelta

from .clock import today as clock_today
from .db import Base, SessionLocal, engine
from .engine.context import business_days, is_open
from .models import (
    Appointment, InsurancePlan, Material, Office, Operatory, Patient, PrintJob, Printer,
    Procedure, Provider, TreatmentItem,
)

FIRST = """Maria James Aiden Sofia Ethan Priya Noah Grace Lucas Hana Mateo Olivia Daniel Mei
Carlos Ava Jamal Chloe Ryan Isabella Kevin Leila Marcus Emma Andre Nora Diego Zoe Omar Lily
Tyler Fatima Brandon Rosa Victor Elena Samuel Aaliyah Kenji Harper Luis Camila Nathan Yuna
Isaac Jasmine Adrian Ruby Hector Naomi Gabriel Tessa Malik Ivy Owen Amara Felix Paige""".split()
LAST = """Lopez Nguyen Kim Patel Garcia Johnson Chen Williams Martinez Tanaka Brown Rodriguez Lee
Davis Hernandez Wilson Park Anderson Thomas Ramirez Moore Jackson Wong Martin Torres Clark
Lewis Walker Hall Young Allen Sanchez Wright Scott Green Baker Adams Rivera Campbell Mitchell
Roberts Carter Phillips Evans Turner Diaz Parker Cruz Edwards Collins Reyes Stewart Morris""".split()

# Teeth that can take a crown or veneer (universal numbering).
POSTERIOR = ["2", "3", "4", "5", "12", "13", "14", "15", "18", "19", "20", "21", "28", "29", "30", "31"]
ANTERIOR = ["6", "7", "8", "9", "10", "11"]

# Demo prices and times are illustrative, not SprintRay's or any office's real numbers.
PROCEDURES = [
    # code, name, category, fee, chair, printable, sku, ml, lead, print, post, seat
    ("D1110", "Adult cleaning (prophylaxis)", "preventive", 150, 60, False, None, 0, 0, 0, 0, 0),
    ("D0150", "Comprehensive exam", "preventive", 120, 30, False, None, 0, 0, 0, 0, 0),
    ("D2392", "Composite filling, 2 surfaces, posterior", "basic", 260, 45, False, None, 0, 0, 0, 0, 0),
    ("D4341", "Scaling and root planing, per quadrant", "basic", 300, 60, False, None, 0, 0, 0, 0, 0),
    ("D7140", "Extraction, erupted tooth", "basic", 250, 45, False, None, 0, 0, 0, 0, 0),
    ("D3330", "Root canal, molar", "major", 1400, 90, False, None, 0, 0, 0, 0, 0),
    ("D2740", "Crown, porcelain/ceramic (3D printed)", "major", 1250, 90, True, "SR-CERAMIC", 3, 30, 25, 15, 20),
    ("D2962", "Veneer, porcelain/ceramic (3D printed)", "major", 1100, 90, True, "SR-CERAMIC", 2, 30, 20, 15, 25),
    ("D9944", "Night guard, hard, full arch (3D printed)", "major", 550, 75, True, "SR-GUARD", 15, 10, 40, 15, 10),
    ("D8680", "Orthodontic retainer (3D printed)", "basic", 350, 65, True, "SR-RETAINER", 12, 10, 35, 10, 10),
]
PRINTABLE_CODES = [p[0] for p in PROCEDURES if p[5]]

MATERIALS = [
    # sku, name, bottle_ml, bottle_price, reorder_point, lead_days
    ("SR-CERAMIC", "Ceramic crown resin", 250, 599, 60, 3),
    ("SR-GUARD", "Night guard resin", 1000, 349, 150, 3),
    ("SR-RETAINER", "Retainer resin", 1000, 299, 150, 3),
    ("SR-MODEL", "Model resin", 1000, 149, 200, 2),
]
JOB_ML = {"SR-CERAMIC": 3, "SR-GUARD": 15, "SR-RETAINER": 12, "SR-MODEL": 40}
JOB_MIN = {"SR-CERAMIC": 25, "SR-GUARD": 40, "SR-RETAINER": 35, "SR-MODEL": 50}

FLEET = [
    ("Pasadena Family Dental", "Pasadena"), ("Harbor Smiles", "Long Beach"), ("Irvine Dental Studio", "Irvine"),
    ("Mission Valley Dentistry", "San Diego"), ("Sunset Dental Group", "West Hollywood"),
    ("Valley Smile Center", "Sherman Oaks"), ("Coastline Dental", "Huntington Beach"),
    ("Riverside Dental Care", "Riverside"), ("Bay Point Dentistry", "Oakland"),
    ("Desert Bloom Dental", "Palm Springs"), ("Inland Empire Smiles", "Ontario"),
]

OPEN, CLOSE = time(8, 0), time(17, 0)


def weekday_before(d: date) -> date:
    """Move a diagnosis date into the past and back to a day the office was open."""
    d = min(d, clock_today() - timedelta(days=1))
    while not is_open(d):
        d -= timedelta(days=1)
    return d


def at(d: date, hh: int, mm: int = 0) -> datetime:
    return datetime.combine(d, time(hh, mm))


def build(seed: int = 7) -> None:
    rng = random.Random(seed)
    today = clock_today()
    days = business_days(today, 14)

    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    s = SessionLocal()

    # ---------------------------------------------------------- reference data
    office = Office(name="Silver Lake Dental Co.", city="Los Angeles", is_demo=True, seeded_on=today)
    s.add(office)
    s.flush()

    procs = {}
    for code, name, cat, fee, chair, printable, sku, ml, lead, prt, post, seat in PROCEDURES:
        procs[code] = Procedure(
            code=code, name=name, category=cat, fee=fee, chair_minutes=chair, printable=printable,
            material_sku=sku, material_ml=ml, lead_minutes=lead, print_minutes=prt, post_minutes=post, seat_minutes=seat,
        )
    s.add_all(procs.values())

    plans = [
        InsurancePlan(name="Delta Dental PPO", annual_max=1500, deductible=50, preventive_pct=1, basic_pct=0.8, major_pct=0.5),
        InsurancePlan(name="Cigna Dental PPO", annual_max=1500, deductible=50, preventive_pct=1, basic_pct=0.8, major_pct=0.5),
        InsurancePlan(name="MetLife PDP Plus", annual_max=2000, deductible=75, preventive_pct=1, basic_pct=0.8, major_pct=0.5),
        InsurancePlan(name="Aetna Dental PPO", annual_max=1250, deductible=50, preventive_pct=1, basic_pct=0.7, major_pct=0.5),
    ]
    s.add_all(plans)

    patel = Provider(office_id=office.id, name="Dr. Anika Patel", role="dentist")
    chen = Provider(office_id=office.id, name="Dr. Marcus Chen", role="dentist")
    kim = Provider(office_id=office.id, name="Kim Tran, RDH", role="hygienist")
    jordan = Provider(office_id=office.id, name="Jordan Reyes, RDH", role="hygienist")
    s.add_all([patel, chen, kim, jordan])
    ops = [Operatory(office_id=office.id, name=f"Op {i}") for i in range(1, 5)]
    s.add_all(ops)
    s.flush()
    dentists = [patel, chen]

    # ---------------------------------------------------------- materials and printers (demo office)
    on_hand = {"SR-CERAMIC": 140, "SR-GUARD": 240, "SR-RETAINER": 620, "SR-MODEL": 720}
    mats = {}
    for sku, name, bottle, price, reorder, lead in MATERIALS:
        mats[sku] = Material(office_id=office.id, sku=sku, name=name, on_hand_ml=on_hand[sku],
                             reorder_point_ml=reorder, bottle_ml=bottle, bottle_price=price, lead_days=lead)
    s.add_all(mats.values())
    midas = Printer(office_id=office.id, name="Midas", model="Midas Digital Press", material_skus="SR-CERAMIC")
    pro2 = Printer(office_id=office.id, name="Pro 2", model="Pro 2", material_skus="SR-GUARD,SR-RETAINER,SR-MODEL")
    s.add_all([midas, pro2])
    s.flush()

    # ---------------------------------------------------------- patients
    patients: list[Patient] = []
    used = set()
    while len(patients) < 200:
        fn, ln = rng.choice(FIRST), rng.choice(LAST)
        if (fn, ln) in used:
            continue
        used.add((fn, ln))
        plan = rng.choice(plans + [None]) if rng.random() < 0.95 else None
        p = Patient(
            office_id=office.id, first_name=fn, last_name=ln,
            birth_date=date(rng.randint(1950, 2008), rng.randint(1, 12), rng.randint(1, 28)),
            phone=f"(323) 555-{rng.randint(1000, 9999)}",
            insurance_plan_id=plan.id if plan else None,
            benefits_used=round(rng.uniform(0, plan.annual_max * 0.85), -1) if plan else 0,
            deductible_met=rng.random() < 0.7,
            alerts=rng.choice(["", "", "", "", "Latex allergy", "Penicillin allergy", "Premedicate (joint replacement)"]),
        )
        patients.append(p)
    # Maria Lopez is the star of the demo story.
    maria = next((p for p in patients if p.first_name == "Maria" and p.last_name == "Lopez"), None)
    if maria is None:
        maria = patients[0]
        maria.first_name, maria.last_name = "Maria", "Lopez"
    maria.insurance_plan_id, maria.benefits_used, maria.deductible_met, maria.alerts = plans[0].id, 200, True, "Latex allergy"
    maria.birth_date = date(today.year - 42, 4, 9)
    s.add_all(patients)
    s.flush()

    # ---------------------------------------------------------- treatment history and backlog
    weights_proposed = {"D2392": 26, "D4341": 10, "D3330": 8, "D7140": 6, "D2740": 14, "D2962": 3, "D9944": 6, "D8680": 3}
    def pick_code(weights):
        return rng.choices(list(weights), weights=list(weights.values()))[0]

    def tooth_for(code):
        if code in ("D2740", "D2392", "D3330", "D7140"):
            return rng.choice(POSTERIOR)
        if code == "D2962":
            return rng.choice(ANTERIOR)
        if code == "D4341":
            return rng.choice(["UR", "UL", "LR", "LL"])
        return None

    for p in patients:
        for _ in range(rng.randint(0, 3)):  # completed work in the past
            code = pick_code({"D2392": 30, "D2740": 15, "D3330": 5, "D4341": 10, "D7140": 5, "D9944": 3})
            s.add(TreatmentItem(patient_id=p.id, procedure_code=code, tooth=tooth_for(code), status="completed",
                                diagnosed_on=weekday_before(today - timedelta(days=rng.randint(200, 900))), provider_id=rng.choice(dentists).id))
        for _ in range(rng.choices([0, 1, 2, 3], weights=[30, 40, 20, 10])[0]):  # diagnosed, never scheduled
            code = pick_code(weights_proposed)
            s.add(TreatmentItem(patient_id=p.id, procedure_code=code, tooth=tooth_for(code), status="proposed",
                                diagnosed_on=weekday_before(today - timedelta(days=rng.randint(20, 400))), provider_id=rng.choice(dentists).id))
    s.flush()

    maria_crown = TreatmentItem(
        patient_id=maria.id, procedure_code="D2740", tooth="19", status="proposed",
        diagnosed_on=weekday_before(date(today.year, 3, 12) if date(today.year, 3, 12) < today else today - timedelta(days=280)),
        provider_id=patel.id,
        note="#19 large MOD amalgam with fracture line on the distal marginal ridge. Recommend full coverage crown.",
    )
    s.add(maria_crown)

    # ---------------------------------------------------------- schedules
    busy_ids: set[int] = {maria.id}

    def new_patient_for_day(day_used: set[int]) -> Patient:
        while True:
            p = rng.choice(patients)
            if p.id not in day_used:
                day_used.add(p.id)
                return p

    def add_print_job(item: TreatmentItem, appt_start: datetime, printer: Printer) -> None:
        proc = procs[item.procedure_code]
        start = appt_start + timedelta(minutes=proc.lead_minutes)
        s.add(PrintJob(office_id=office.id, printer_id=printer.id, material_id=mats[proc.material_sku].id,
                       treatment_item_id=item.id, start=start, end=start + timedelta(minutes=proc.print_minutes),
                       material_ml=proc.material_ml, label=f"{proc.name.split(' (')[0]} #{item.tooth or ''}".strip(" #")))

    def book(day_used, provider, op, start, code, patient=None, scheduled_item=True):
        p = patient or new_patient_for_day(day_used)
        proc = procs[code]
        end = start + timedelta(minutes=proc.chair_minutes)
        item = None
        if scheduled_item and code not in ("D1110", "D0150"):
            item = TreatmentItem(patient_id=p.id, procedure_code=code, tooth=tooth_for(code), status="scheduled",
                                 diagnosed_on=weekday_before(start.date() - timedelta(days=rng.randint(7, 60))), provider_id=provider.id)
            s.add(item)
            s.flush()
        s.add(Appointment(patient_id=p.id, provider_id=provider.id, operatory_id=op.id, start=start, end=end,
                          kind=proc.name, treatment_item_id=item.id if item else None))
        if item and proc.printable:
            add_print_job(item, start, midas if proc.material_sku == "SR-CERAMIC" else pro2)
        return end

    # Today, written by hand so the demo story always works.
    d = today
    used_today = set(busy_ids)
    hyg_slots = [8, 9, 10, 11, 13, 14, 15, 16]
    hyg_patients = {kim: [], jordan: []}
    for hyg, op in ((kim, ops[2]), (jordan, ops[3])):
        for h in hyg_slots:
            pat = maria if (hyg is kim and h == 10) else new_patient_for_day(used_today)
            s.add(Appointment(patient_id=pat.id, provider_id=hyg.id, operatory_id=op.id, start=at(d, h), end=at(d, h + 1),
                              kind="Adult cleaning (prophylaxis)"))
            hyg_patients[hyg].append(pat)
    t = book(used_today, patel, ops[0], at(d, 8), "D2740")
    t = book(used_today, patel, ops[0], t, "D2392")
    t = book(used_today, patel, ops[0], t, "D0150", scheduled_item=False)       # 10:15-10:45, free until 13:00
    book(used_today, patel, ops[0], at(d, 13), "D3330")                           # 13:00-14:30, free 14:30-16:00
    book(used_today, patel, ops[0], at(d, 16), "D2392")
    t = book(used_today, chen, ops[1], at(d, 8), "D7140")
    t = book(used_today, chen, ops[1], t, "D3330")                                # 8:45-10:15
    book(used_today, chen, ops[1], t, "D2392")                                    # 10:15-11:00, free 11:00-13:00
    t = book(used_today, chen, ops[1], at(d, 13), "D2392")
    book(used_today, chen, ops[1], t, "D2740")                                    # 13:45-15:15, free after
    # Give several of today's hygiene patients printable work that was diagnosed but never scheduled.
    extra = [(kim, 1, "D9944"), (kim, 4, "D2740"), (kim, 6, "D8680"), (jordan, 0, "D2740"), (jordan, 2, "D9944"),
             (jordan, 3, "D2962"), (jordan, 5, "D2740"), (jordan, 7, "D9944")]
    for hyg, idx, code in extra:
        pat = hyg_patients[hyg][idx]
        s.add(TreatmentItem(patient_id=pat.id, procedure_code=code, tooth=tooth_for(code), status="proposed",
                            diagnosed_on=weekday_before(today - timedelta(days=rng.randint(30, 300))), provider_id=rng.choice(dentists).id))

    # Future days: busy but not full.
    dentist_codes = {"D2392": 30, "D2740": 18, "D3330": 10, "D7140": 8, "D0150": 10, "D9944": 8, "D8680": 4, "D2962": 3}
    for d in days[1:]:
        used = set()
        for hyg, op in ((kim, ops[2]), (jordan, ops[3])):
            for h in hyg_slots:
                if rng.random() < 0.85:
                    p = new_patient_for_day(used)
                    s.add(Appointment(patient_id=p.id, provider_id=hyg.id, operatory_id=op.id, start=at(d, h),
                                      end=at(d, h + 1), kind="Adult cleaning (prophylaxis)"))
        for dentist, op in ((patel, ops[0]), (chen, ops[1])):
            t = at(d, 8)
            while True:
                if rng.random() < 0.22:
                    t += timedelta(minutes=rng.choice([45, 60, 90, 120]))
                code = pick_code(dentist_codes)
                if t + timedelta(minutes=procs[code].chair_minutes) > at(d, 17):
                    break
                t = book(used, dentist, op, t, code)

    # Model prints (study models, aligner models) that are already queued on the Pro 2.
    for d in days:
        for h in rng.sample([12, 17, 18], k=rng.randint(1, 2)):
            start = at(d, h)
            s.add(PrintJob(office_id=office.id, printer_id=pro2.id, material_id=mats["SR-MODEL"].id, start=start,
                           end=start + timedelta(minutes=JOB_MIN["SR-MODEL"]), material_ml=JOB_ML["SR-MODEL"],
                           label="Study model"))

    # ---------------------------------------------------------- the rest of the SprintRay fleet
    for name, city in FLEET:
        o = Office(name=name, city=city, is_demo=False)
        s.add(o)
        s.flush()
        omats = {}
        for sku, mname, bottle, price, reorder, lead in MATERIALS:
            omats[sku] = Material(office_id=o.id, sku=sku, name=mname, bottle_ml=bottle, bottle_price=price,
                                  reorder_point_ml=reorder, lead_days=lead,
                                  on_hand_ml=round(rng.uniform(0.15, 1.6) * bottle, -1))
        s.add_all(omats.values())
        n_printers = rng.choice([1, 1, 2, 2, 3])
        printers = [Printer(office_id=o.id, name=f"Printer {i + 1}", model=rng.choice(["Pro 2", "Pro S", "NanoPrint", "Midas Digital Press"]),
                            material_skus="SR-CERAMIC,SR-GUARD,SR-RETAINER,SR-MODEL") for i in range(n_printers)]
        s.add_all(printers)
        s.flush()
        busy = rng.choice([0.03, 0.05, 0.12, 0.25, 0.35, 0.45, 0.55])  # share of printer hours in use
        for d in days:
            for pr in printers:
                minutes = 0
                while minutes < busy * 540:
                    sku = rng.choices(list(JOB_ML), weights=[4, 3, 2, 4])[0]
                    start = at(d, 8) + timedelta(minutes=minutes)
                    s.add(PrintJob(office_id=o.id, printer_id=pr.id, material_id=omats[sku].id, start=start,
                                   end=start + timedelta(minutes=JOB_MIN[sku]), material_ml=JOB_ML[sku], label=sku))
                    minutes += JOB_MIN[sku] + rng.randint(30, 240)

    s.commit()
    s.close()


if __name__ == "__main__":
    build()
    print("Demo database built.")
