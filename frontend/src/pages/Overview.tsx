import { useCallback, useEffect, useState } from "react";
import { api, type Overview as H, type Match } from "../api";
import { day, longDay, money, plainProcedure, time } from "../fmt";
import { Timeline } from "../components/Timeline";
import { OfferPanel } from "../components/OfferPanel";
import { useToast } from "../components/Toast";

export function Overview() {
  const [h, setH] = useState<H | null>(null);
  const [open, setOpen] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const toast = useToast();
  const load = useCallback(() => api.overview().then(setH).catch((e) => setError(e.message)), []);
  useEffect(() => { load(); }, [load]);

  if (error) return <p className="p-10 text-short">Couldn't load the huddle list: {error}</p>;
  if (!h) return <p className="p-10 text-ink-soft">Building today's huddle list…</p>;

  const pending = h.matches.filter((m) => !m.offer_outcome);
  const today = pending.filter((m) => m.same_day);
  const later = pending.filter((m) => !m.same_day);
  const handled = h.matches.filter((m) => m.offer_outcome);
  const laterValue = later.reduce((a, m) => a + m.procedure.fee, 0);

  return (
    <div className="mx-auto max-w-6xl px-6 py-10 lg:px-10">
      <header className="max-w-3xl">
        <p className="text-sm text-ink-soft">{h.office.name}, morning huddle for {longDay(h.date)}</p>
        <h1 className="mt-3 text-[2.6rem] font-semibold leading-[1.1] tracking-tight text-scrub">
          {today.length > 0
            ? `${today.length} patients on today's schedule can finish their treatment before they leave.`
            : "Nobody on today's schedule can finish treatment today."}
        </h1>
        <p className="mt-4 text-lg text-ink-soft">
          That's {money(today.reduce((a, m) => a + m.procedure.fee, 0))} of diagnosed work that has been waiting.
          {later.length > 0 && ` ${later.length} more can leave with a booked date when the chair, dentist, printer and resin are all ready (${money(laterValue)}).`}
        </p>
      </header>

      {h.summary.booked > 0 && (
        <p className="mt-6 inline-block rounded-md bg-ready-soft px-3 py-2 text-sm text-ready">
          Booked so far today: {h.summary.booked} {h.summary.booked === 1 ? "treatment" : "treatments"}, {money(h.summary.booked_value)}.
        </p>
      )}

      <Section title="Can finish today" hint="Planned so no two offers share a dentist, chair, printer or resin.">
        {today.map((m) => <Row key={m.treatment_item_id} m={m} onOpen={() => setOpen(m.treatment_item_id)} />)}
        {today.length === 0 && <Empty text="Every same-day opening has been offered. Check the dates below." />}
      </Section>

      <Section title="Book before they leave" hint="Today doesn't fit, so these show the next dates when everything is ready.">
        {later.map((m) => <Row key={m.treatment_item_id} m={m} onOpen={() => setOpen(m.treatment_item_id)} />)}
        {later.length === 0 && <Empty text="Nothing left to book." />}
      </Section>

      {handled.length > 0 && (
        <Section title="Handled this morning">
          {handled.map((m) => <Row key={m.treatment_item_id} m={m} onOpen={() => {}} />)}
        </Section>
      )}

      {open !== null && (
        <OfferPanel itemId={open} onClose={() => setOpen(null)} onDone={(msg) => { setOpen(null); toast(msg); load(); }} />
      )}
    </div>
  );
}

function Section({ title, hint, children }: { title: string; hint?: string; children: React.ReactNode }) {
  return (
    <section className="mt-12">
      <div className="flex flex-wrap items-baseline justify-between gap-2 border-b-2 border-scrub pb-2">
        <h2 className="text-xl font-semibold text-scrub">{title}</h2>
        {hint && <p className="text-sm text-ink-soft">{hint}</p>}
      </div>
      <ul className="divide-y divide-line">{children}</ul>
    </section>
  );
}

function Empty({ text }: { text: string }) {
  return <li className="py-6 text-ink-soft">{text}</li>;
}

function Row({ m, onOpen }: { m: Match; onOpen: () => void }) {
  const what = `${plainProcedure(m.procedure.code, m.procedure.name)}${m.procedure.tooth ? ` #${m.procedure.tooth}` : ""}`;
  const done = m.offer_outcome;
  return (
    <li className="grid grid-cols-1 items-center gap-x-6 gap-y-3 py-5 md:grid-cols-[1.3fr_1fr_1.6fr_auto]">
      <div>
        <p className="font-semibold">{m.patient.name}</p>
        <p className="text-sm text-ink-soft">{m.visit ? `${m.visit.kind.split(" (")[0]}, ${time(m.visit.start)}` : ""}</p>
      </div>
      <div>
        <p className="font-medium">{what}</p>
        <p className="text-sm text-ink-soft">Patient pays {money(m.estimate.patient_pays)} of {money(m.procedure.fee)}</p>
      </div>
      <div className="min-w-0">
        {done === "booked_today" || done === "booked_later" ? (
          <p className="text-sm text-ready">Booked {m.booked ? `${day(m.booked.start)}, ${time(m.booked.start)} with ${m.booked.provider}` : ""}</p>
        ) : done === "declined" ? (
          <p className="text-sm text-ink-soft">Not ready to book. Follow up later.</p>
        ) : m.same_day ? (
          <Timeline match={m} slot={m.same_day} compact />
        ) : m.later_slots.length ? (
          <p className="text-sm">
            Next ready: <span className="font-medium">{day(m.later_slots[0].start)}, {time(m.later_slots[0].start)}</span>
            {m.why_not_today[0] && <span className="block text-ink-soft">Not today: {m.why_not_today[0].toLowerCase()}</span>}
          </p>
        ) : (
          <p className="text-sm text-short">No ready date: {(m.why_no_later[0] ?? "nothing open").toLowerCase()}</p>
        )}
        {!done && m.tags.filter((t) => t.kind !== "waiting").length > 0 && (
          <p className="mt-1.5 flex flex-wrap gap-1.5">
            {m.tags.filter((t) => t.kind !== "waiting").map((t) => (
              <span key={t.text} className={`rounded px-1.5 py-0.5 text-xs ${t.kind === "alert" ? "bg-short-soft text-short" : "bg-resin-soft text-resin-deep"}`}>{t.text}</span>
            ))}
          </p>
        )}
      </div>
      {!done && (
        <button onClick={onOpen} className={`justify-self-start rounded-md px-4 py-2 text-sm font-medium md:justify-self-end ${m.same_day ? "bg-scrub text-white hover:bg-scrub-deep" : "border border-scrub text-scrub hover:bg-scrub-soft"}`}>
          {m.same_day ? `Offer ${time(m.same_day.start)}` : "Offer a date"}
        </button>
      )}
    </li>
  );
}
