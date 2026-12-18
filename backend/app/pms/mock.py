"""MockPMS: a PMSAdapter backed by the demo database (a stand-in for Dentrix / Open Dental)."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from ..models import Appointment, Operatory, Patient, Procedure, Provider, TreatmentItem


class MockPMS:
    def __init__(self, session: Session, office_id: int):
        self.s = session
        self.office_id = office_id

    def providers(self) -> list[Provider]:
        return list(self.s.scalars(select(Provider).where(Provider.office_id == self.office_id)))

    def operatories(self) -> list[Operatory]:
        return list(self.s.scalars(select(Operatory).where(Operatory.office_id == self.office_id).order_by(Operatory.id)))

    def procedures(self) -> dict[str, Procedure]:
        return {p.code: p for p in self.s.scalars(select(Procedure))}

    def patient(self, patient_id: int) -> Patient | None:
        p = self.s.get(Patient, patient_id)
        return p if p and p.office_id == self.office_id else None

    def patients(self, query: str = "") -> list[Patient]:
        stmt = select(Patient).where(Patient.office_id == self.office_id)
        if query:
            like = f"%{query}%"
            stmt = stmt.where(or_(Patient.first_name.ilike(like), Patient.last_name.ilike(like)))
        return list(self.s.scalars(stmt.order_by(Patient.last_name, Patient.first_name)))

    def appointments_between(self, start: datetime, end: datetime) -> list[Appointment]:
        stmt = (
            select(Appointment)
            .join(Operatory)
            .where(Operatory.office_id == self.office_id, Appointment.start < end, Appointment.end > start)
            .options(joinedload(Appointment.patient), joinedload(Appointment.provider))
            .order_by(Appointment.start)
        )
        return list(self.s.scalars(stmt))

    def treatment_items(self, patient_id: int | None = None, status: str | None = None) -> list[TreatmentItem]:
        stmt = (
            select(TreatmentItem)
            .join(Patient)
            .where(Patient.office_id == self.office_id)
            .options(joinedload(TreatmentItem.patient), joinedload(TreatmentItem.procedure))
        )
        if patient_id is not None:
            stmt = stmt.where(TreatmentItem.patient_id == patient_id)
        if status is not None:
            stmt = stmt.where(TreatmentItem.status == status)
        return list(self.s.scalars(stmt.order_by(TreatmentItem.diagnosed_on)))

    def treatment_item(self, item_id: int) -> TreatmentItem | None:
        item = self.s.get(TreatmentItem, item_id)
        return item if item and item.patient.office_id == self.office_id else None

    def book_appointment(self, *, patient_id, provider_id, operatory_id, start, end, kind, treatment_item_id) -> Appointment:
        appt = Appointment(
            patient_id=patient_id, provider_id=provider_id, operatory_id=operatory_id,
            start=start, end=end, kind=kind, treatment_item_id=treatment_item_id, booked_by_readychair=True,
        )
        self.s.add(appt)
        self.s.flush()
        return appt

    def set_treatment_status(self, item_id: int, status: str) -> None:
        item = self.s.get(TreatmentItem, item_id)
        if item:
            item.status = status
