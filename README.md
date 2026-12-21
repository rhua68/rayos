# RayOS

**Live demo:** https://rayos.onrender.com (the first load after it has been idle takes about a minute)

RayOS turns diagnosed-but-unscheduled dental treatment into booked appointments. If the
patient can stay, it books them the same day. If they can't, it books the next date when the
chair, dentist, printer and resin are all guaranteed to be ready.

It's the first piece of a next-generation practice management system (PMS) for SprintRay: one
where printers and resin are on the schedule next to the chairs and dentists. It grows in
three phases:

1. **Beside the PMS (this demo).** Connects to Dentrix or Open Dental through an adapter, so
   offices get value without switching systems.
2. **Own the schedule and treatment plan.** The front desk books in RayOS, and the old PMS
   keeps billing and charting.
3. **The full PMS.** Charting, billing and claims, built around printing.

This demo includes a small mock PMS (schedule, patients, tooth chart, treatment plans,
insurance estimates) as a stand-in for Dentrix or Open Dental, and as a first version of
Phase 2. See `docs/PLAN.md` for the full plan.

All patients, offices, prices and times in the demo are made up.

## Try it in 3 minutes

1. **Morning huddle:** today's patients with printable treatment waiting. Click **Offer 11:00** on Maria Lopez.
2. **Offer panel:** her crown, price after insurance, the visit plan and a front-desk script. Click **Book today at 11:00**.
3. **Schedule:** Maria's crown is outlined in amber, with its print job on a printer lane.
4. **Materials:** tick **Auto-order from SprintRay** on a resin marked for reorder, and RayOS orders more.
5. **Fleet view** (sidebar, "For SprintRay"): resin demand and idle printers across offices.

Everyone shares one demo. If Maria is already booked, click **Reset demo data** in the sidebar.

## What's in the demo

| Screen | What it shows |
|---|---|
| **Morning huddle** | The morning list: today's patients with printable treatment waiting, who can finish it today, and the next ready date for everyone else |
| **Offer panel** | The price after insurance, the plan for the visit (chair, print, wash and cure, seat), the next three ready dates, a script for the front desk, and a one-click booking |
| **Schedule** | Chairs and printers side by side. Bookings made by RayOS are outlined in amber |
| **Patients** | The mock PMS: tooth chart, insurance, treatment plan, appointments |
| **Materials** | Resin on hand, resin reserved by booked prints, the forecast for the next 3 weeks, when to reorder, and an auto-order switch that orders from SprintRay when stock drops below a level you set |
| **Fleet view** | What SprintRay sees across offices: printer use, resin already booked, offices about to run out, idle printers |

The demo clock is always 7:45 AM today (morning huddle time). Set `READYCHAIR_REAL_CLOCK=1`
to use the real time. "Reset demo data" in the sidebar rebuilds everything.

## Run it on Windows

You need Python 3.11+ and Node 18+.

```bat
start.bat
```

Then open http://127.0.0.1:8810.

For development with hot reload, run the backend and frontend separately:

```bat
cd backend
..\.venv\Scripts\python -m uvicorn app.main:app --reload --port 8810

cd frontend
npm run dev        :: http://localhost:5173, API calls go to :8810
```

Tests: `cd backend && ..\.venv\Scripts\python -m pytest -q`

### AI scripts (optional)

Set `ANTHROPIC_API_KEY` and the offer panel's script is written by Claude
(`READYCHAIR_MODEL` picks the model). Without a key, a plain template is used. Either way, any
script containing a number that isn't in the facts (a price, time or percentage) is thrown out
and replaced with the template.

## Deploy

The `Dockerfile` builds the web app and serves it with the API in one container. On Railway or
Render: create a service from the repo, and it will use the Dockerfile. The container rebuilds
the demo data on every start. Add `ANTHROPIC_API_KEY` as a variable for AI scripts.

## Architecture

**Stack:** Python/FastAPI, SQLAlchemy and SQLite on the backend; React, TypeScript and Tailwind
on the frontend; one Docker container. Plain, fast-to-build tools, so the time went into the
scheduling logic.

```
backend/app/
  pms/adapter.py      The only way RayOS talks to a PMS. Swap MockPMS for an Open Dental adapter.
  pms/mock.py         The mock PMS
  engine/feasibility  Can this treatment happen at this time? Dentist, chair, patient, printer, resin
  engine/huddle       The morning list, planned so no two offers share a dentist, chair, printer or resin
  engine/inventory    Resin reservations and the shortage forecast
  engine/insurance    Patient's share after coverage, deductible and remaining benefits
  engine/booking      Re-checks the slot, books it, creates the print job, reserves resin
  engine/metrics      Practice dashboard numbers and the SprintRay fleet view
  ai/script.py        Front-desk script, with the number check
frontend/src/         React + TypeScript + Tailwind
```

**Rules decide, AI explains.** Whether a time works is plain code with tests, so every offer can
be checked and explained ("not today: no dentist free long enough"). AI only writes the words.

**Nothing happens without staff.** RayOS suggests. A person clicks Book.

**One door to the PMS.** The engine never reads PMS tables directly, only `PMSAdapter`. Today
that's the mock; Open Dental is one new adapter file, not a rewrite.

**Offers are planned together.** The morning list goes from highest value down and "holds" each
chosen slot, so two patients are never offered the same dentist, chair or printer time.

**Resin is reserved, not just counted.** A booking holds its resin. That's what makes the
3-week forecast and auto-order possible, and why a date is never offered for a print the office
can't make.

### What changes for production
- SQLite → Postgres, with each practice's data kept separate
- Logins, an audit log, and HIPAA-eligible hosting with a BAA
- Real PMS adapters, Open Dental first (public API)
- Auto-orders that track shipping instead of arriving instantly
- The daily demo rebuild goes away; real data comes from the PMS

## Not in the demo, on purpose

Insurance claims and eligibility checks, X-rays, gum charting, patient texting, logins, multiple
locations, and HIPAA-grade hosting. Each is real work, and none of them test the core idea.
See `docs/PLAN.md` for what comes next.
