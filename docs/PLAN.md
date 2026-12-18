# ReadyChair: plan

## The problem
- Practices: a large share of diagnosed treatment never gets scheduled, often $500K–$1M sitting
  in a typical office's system, and only about half of accepted cases get completed. Patients who
  leave saying "I'll call to schedule" often don't.
- SprintRay: printing is the technology practices most want, but only about 1 in 5 has bought in,
  and owners rarely do true same-visit work. Idle printers mean less resin and fewer AI designs
  sold, and a weaker story for the next buyer.
- Nothing connects the office's unscheduled treatment list to the printer in the back room.

## The idea
Every morning, ReadyChair shows which patients already on today's schedule have diagnosed
treatment SprintRay printers can make, and fits it in right after their visit. If they can't
stay, it books the next date when the chair, dentist, printer and resin are all ready. Either
way, the patient leaves with an appointment.

## Judgment calls
1. **Don't rebuild the PMS.** Dentrix alone runs at about 100K practice locations. ReadyChair
   connects through an adapter. The demo's mock PMS is a clearly labeled stand-in.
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
- Mock PMS: schedule with printer lanes, patients, tooth chart, treatment plan
- SprintRay fleet view across 12 offices (11 simulated)

## Left out on purpose
Insurance claims and eligibility, X-rays, gum charting, patient texting, logins, multiple
locations, HIPAA hosting. Real work, but none of it tests the core idea.

## Assumptions to check
- Chair and print times for same-day crowns, night guards, veneers and retainers (demo uses
  about 90 minutes of chair time and 25 minutes of printing for a crown)
- Whether patients accept same-day offers more often than "call to schedule"
- How front desks code printed ceramic crowns today

## What I'd build next
1. An Open Dental adapter (it has a public API) and a pilot at 3 offices
2. AI clinical note → CDT code and claim attachments for printed restorations
3. Outcome logging (fit as is / adjusted / remade) fed back to SprintRay's design AI
4. Combine multiple printable items for one patient into one visit
5. Auto-reorder from SprintRay when a booking pushes resin below the reorder point
