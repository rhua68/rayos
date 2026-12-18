import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { day, longDay, minutesOfDay, time } from "../fmt";

const START = 8 * 60;
const END = 17 * 60 + 60; // show the evening print queue too
const PX = 1.15;

export function Schedule() {
  const [d, setD] = useState<string | undefined>();
  const [data, setData] = useState<any>(null);
  useEffect(() => { api.schedule(d).then(setData); }, [d]);
  if (!data) return <p className="p-10 text-ink-soft">Loading the schedule…</p>;

  const lanes = [
    ...data.operatories.map((o: any) => ({ key: `op${o.id}`, title: o.name, kind: "op", id: o.id })),
    ...data.printers.map((p: any) => ({ key: `pr${p.id}`, title: p.name, sub: p.model, kind: "printer", id: p.id })),
  ];
  const top = (iso: string) => (minutesOfDay(iso) - START) * PX;
  const height = (a: string, b: string) => Math.max((minutesOfDay(b) - minutesOfDay(a)) * PX - 2, 10);
  const hours = Array.from({ length: (END - START) / 60 + 1 }, (_, i) => START / 60 + i);

  return (
    <div className="px-6 py-10 lg:px-10">
      <h1 className="text-3xl font-semibold text-scrub">{longDay(data.date)}</h1>
      <p className="mt-2 text-ink-soft">Chairs on the left, printers on the right. Outlined in amber: booked by ReadyChair.</p>
      <div className="mt-5 flex gap-1.5 overflow-x-auto pb-2" role="tablist" aria-label="Day">
        {data.days.map((x: string) => (
          <button key={x} role="tab" aria-selected={x === data.date} onClick={() => setD(x)}
            className={`whitespace-nowrap rounded-md px-3 py-1.5 text-sm ${x === data.date ? "bg-scrub text-white" : "bg-white text-ink-soft hover:text-ink"}`}>
            {day(x)}
          </button>
        ))}
      </div>

      <div className="mt-4 overflow-x-auto rounded-md border border-line bg-white">
        <div className="grid min-w-[900px]" style={{ gridTemplateColumns: `56px repeat(${lanes.length}, minmax(130px, 1fr))` }}>
          <div className="border-b border-line" />
          {lanes.map((l) => (
            <div key={l.key} className={`border-b border-l border-line px-3 py-2 ${l.kind === "printer" ? "bg-resin-soft" : ""}`}>
              <p className="font-semibold">{l.title}</p>
              <p className="text-xs text-ink-soft">{l.kind === "printer" ? l.sub : "Chair"}</p>
            </div>
          ))}
          <div className="relative" style={{ height: (END - START) * PX }}>
            {hours.map((h) => (
              <span key={h} className="absolute right-2 -translate-y-1/2 text-[11px] text-ink-soft" style={{ top: (h * 60 - START) * PX }}>
                {h > 12 ? h - 12 : h}{h >= 12 ? "p" : "a"}
              </span>
            ))}
          </div>
          {lanes.map((l) => (
            <div key={l.key} className={`relative border-l border-line ${l.kind === "printer" ? "bg-resin-soft/40" : ""}`} style={{ height: (END - START) * PX }}>
              {hours.map((h) => <div key={h} className="absolute inset-x-0 border-t border-line/70" style={{ top: (h * 60 - START) * PX }} />)}
              <div className="absolute inset-x-0 bg-porcelain/70" style={{ top: (17 * 60 - START) * PX, bottom: 0 }} aria-hidden />
              {l.kind === "op" && data.appointments.filter((a: any) => a.operatory_id === l.id).map((a: any) => (
                <Link key={a.id} to={`/patients/${a.patient_id}`}
                  className={`absolute inset-x-1 overflow-hidden rounded px-2 py-1 text-xs leading-tight ${a.booked_by_readychair ? "border-2 border-resin bg-white" : a.provider_role === "hygienist" ? "bg-scrub-soft" : "bg-porcelain border border-line"}`}
                  style={{ top: top(a.start) + 1, height: height(a.start, a.end) }}
                  title={`${a.patient}: ${a.kind}, ${time(a.start)}–${time(a.end)}, ${a.provider}`}>
                  <span className="block font-semibold text-ink">{a.patient}</span>
                  <span className="block text-ink-soft">{a.kind.split(" (")[0]}</span>
                </Link>
              ))}
              {l.kind === "printer" && data.print_jobs.filter((j: any) => j.printer_id === l.id).map((j: any) => (
                <div key={j.id} className="absolute inset-x-1 overflow-hidden rounded bg-resin px-2 py-0.5 text-[11px] leading-tight text-white"
                  style={{ top: top(j.start) + 1, height: height(j.start, j.end) }}
                  title={`${j.label}: ${time(j.start)}–${time(j.end)}, ${j.ml} mL ${j.material}`}>
                  {j.label}
                </div>
              ))}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
