"""Data model.

The first group of tables stands in for a practice management system (PMS) such as
Dentrix or Open Dental. ReadyChair only reads them through app/pms/adapter.py.
The second group belongs to ReadyChair itself: printers, materials, print jobs and offers.
"""
from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


# ---------------------------------------------------------------- offices
class Office(Base):
    __tablename__ = "offices"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    city: Mapped[str] = mapped_column(String(80))
    # The demo office has full PMS data. Other offices only exist for the SprintRay fleet view.
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    seeded_on: Mapped[date | None] = mapped_column(Date, nullable=True)  # demo data is built relative to this day


# ---------------------------------------------------------------- mock PMS
class InsurancePlan(Base):
    __tablename__ = "insurance_plans"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    annual_max: Mapped[float] = mapped_column(Float)
    deductible: Mapped[float] = mapped_column(Float)
    preventive_pct: Mapped[float] = mapped_column(Float)  # 0-1
    basic_pct: Mapped[float] = mapped_column(Float)
    major_pct: Mapped[float] = mapped_column(Float)


class Patient(Base):
    __tablename__ = "patients"
    id: Mapped[int] = mapped_column(primary_key=True)
    office_id: Mapped[int] = mapped_column(ForeignKey("offices.id"))
    first_name: Mapped[str] = mapped_column(String(60))
    last_name: Mapped[str] = mapped_column(String(60))
    birth_date: Mapped[date] = mapped_column(Date)
    phone: Mapped[str] = mapped_column(String(20))
    insurance_plan_id: Mapped[int | None] = mapped_column(ForeignKey("insurance_plans.id"), nullable=True)
    benefits_used: Mapped[float] = mapped_column(Float, default=0)  # this plan year
    deductible_met: Mapped[bool] = mapped_column(Boolean, default=False)
    alerts: Mapped[str] = mapped_column(String(200), default="")

    insurance_plan: Mapped[InsurancePlan | None] = relationship()

    @property
    def name(self) -> str:
        return f"{self.first_name} {self.last_name}"


class Provider(Base):
    __tablename__ = "providers"
    id: Mapped[int] = mapped_column(primary_key=True)
    office_id: Mapped[int] = mapped_column(ForeignKey("offices.id"))
    name: Mapped[str] = mapped_column(String(80))
    role: Mapped[str] = mapped_column(String(20))  # dentist | hygienist


class Operatory(Base):
    """A treatment room / chair."""
    __tablename__ = "operatories"
    id: Mapped[int] = mapped_column(primary_key=True)
    office_id: Mapped[int] = mapped_column(ForeignKey("offices.id"))
    name: Mapped[str] = mapped_column(String(40))


