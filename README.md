# ReadyChair

ReadyChair turns diagnosed-but-unscheduled dental treatment into booked appointments. If the
patient can stay, it books them the same day. If they can't, it books the next date when the
chair, dentist, printer and resin are all guaranteed to be ready.

It sits next to a practice's existing practice management system (PMS). This demo includes a
small mock PMS as a stand-in for Dentrix or Open Dental.

All patients, offices, prices and times in the demo are made up.

## What's in the demo

| Screen | What it shows |
|---|---|
| **Huddle** | The morning list: today's patients with printable treatment waiting, who can finish it today, and the next ready date for everyone else |
| **Offer panel** | The price after insurance, the plan for the visit (chair, print, wash and cure, seat), the next three ready dates, a script for the front desk, and a one-click booking |
| **Schedule** | Chairs and printers side by side. Bookings made by ReadyChair are outlined in amber |
| **Patients** | The mock PMS: tooth chart, insurance, treatment plan, appointments |
| **Materials** | Resin on hand, resin reserved by booked prints, the forecast for the next 3 weeks, and when to reorder |
| **Fleet view** | What SprintRay sees across offices: printer use, resin already booked, offices about to run out, idle printers |

The demo clock is always 7:45 AM today (morning huddle time). Set `READYCHAIR_REAL_CLOCK=1`
to use the real time. "Reset demo data" in the sidebar rebuilds everything.

## Run it on Windows

You need Python 3.11+ and Node 18+.

```bat
start.bat
```

Then open http://127.0.0.1:8800.

For development with hot reload, run the backend and frontend separately:

```bat
cd backend
..\.venv\Scripts\python -m uvicorn app.main:app --reload --port 8800

cd frontend
npm run dev        :: http://localhost:5173, API calls go to :8800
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

## How it works

```
backend/app/
  pms/adapter.py      The only way ReadyChair talks to a PMS. Swap MockPMS for an Open Dental adapter.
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

**Nothing happens without staff.** ReadyChair suggests. A person clicks Book.

## Not in the demo, on purpose

Insurance claims and eligibility checks, X-rays, gum charting, patient texting, logins, multiple
locations, and HIPAA-grade hosting. Each is real work, and none of them test the core idea.
See `docs/PLAN.md` for what comes next.
