# Build log

How ReadyChair was built, the decisions made along the way, and the mistakes caught.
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

## Next entries
Add what you change, what Claude got wrong, and what you decided against.
