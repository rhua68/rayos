# RayOS: SprintRay's PMS, starting with the printer

**Live demo:** https://rayos.onrender.com (free tier: first load after idle takes ~1 min) · **Code:** https://github.com/rhua68/rayos

## The problem
- Diagnosed treatment goes unscheduled. Patients leave saying "I'll call to schedule" and often
  don't. Henry Schein One's data puts it at hundreds of thousands of dollars per provider.[^1]
- Printing is still early: 17% of dentists in an ADA survey use a 3D printer, and two-thirds of
  them started in the last two years.[^2] An idle printer sells less resin and fewer AI designs,
  and makes a weaker story for the next buyer.
- The reason: today's PMS schedules chairs and dentists but not the printer or resin. This means that the front desk can't tell if a crown can be printed in time, so they book a follow-up visit, which patients often skip.

## The bet
SprintRay's next-generation PMS should schedule the printer and the resin alongside the chair
and the dentist. Then same-visit dentistry is just a booking. No other PMS company can build
this well, because none of them know the printers.

## What I built
Each morning, RayOS lists patients already on today's schedule who have
printable treatment waiting. It fits that treatment in right after their visit or, if they
can't stay, books the next date when chair, dentist, printer and resin are all free. It shows the
price after insurance and a script for the front desk, and a staff member clicks Book. Booking
queues the print and reserves the resin, and if that pushes a resin below the office's set level,
RayOS can order more from SprintRay automatically. SprintRay gets a fleet view of resin demand and idle
printers across offices.

## How it becomes the PMS
| Phase | What the office uses | What RayOS owns | Move on when |
|---|---|---|---|
| **1. Beside the PMS** | Their current PMS, plus RayOS each morning | Same-day and next-ready-date booking, print queue, resin | Most printable cases are booked through RayOS |
| **2. Own the schedule** | RayOS for scheduling and treatment plans; old PMS for billing | Schedule, treatment plan, patient record | The old PMS is mostly a billing system |
| **3. The full PMS** | RayOS only | Charting, billing, claims, messages, built around printing | — |

No office has to switch systems to get value, and each phase pays for itself before the next
one starts.

## Why SprintRay wins this
- SprintRay already has printers in offices and a relationship with each of them.
- Resin, print and design data tell SprintRay what's coming. No PMS vendor has that.
- Every booking RayOS makes means more resin and more design use for SprintRay.

## Judgment calls
- **Rules decide, AI explains.** Scheduling, prices and resin are tested code. AI writes the
  front-desk script, and any AI text with a number not in the facts is thrown out.
- **More AI later, same rule.** Later phases add AI that drafts while staff approve: a chart
  summary for each patient before the huddle, insurance pre-authorization drafts, and a
  likely-to-accept score that orders the morning list. None of it books, bills or diagnoses alone.
- **All four ready, not two.** A time is offered only when the chair, dentist, printer and resin
  are all free. Two patients are never offered the same slot, and resin is reserved at booking.
- **Fit the morning huddle.** Offices already meet before the first patient. RayOS shows up
  there instead of asking for a new habit.
- **Suggest, don't do.** Nothing is booked without a person clicking Book.
- **Left out on purpose:** claims, X-rays, gum charting, texting, logins, HIPAA hosting.
  

Full reasoning: `docs/PLAN.md` (product) and `docs/BUILD_LOG.md` (decisions and AI mistakes caught).

## How I built it
FastAPI, React and SQLite in one container. The engine reads the PMS only through one adapter,
so connecting Open Dental is one new file. Architecture and production changes are in the README.

I designed the system and made the product calls, and Claude wrote most of the code. I caught
its mistakes: the morning list could give two patients the same dentist and printer time, and it
offered Christmas Day. Each fix has a test. The full record is in `docs/BUILD_LOG.md`. 

## First 90 days with SprintRay
1. HIPAA before any real patient data: a signed BAA with each pilot office, HIPAA-eligible
   encrypted hosting, logins, and an audit log of who opened which patient
2. An Open Dental adapter (public API) and a pilot at 3 offices
3. Pilot success metric: the share of printable treatment booked within 7 days of diagnosis,
   against each office's own last 6 months from their PMS. Goal: up 15 points, with no rise in remakes
4. Real auto-orders with shipping times, instead of the demo's instant delivery
5. Log print outcomes (fit / adjusted / remade) and feed them back to SprintRay's design AI

[^1]: Henry Schein One, "Average providers are losing hundreds of thousands in unscheduled treatment": https://henryscheinone.com/insights/blogs/average-providers-are-losing-hundreds-of-thousands-in-unscheduled-treatment
[^2]: ADA News, May 2023, ADA Clinical Evaluators Panel (277 dentists): https://adanews.ada.org/ada-news/2023/may/ace-panel-report-finds-3d-printing-not-common-in-dental-offices-but-users-report-benefits/
