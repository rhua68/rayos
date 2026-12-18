"""A simple insurance estimate: what the plan pays and what the patient owes.

Real plans add frequency limits, waiting periods and downgrades. This covers the parts the
front desk needs to quote a price: coverage percentage, deductible and remaining annual maximum.
"""
from __future__ import annotations

from datetime import date

from ..models import Patient, Procedure


def estimate(patient: Patient, proc: Procedure, today: date) -> dict:
    fee = proc.fee
    plan = patient.insurance_plan
    if plan is None:
        return {"fee": fee, "insurance_pays": 0.0, "patient_pays": fee, "plan": None,
                "benefits_remaining": 0.0, "benefits_expire": None, "deductible_applied": 0.0}

    pct = {"preventive": plan.preventive_pct, "basic": plan.basic_pct, "major": plan.major_pct}[proc.category]
    deductible = 0.0 if (patient.deductible_met or proc.category == "preventive") else plan.deductible
    remaining = max(plan.annual_max - patient.benefits_used, 0.0)
    pays = min(max(fee - deductible, 0.0) * pct, remaining)
    pays = round(pays, 2)
    # Most dental plans reset on January 1, so unused benefits expire on December 31.
    expires = date(today.year, 12, 31)
    return {
        "fee": fee,
        "insurance_pays": pays,
        "patient_pays": round(fee - pays, 2),
        "plan": plan.name,
        "benefits_remaining": remaining,
        "benefits_expire": expires.isoformat(),
        "deductible_applied": deductible,
    }
