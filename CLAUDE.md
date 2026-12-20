# ReadyChair

Demo for a SprintRay software engineering internship challenge (due Monday). Builds on a
dental PMS idea: find diagnosed-but-unscheduled printable treatment for patients already on
today's schedule, book it same day or on the next date when chair, dentist, printer and resin
are all ready. Includes a SprintRay fleet view of resin demand and printer use.

## Layout
- `backend/` FastAPI + SQLAlchemy + SQLite. Engine in `app/engine/`, mock PMS in `app/pms/`.
- `frontend/` React + TypeScript + Tailwind + Vite. Pages in `src/pages/`.
- `docs/PLAN.md` product plan. `docs/BUILD_LOG.md` decisions and AI mistakes caught (keep adding to it).

## Rules
- The engine only reads PMS data through `PMSAdapter`. Never query PMS tables from the engine.
- Scheduling decisions are plain code with tests. AI only writes text, and `ai/script.py`
  rejects any AI text with numbers not in the facts.
- Demo data is generated relative to today (`app/seed.py`). Maria Lopez (crown #19, 10:00
  cleaning, same-day at 11:00 with Dr. Patel) is the demo story and must keep working:
  `tests/test_engine.py::test_maria_is_offered_same_day`.
- Fake data only. No real patient information anywhere.

## Commands
- Tests: `cd backend && python -m pytest -q`
- Rebuild demo data: `cd backend && python -m app.seed`
- Run: `cd backend && uvicorn app.main:app --reload --port 8810` and `cd frontend && npm run dev`
- Type-check: `cd frontend && npx tsc --noEmit -p .`
