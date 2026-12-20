# Build log

How RayOS was built, the decisions made along the way, and the mistakes caught.
Built with Claude (planning and code) and directed and reviewed by me. Keep adding entries.

## Fri Dec 18: first working version

**Workflow:** plan in chat, then build in pieces: data model and fake data, scheduling engine
with tests, AI script, web screens, then click through the whole demo in a headless browser and
fix what looked wrong.

**Decisions**
- PMS access only through `PMSAdapter`, so a real PMS is one new file, not a rewrite.
- Times on a 15-minute grid, office open 8 to 5. Simple, and matches how offices book.
- A same-day offer must start within 3 hours of the end of the patient's visit.
- Resin check: the resin must be on the shelf on that day after everything reserved through that
  day. Later shortages show up as reorder dates instead of blocking today's bookings.
- The demo clock is fixed at 7:45 AM so the demo looks the same whenever it's opened.

**Mistakes caught and fixed**
- *The huddle could give two patients the same opening.* Each offer was checked against the
  database on its own, so two crowns could both claim Dr. Patel at 11:00 and the same printer
  time. Fixed with "holds": the list is planned in order of value, and each chosen slot is held
  so later offers can't use it. A test checks it.
- *The offer panel disagreed with the huddle.* The huddle said "book a later date" while the
  panel offered today at 3:15 PM, because the panel didn't know that slot was set aside for
  another patient. Fixed by having the panel use the huddle's plan.
- *It offered Christmas Day and New Year's Day.* Added office holidays to the calendar.
- *Some diagnoses were dated in the future or on Sundays.* Fixed in the fake data generator.
- *Reorder dates landed on holidays.* They now move back to the last day the office is open.

**AI inside the product**
- The script is written from a fixed set of facts. Any number in the AI's answer that isn't in
  the facts gets the answer thrown out, and the template is used. Tested.

## Fri Dec 18: reframed the pitch

**Decision:** The challenge asks how I'd build SprintRay's next PMS. "Don't rebuild the PMS"
could read as dodging that. RayOS is now pitched as the first phase of a PMS built around
printing: beside the PMS, then own the schedule, then the full PMS. The code didn't change.

**Decided against:** Building a generic PMS. It would be a thin copy of Dentrix in a weekend,
and it wouldn't use anything only SprintRay has.

## Sun Dec 20: auto-order resin

**Decision:** Each resin has an auto-order switch and a stock level (the existing reorder point,
now editable on the Materials page). When a booking pushes the 3-week forecast below that level,
RayOS orders the suggested bottles from SprintRay. Turning it on while already low orders
right away. Demo orders still arrive instantly; real ones would track shipping time.

**Mistake caught:** Claude's first test passed for the wrong reason. Its threshold was already
crossed before the booking, so it never checked that the new print job counted. With a tighter
test it failed: the database session doesn't flush on its own, so the forecast missed the job just
booked. Fixed with a flush before the check.

## Sun Dec 20: getting ready to submit

**Fixes**
- *The live demo would have gone stale.* Demo data was built once at startup, so a server started
  today would show an empty "today" tomorrow, with Maria's visit in the past. The demo office now
  records the day its data was built, and the first request on a new day rebuilds it. Tested.
- *The booking message said "today" using the browser's UTC date,* so evening demos in the US
  showed a day name instead. It now uses the server's answer.
- Renamed the first screen to "Morning huddle". The huddle is a meeting offices already have,
  which is the point of judgment call 3.

**Stats checked.** The first plan said "$500K–$1M per office", "about 1 in 5 has a printer" and
"Dentrix runs at about 100K locations". Checked against sources: Dentrix reports more than
48,000 practices, the ADA survey says 17% of dentists use a printer, and the unscheduled-treatment
figure is Henry Schein One's "hundreds of thousands per provider". "Half of accepted cases get
completed" had no source and was removed. Sources are listed in PLAN.md.

## Sun Dec 20: renamed ReadyChair to RayOS
"ReadyChair" named phase 1 only, a chair that's ready. The pitch is a full PMS, so the name
should fit phase 3. RayOS sits with SprintRay's own naming (RayWare). Considered InstaBook: it
says "book it now" well but reads like a consumer app and names one feature, not the system.
Internal names (`booked_by_readychair`, `READYCHAIR_*` env vars, the database file) were kept to
avoid breaking code and data for no visible gain.

## Next entries
Add what you change, what Claude got wrong, and what you decided against.
