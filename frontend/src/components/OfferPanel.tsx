import { useEffect, useState } from "react";
import { X, Sparkles, FileText } from "lucide-react";
import { api, type Match, type Slot } from "../api";
import { day, longDay, money, plainProcedure, time } from "../fmt";
import { Timeline } from "./Timeline";

type Props = { itemId: number; onClose: () => void; onDone: (message: string) => void };

export function OfferPanel({ itemId, onClose, onDone }: Props) {
  const [m, setM] = useState<Match | null>(null);
  const [script, setScript] = useState<{ script: string; source: string; note?: string } | null>(null);
  const [pick, setPick] = useState<Slot | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setM(null); setScript(null); setError(null);
    api.options(itemId).then((x) => { setM(x); setPick(x.same_day ?? x.later_slots[0] ?? null); }).catch((e) => setError(e.message));
    api.script(itemId).then(setScript).catch(() => setScript(null));
  }, [itemId]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  const bookIt = async () => {
    if (!m || !pick) return;
    setBusy(true); setError(null);
    try {
      await api.book(m.treatment_item_id, pick.start);
      const what = plainProcedure(m.procedure.code, m.procedure.name);
      const isToday = pick.start.slice(0, 10) === new Date().toISOString().slice(0, 10) && m.same_day?.start === pick.start;
      onDone(`Booked ${m.patient.name.split(" ")[0]}'s ${what.toLowerCase()} for ${isToday ? "today" : day(pick.start)} at ${time(pick.start)}. Resin reserved.`);
    } catch (e: any) { setError(e.message); } finally { setBusy(false); }
  };

  const declineIt = async () => {
    if (!m) return;
    setBusy(true);
    try { await api.decline(m.treatment_item_id); onDone(`Marked ${m.patient.name.split(" ")[0]} as not ready to book.`); }
    catch (e: any) { setError(e.message); } finally { setBusy(false); }
  };

  return (
    <div className="fixed inset-0 z-30 flex justify-end" role="dialog" aria-modal="true" aria-label="Offer">
      <button className="absolute inset-0 bg-scrub-deep/30" onClick={onClose} aria-label="Close" />
      <aside className="relative h-full w-full max-w-xl overflow-y-auto bg-white shadow-2xl">
        <div className="sticky top-0 z-10 flex items-center justify-between border-b border-line bg-white px-6 py-4">
          <h2 className="text-lg font-semibold">{m ? m.patient.name : "Loading"}</h2>
          <button onClick={onClose} className="rounded p-1 text-ink-soft hover:bg-porcelain" aria-label="Close"><X size={20} /></button>
        </div>
        {error && <p className="mx-6 mt-4 rounded-md bg-short-soft px-3 py-2 text-sm text-short">{error}</p>}
        {m && (
          <div className="space-y-7 px-6 py-6">
            <section>
              <p className="text-2xl font-semibold leading-tight">
                {plainProcedure(m.procedure.code, m.procedure.name)}{m.procedure.tooth ? ` on #${m.procedure.tooth}` : ""}
              </p>
              <p className="mt-1 text-sm text-ink-soft">
                {m.procedure.code}, diagnosed {longDay(m.diagnosed_on)}
                {m.visit ? `. Here today for ${m.visit.kind.split(" (")[0].toLowerCase()} at ${time(m.visit.start)}.` : "."}
              </p>
              {m.note && <p className="mt-3 border-l-2 border-line pl-3 text-sm text-ink-soft">{m.note}</p>}
              {m.tags.length > 0 && (
                <ul className="mt-3 flex flex-wrap gap-2">
                  {m.tags.map((t) => (
                    <li key={t.text} className={`rounded px-2 py-0.5 text-xs ${t.kind === "alert" ? "bg-short-soft text-short" : t.kind === "benefits" ? "bg-resin-soft text-resin-deep" : "bg-porcelain text-ink-soft"}`}>{t.text}</li>
                  ))}
                </ul>
              )}
            </section>

            <section>
              <h3 className="text-sm font-semibold text-scrub">Cost</h3>
              <dl className="mt-2 grid grid-cols-3 gap-px overflow-hidden rounded-md border border-line bg-line text-sm">
                <div className="bg-white p-3"><dt className="text-ink-soft">Office fee</dt><dd className="mt-1 font-medium">{money(m.estimate.fee)}</dd></div>
                <div className="bg-white p-3"><dt className="text-ink-soft">{m.estimate.plan ?? "No insurance"}</dt><dd className="mt-1 font-medium">−{money(m.estimate.insurance_pays)}</dd></div>
                <div className="bg-white p-3"><dt className="text-ink-soft">Patient pays</dt><dd className="mt-1 text-lg font-semibold">{money(m.estimate.patient_pays)}</dd></div>
              </dl>
            </section>

            <section>
              <h3 className="text-sm font-semibold text-scrub">{m.same_day ? "Finish it today" : "Book a date with everything ready"}</h3>
              {m.same_day ? (
                <div className="mt-3 rounded-md border border-line p-4">
                  <Timeline match={m} slot={m.same_day} />
                  <ReadyList slot={m.same_day} />
                </div>
              ) : (
                <>
                  {m.why_not_today.length > 0 && <p className="mt-1 text-sm text-ink-soft">Not today: {m.why_not_today.join(", ").toLowerCase()}.</p>}
                  {m.later_slots.length === 0 && (
                    <p className="mt-3 rounded-md bg-short-soft px-3 py-2 text-sm text-short">
                      No date in the next three weeks has everything ready{m.why_no_later[0] ? `: ${m.why_no_later[0].toLowerCase()}` : ""}. Check inventory.
                    </p>
                  )}
                  <fieldset className="mt-3 space-y-2">
                    <legend className="sr-only">Choose a date</legend>
                    {m.later_slots.map((s) => (
                      <label key={s.start} className={`block cursor-pointer rounded-md border p-4 ${pick?.start === s.start ? "border-scrub ring-1 ring-scrub" : "border-line hover:border-ink-soft"}`}>
                        <input type="radio" name="slot" className="sr-only" checked={pick?.start === s.start} onChange={() => setPick(s)} />
                        <span className="flex items-baseline justify-between">
                          <span className="font-medium">{day(s.start)}, {time(s.start)}</span>
                          <span className="text-sm text-ink-soft">{s.provider_name}, {s.operatory_name}</span>
                        </span>
                        <ReadyList slot={s} />
                      </label>
                    ))}
                  </fieldset>
                </>
              )}
            </section>

            <section>
              <h3 className="flex items-center gap-2 text-sm font-semibold text-scrub">
                What to say
                {script && (script.source === "ai"
                  ? <span className="inline-flex items-center gap-1 text-xs font-normal text-ink-soft"><Sparkles size={12} /> Written by Claude, checked against the numbers above</span>
                  : <span className="inline-flex items-center gap-1 text-xs font-normal text-ink-soft"><FileText size={12} /> Standard script</span>)}
              </h3>
              <p className="mt-2 rounded-md bg-porcelain p-4 text-[15px] leading-relaxed">{script ? script.script : "Writing the script…"}</p>
              {script?.note && <p className="mt-1 text-xs text-ink-soft">{script.note}</p>}
            </section>

            <div className="flex flex-wrap gap-3 border-t border-line pt-5">
              <button disabled={!pick || busy} onClick={bookIt}
                className="rounded-md bg-scrub px-4 py-2.5 font-medium text-white hover:bg-scrub-deep disabled:opacity-40">
                {pick ? (m.same_day && pick.start === m.same_day.start ? `Book today at ${time(pick.start)}` : `Book ${day(pick.start)}, ${time(pick.start)}`) : "No time available"}
              </button>
              <button disabled={busy} onClick={declineIt} className="rounded-md border border-line px-4 py-2.5 font-medium text-ink-soft hover:bg-porcelain">
                Patient isn't ready
              </button>
            </div>
          </div>
        )}
      </aside>
    </div>
  );
}

function ReadyList({ slot }: { slot: Slot }) {
  const items = [
    `${slot.provider_name} in ${slot.operatory_name}`,
    slot.printer_name && slot.print_start ? `${slot.printer_name} prints at ${time(slot.print_start)}, ready by ${time(slot.ready_at!)}` : null,
    slot.material_name ? `${slot.material_ml} mL ${slot.material_name.toLowerCase()} reserved, ${slot.resin_left_after_ml} mL left that day` : null,
  ].filter(Boolean) as string[];
  return (
    <ul className="mt-3 space-y-1 text-sm">
      {items.map((t) => (
        <li key={t} className="flex gap-2"><span className="mt-1.5 h-2 w-2 flex-none rounded-full bg-ready" aria-hidden />{t}</li>
      ))}
    </ul>
  );
}
