# RayOS: plan

## The pitch
SprintRay should build the next generation of practice management software around something
no PMS schedules today: the printer. In a SprintRay PMS, chairs, dentists, printers and resin
share one schedule, so same-visit dentistry becomes a routine booking instead of a heroic
effort. RayOS is the first piece of that PMS. It starts where today's PMSs are weakest and
grows from there into the whole system.

## The problem
- Practices: a large share of diagnosed treatment never gets scheduled. Henry Schein One's data
  puts it at hundreds of thousands of dollars per provider [1]. Patients who leave saying "I'll
  call to schedule" often don't.
- SprintRay: printing is still early. 17% of dentists in an ADA survey use a 3D printer, two-thirds
  of them for less than two years, and 21% of the rest are considering one [2]. Idle printers mean
  less resin and fewer AI designs sold, and a weaker story for the next buyer.
- Today's PMS schedules chairs and providers. It doesn't know the printer exists, so nothing
  connects the office's unscheduled treatment list to the printer in the back room.

## The idea
Every morning, RayOS shows which patients already on today's schedule have diagnosed
treatment SprintRay printers can make, and fits it in right after their visit. If they can't
stay, it books the next date when the chair, dentist, printer and resin are all ready. Either
way, the patient leaves with an appointment.

## Why start with scheduling
- Scheduling decides whether a printer earns money or sits idle.
- It's where the money is: diagnosed treatment nobody booked.
- Only a company that knows the printers and the resin can do it well. Dentrix and Open Dental
  can't plan around print time or resin on the shelf.
- It's useful on day one without asking an office to leave its current PMS.

## How it becomes the PMS
**Phase 1: beside the PMS (this demo).** RayOS reads the schedule, patients and treatment
plans through an adapter and writes bookings back. Offices keep Dentrix or Open Dental. The
value: same-day and next-ready-date booking, resin reservations, and SprintRay's fleet view.

**Phase 2: own the schedule and treatment plan.** Once the front desk books through RayOS
every day, the schedule and treatment plan move into it. The old PMS keeps billing and charting.
The demo's mock PMS (schedule with printer lanes, patients, tooth chart, treatment plans,
insurance estimates) is a first version of this layer.

**Phase 3: the full PMS.** Charting, billing, claims and patient messages, built around
printing: a diagnosis becomes a design, a print job, a booking and a claim in one flow. Offices
switch when their old PMS has become little more than a billing system.

Each phase pays for itself before the next one starts. No office has to migrate to get value.

## Judgment calls
1. **Start beside the PMS, not instead of it.** More than 48,000 practices use Dentrix
   alone [3], and switching a PMS is slow and painful for an office. RayOS connects through
   an adapter first and takes over the PMS one piece at a time.
2. **Rules decide, AI explains.** Scheduling, prices and resin are plain, tested code. AI
   writes the front-desk script, and any AI text with a number not in the facts is rejected.
3. **Fit the morning huddle.** Offices already meet before the first patient. The list shows up
   there instead of asking for a new habit.
4. **Suggest, don't do.** Nothing is booked without a staff member clicking Book.
5. **Reserve resin, don't just count it.** A booking holds its resin, so a date is never offered
   for a print the office can't make, and shortages show up weeks ahead.

## Who uses it
| Person | Needs |
|---|---|
| Front desk / treatment coordinator | Who, what, how much, what to say |
| Dentist | Confidence there's chair time and the print will be ready |
| Assistant | The print queued at the right time |
| Owner | Revenue recovered, printer use |
| SprintRay | Resin demand ahead of time, offices at risk of running out, idle printers to help |

## Built for the demo
- Morning huddle list, planned so no two offers share a dentist, chair, printer or resin
- Offer panel: price after insurance, visit plan timeline, next three ready dates, script, Book
- Insurance estimate with deductible, remaining benefits and the Dec 31 reset
- Resin reservations, 3-week forecast, reorder dates, order button (demo order arrives instantly)
- Auto-order: per resin, order from SprintRay when a booking pushes the forecast below a stock level the office sets
- Mock PMS: schedule with printer lanes, patients, tooth chart, treatment plan
- SprintRay fleet view across 12 offices (11 simulated)

## Left out on purpose
Insurance claims and eligibility, X-rays, gum charting, patient texting, logins, multiple
locations, HIPAA hosting. All of it is Phase 2 or 3 work, and none of it tests the core idea.

## Assumptions to check
- Chair and print times for same-day crowns, night guards, veneers and retainers (demo uses
  about 90 minutes of chair time and 25 minutes of printing for a crown)
- Whether patients accept same-day offers more often than "call to schedule"
- How front desks code printed ceramic crowns today
- Whether offices that book through RayOS daily would move scheduling into it (the Phase 2 bet)

## What I'd build next
Phase 1, first 90 days:
1. An Open Dental adapter (it has a public API) and a pilot at 3 offices
2. Combine multiple printable items for one patient into one visit
3. Real auto-orders: track shipments in transit instead of instant delivery
4. Outcome logging (fit as is / adjusted / remade) fed back to SprintRay's design AI

Toward Phases 2 and 3:
5. AI clinical note → CDT code and claim attachments for printed restorations
6. Scheduling and treatment plans stored in RayOS, with the old PMS kept in sync

Production hardening (database, logins, HIPAA hosting) is listed under Architecture in the README.

## Sources
1. Henry Schein One, "Average providers are losing hundreds of thousands in unscheduled treatment": https://henryscheinone.com/insights/blogs/average-providers-are-losing-hundreds-of-thousands-in-unscheduled-treatment
2. ADA News, May 2023, ADA Clinical Evaluators Panel report on 3D printing (277 dentists): https://adanews.ada.org/ada-news/2023/may/ace-panel-report-finds-3d-printing-not-common-in-dental-offices-but-users-report-benefits/
3. Henry Schein One press release ("more than 48,000 practices rely on Dentrix"): https://www.henryscheinone.com/about-us/press-release/top-dental-practices-are-switching-from-competitors-to-dentrix-ascend-to-streamline-the-business-of-dentistry-with-ai/
