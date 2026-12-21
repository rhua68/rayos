# RayOS: a PMS for SprintRay, starting with the printer

**Live demo:** https://rayos.onrender.com (free tier: first load after idle takes ~1 min) · **Code:** https://github.com/rhua68/rayos

## The problem
- A lot of diagnosed treatment never gets scheduled. Patients leave saying "I'll call to schedule"
  and then don't. Henry Schein One says this costs hundreds of thousands of dollars per provider.[^1]
- 3D printing in dental offices is still new. 17% of dentists in an ADA survey use a 3D printer,
  and two-thirds of them only started in the last two years.[^2] If the printer isn't being used,
  SprintRay sells less resin and fewer designs.
- The reason: today's PMS schedules chairs and dentists but not the printer or resin. This means that the front desk can't tell if a crown can be printed in time, so they book a follow-up visit, which patients often skip.

## My idea
Instead of building another generic PMS, I wanted to make something new for SprintRay: a PMS that
optimizes scheduling and booking around the printer. If the PMS knows when the printer and resin
are free, the front desk can book a crown in the same visit. SprintRay is the best company to build
this because it already makes the printers.

## What I built
Each morning, RayOS lists patients already on today's schedule who have printable treatment
waiting. If the patient can stay, it books the treatment right after their visit. If they can't,
it finds the next date when the chair, dentist, printer and resin are all free. It shows the price
after insurance and what the front desk should say, and a staff member clicks Book.

Booking queues the print and reserves the resin. If the resin stock drops below a level the office
sets, RayOS can auto-purchase more from SprintRay. SprintRay also gets a fleet view of resin demand
and printers that aren't being used across offices.

## Phases
The idea is to work alongside the office's pre-existing PMS first, then slowly replace it.

| Phase | What the office uses | What RayOS handles | Move on when |
|---|---|---|---|
| **1. Alongside the PMS** | Their current PMS, plus RayOS each morning | Same-day and next-date booking, print queue, resin | Most printable cases are booked through RayOS |
| **2. Take over scheduling** | RayOS for scheduling and treatment plans; old PMS for billing | Schedule, treatment plan, patient record | The old PMS is mostly just used for billing |
| **3. Full PMS** | RayOS only | Charting, billing, claims, messages, built around printing | — |

Offices don't have to switch systems to start using it, and each phase should be worth it on its
own before moving to the next one.

## Why SprintRay
- SprintRay already has printers in offices and a relationship with those offices.
- SprintRay has resin, print and design data that no PMS company has.
- Every booking RayOS makes means more resin and design use for SprintRay.

## Design decisions
- **The scheduling is normal code, not AI.** Scheduling, prices and resin are code with tests. AI
  only writes the front-desk script, and if it includes a number that isn't in the real data, the
  script gets thrown out.
- **More AI later, but staff still approve.** Later phases could use AI to summarize each
  patient's chart before the huddle, draft insurance pre-authorizations, and predict which patients
  are likely to accept treatment. AI never books, bills or diagnoses on its own.
- **Everything has to be ready.** A time is only offered when the chair, dentist, printer and resin
  are all free. Two patients can't get offered the same slot, and resin is reserved when booked.
- **Uses the morning huddle.** Offices already meet before the first patient, so RayOS shows up
  there instead of asking staff to change how they work.
- **Staff make the final call.** Nothing gets booked until someone clicks Book.
- **Left out on purpose:** claims, X-rays, gum charting, texting, logins, HIPAA hosting. These are
  for phases 2 and 3 and don't test the main idea.

More detail: `docs/PLAN.md` (product) and `docs/BUILD_LOG.md` (decisions and AI mistakes I caught).

## How I built it
FastAPI, React and SQLite in one container. The scheduling engine only talks to the PMS through
one adapter, so connecting a real PMS like Open Dental means adding one new file. The README has the
architecture and what would change for production.

I focused on the system design and product decisions and leveraged Claude to write most of the
code. I caught its mistakes along the way: the morning list could give two patients the same dentist
and printer time, and it offered Christmas Day as a booking date. Each fix has a test. The full
record is in `docs/BUILD_LOG.md`.

## First 90 days with SprintRay
1. HIPAA before using any real patient data: a signed BAA with each pilot office, HIPAA-compliant
   hosting, logins, and a log of who opened which patient
2. Connect to Open Dental (it has a public API) and pilot at 3 offices
3. Measure success: the share of printable treatment booked within 7 days of diagnosis, compared to
   each office's last 6 months. Goal: up 15 points, without more remakes
4. Real auto-purchases with shipping times, instead of the demo's instant delivery
5. Track print results (fit / adjusted / remade) and send them back to SprintRay's design AI

[^1]: Henry Schein One, "Average providers are losing hundreds of thousands in unscheduled treatment": https://henryscheinone.com/insights/blogs/average-providers-are-losing-hundreds-of-thousands-in-unscheduled-treatment
[^2]: ADA News, May 2023, ADA Clinical Evaluators Panel (277 dentists): https://adanews.ada.org/ada-news/2023/may/ace-panel-report-finds-3d-printing-not-common-in-dental-offices-but-users-report-benefits/
