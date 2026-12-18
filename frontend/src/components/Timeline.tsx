import type { Match, Slot } from "../api";
import { minutesOfDay, time } from "../fmt";

/** One offer as a strip of time: their current visit, then the chair block with the
 *  printer's part (print, then wash and cure) inside it, ending when the work is seated. */
export function Timeline({ match, slot, compact = false }: { match: Match; slot: Slot; compact?: boolean }) {
  const visit = match.visit;
  const s = minutesOfDay(slot.start);
  const e = minutesOfDay(slot.end);
  const from = Math.min(visit ? minutesOfDay(visit.start) : s, s) - 10;
  const to = e + 10;
  const span = to - from;
  const pct = (m: number) => `${((m - from) / span) * 100}%`;
  const w = (a: number, b: number) => `${((b - a) / span) * 100}%`;
  const ps = slot.print_start ? minutesOfDay(slot.print_start) : null;
  const pe = slot.print_end ? minutesOfDay(slot.print_end) : null;
  const ready = slot.ready_at ? minutesOfDay(slot.ready_at) : null;
  const seat = e; // seating happens at the end of the chair block
  const h = compact ? "h-7" : "h-10";

  return (
    <div className="w-full">
      <div className={`relative ${h} rounded-md bg-porcelain`}>
        {visit && (
          <div
            className="absolute inset-y-1 rounded bg-line/80 px-2 flex items-center text-[11px] text-ink-soft whitespace-nowrap overflow-hidden"
            style={{ left: pct(minutesOfDay(visit.start)), width: w(minutesOfDay(visit.start), minutesOfDay(visit.end)) }}
            title={`${visit.kind}, ${time(visit.start)}–${time(visit.end)}`}
          >
            {compact ? "" : visit.kind.split(" (")[0]}
          </div>
        )}
        <div
          className="absolute inset-y-0.5 rounded border-2 border-scrub bg-white"
          style={{ left: pct(s), width: w(s, e) }}
          title={`${slot.provider_name}, ${slot.operatory_name}, ${time(slot.start)}–${time(slot.end)}`}
        />
        {ps !== null && pe !== null && (
          <>
            <div className="absolute inset-y-2 rounded-sm bg-resin" style={{ left: pct(ps), width: w(ps, pe) }}
                 title={`Print on ${slot.printer_name}, ${time(slot.print_start!)}–${time(slot.print_end!)}`} />
            {ready !== null && (
              <div className="absolute inset-y-2 rounded-sm bg-resin/35" style={{ left: pct(pe), width: w(pe, ready) }}
                   title="Wash and cure" />
            )}
          </>
        )}
        <div className="absolute inset-y-2 w-1 rounded-sm bg-ready" style={{ left: `calc(${pct(seat)} - 6px)` }} title="Seat" />
      </div>
      {!compact && (
        <div className="relative h-4 mt-1 text-[11px] text-ink-soft">
          <span className="absolute -translate-x-1/2" style={{ left: pct(s) }}>{time(slot.start)}</span>
          {ps !== null && <span className="absolute -translate-x-1/2 text-resin-deep" style={{ left: pct(ps) }}>print</span>}
          <span className="absolute -translate-x-full whitespace-nowrap" style={{ left: pct(e) }}>{time(slot.end)}</span>
        </div>
      )}
    </div>
  );
}