class Procedure(Base):
    """A CDT procedure with this office's fee and, if printable, how it is made."""
    __tablename__ = "procedures"
    code: Mapped[str] = mapped_column(String(10), primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    category: Mapped[str] = mapped_column(String(20))  # preventive | basic | major
    fee: Mapped[float] = mapped_column(Float)
    chair_minutes: Mapped[int] = mapped_column(Integer)
    printable: Mapped[bool] = mapped_column(Boolean, default=False)
    # Printing workflow, minutes from the start of the appointment:
    #   lead (prep + scan + AI design) -> print -> post (wash + cure) -> seat
    material_sku: Mapped[str | None] = mapped_column(String(40), nullable=True)
    material_ml: Mapped[float] = mapped_column(Float, default=0)
    lead_minutes: Mapped[int] = mapped_column(Integer, default=0)
    print_minutes: Mapped[int] = mapped_column(Integer, default=0)
    post_minutes: Mapped[int] = mapped_column(Integer, default=0)
    seat_minutes: Mapped[int] = mapped_column(Integer, default=0)


class TreatmentItem(Base):
    """One diagnosed procedure on a patient's treatment plan."""
    __tablename__ = "treatment_items"
    id: Mapped[int] = mapped_column(primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"))
    procedure_code: Mapped[str] = mapped_column(ForeignKey("procedures.code"))
    tooth: Mapped[str | None] = mapped_column(String(10), nullable=True)
    status: Mapped[str] = mapped_column(String(20))  # proposed | scheduled | completed | declined
    diagnosed_on: Mapped[date] = mapped_column(Date)
    provider_id: Mapped[int] = mapped_column(ForeignKey("providers.id"))
    note: Mapped[str] = mapped_column(Text, default="")

    patient: Mapped[Patient] = relationship()
    procedure: Mapped[Procedure] = relationship()


class Appointment(Base):
    __tablename__ = "appointments"
    id: Mapped[int] = mapped_column(primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"))
    provider_id: Mapped[int] = mapped_column(ForeignKey("providers.id"))
    operatory_id: Mapped[int] = mapped_column(ForeignKey("operatories.id"))
    start: Mapped[datetime] = mapped_column(DateTime)
    end: Mapped[datetime] = mapped_column(DateTime)
    kind: Mapped[str] = mapped_column(String(60))
    treatment_item_id: Mapped[int | None] = mapped_column(ForeignKey("treatment_items.id"), nullable=True)
    booked_by_readychair: Mapped[bool] = mapped_column(Boolean, default=False)

    patient: Mapped[Patient] = relationship()
    provider: Mapped[Provider] = relationship()
    operatory: Mapped[Operatory] = relationship()


# ---------------------------------------------------------------- ReadyChair
class Material(Base):
    """A printing material (resin) at one office."""
    __tablename__ = "materials"
    id: Mapped[int] = mapped_column(primary_key=True)
    office_id: Mapped[int] = mapped_column(ForeignKey("offices.id"))
    sku: Mapped[str] = mapped_column(String(40))  # same SKU across offices
    name: Mapped[str] = mapped_column(String(80))
    on_hand_ml: Mapped[float] = mapped_column(Float)
    reorder_point_ml: Mapped[float] = mapped_column(Float)
    bottle_ml: Mapped[float] = mapped_column(Float, default=1000)
    bottle_price: Mapped[float] = mapped_column(Float)
    lead_days: Mapped[int] = mapped_column(Integer, default=3)  # shipping time
    auto_order: Mapped[bool] = mapped_column(Boolean, default=False)  # order from SprintRay when below reorder point


class Printer(Base):
    __tablename__ = "printers"
    id: Mapped[int] = mapped_column(primary_key=True)
    office_id: Mapped[int] = mapped_column(ForeignKey("offices.id"))
    name: Mapped[str] = mapped_column(String(60))
    model: Mapped[str] = mapped_column(String(40))
    # Comma-separated material SKUs this printer can run.
    material_skus: Mapped[str] = mapped_column(String(200))

    def runs(self, sku: str) -> bool:
        return sku in self.material_skus.split(",")


class PrintJob(Base):
    """A scheduled print. Until it is printed, its resin is reserved."""
    __tablename__ = "print_jobs"
    id: Mapped[int] = mapped_column(primary_key=True)
    office_id: Mapped[int] = mapped_column(ForeignKey("offices.id"))
    printer_id: Mapped[int | None] = mapped_column(ForeignKey("printers.id"), nullable=True)
    material_id: Mapped[int] = mapped_column(ForeignKey("materials.id"))
    treatment_item_id: Mapped[int | None] = mapped_column(ForeignKey("treatment_items.id"), nullable=True)
    start: Mapped[datetime] = mapped_column(DateTime)
    end: Mapped[datetime] = mapped_column(DateTime)
    material_ml: Mapped[float] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(20), default="scheduled")  # scheduled | printed | failed
    label: Mapped[str] = mapped_column(String(120), default="")

    material: Mapped[Material] = relationship()
    printer: Mapped[Printer | None] = relationship()


class Offer(Base):
    """A same-day or later-date offer made to a patient through ReadyChair."""
    __tablename__ = "offers"
    id: Mapped[int] = mapped_column(primary_key=True)
    treatment_item_id: Mapped[int] = mapped_column(ForeignKey("treatment_items.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime)
    outcome: Mapped[str] = mapped_column(String(20))  # booked_today | booked_later | declined
    appointment_id: Mapped[int | None] = mapped_column(ForeignKey("appointments.id"), nullable=True)
    value: Mapped[float] = mapped_column(Float, default=0)
