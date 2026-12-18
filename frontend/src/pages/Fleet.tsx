import { useEffect, useState } from "react";
import { api } from "../api";
import { day, money } from "../fmt";

export function Fleet() {
  const [f, setF] = useState<any>(null);
  useEffect(() => { api.fleet().then(setF); }, []);
  if (!f) return <p className="p-10 text-ink-soft">Loading the fleet…</p>;
  const s = f.summary;

  return (
    <div className="mx-auto max-w-6xl px-6 py-10 lg:px-10">
      <p className="text-sm text-ink-soft">SprintRay fleet view, {day(f.window.from)} to {day(f.window.to)}</p>
      <h1 className="mt-3 max-w-3xl text-[2.3rem] font-semibold leading-[1.12] tracking-tight text-scrub">
        {s.printers} printers in {s.offices} offices are busy {s.avg_utilization_pct}% of open hours.
        {s.offices_at_risk > 0 && ` ${s.offices_at_risk} will run out of resin before their booked prints.`}
      </h1>
      <p className="mt-4 max-w-2xl text-lg text-ink-soft">
        Every booking in ReadyChair reserves resin, so demand is known weeks ahead. SprintRay can ship before an
        office runs short and help the offices whose printers sit idle.
      </p>

      <section className="mt-12">
        <h2 className="border-b-2 border-scrub pb-2 text-xl font-semibold text-scrub">Resin already booked, next 3 weeks</h2>
        <table className="mt-2 w-full text-left text-sm">
          <thead className="text-ink-soft">
            <tr><th className="py-2 font-medium">Resin</th><th className="text-right font-medium">Reserved</th><th className="text-right font-medium">Offices short</th><th className="text-right font-medium">Bottles to ship</th><th className="text-right font-medium">Order value</th></tr>
          </thead>
          <tbody className="divide-y divide-line">
            {f.demand.map((d: any) => (
              <tr key={d.sku}>
                <td className="py-2.5 font-medium">{d.name}</td>
                <td className="text-right">{(d.demand_ml / 1000).toFixed(1)} L</td>
                <td className={`text-right ${d.offices_short ? "font-medium text-short" : "text-ink-soft"}`}>{d.offices_short || ""}</td>
                <td className="text-right">{d.bottles_to_ship || ""}</td>
                <td className="text-right">{d.order_value ? money(d.order_value) : ""}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="mt-12">
        <h2 className="border-b-2 border-scrub pb-2 text-xl font-semibold text-scrub">Offices</h2>
        <ul className="divide-y divide-line">
          {f.offices.map((o: any) => (
            <li key={o.office_id} className="grid items-center gap-x-6 gap-y-2 py-4 md:grid-cols-[1.4fr_1.2fr_1.6fr]">
              <div>
                <p className="font-semibold">{o.name}{o.is_demo && <span className="ml-2 rounded bg-scrub-soft px-1.5 py-0.5 text-xs font-normal text-scrub">This demo office</span>}</p>
                <p className="text-sm text-ink-soft">{o.city}, {o.printers} {o.printers === 1 ? "printer" : "printers"}</p>
              </div>
              <div>
                <div className="h-2.5 w-full overflow-hidden rounded-full bg-porcelain" role="img" aria-label={`${o.utilization_pct}% printer use`}>
                  <div className={`h-full rounded-full ${o.low_usage ? "bg-ink-soft/40" : "bg-resin"}`} style={{ width: `${Math.min(o.utilization_pct * 1.6, 100)}%` }} />
                </div>
                <p className="mt-1 text-xs text-ink-soft">{o.utilization_pct}% printer use</p>
              </div>
              <div className="text-sm">
                {o.stockouts.map((x: any) => (
                  <p key={x.sku} className="text-short">Out of {x.name.toLowerCase()} {day(x.on)}. Ship by {day(x.reorder_by)}.</p>
                ))}
                {o.low_usage && <p className="text-ink-soft">Printers mostly idle. Offer a same-day workflow session.</p>}
                {!o.stockouts.length && !o.low_usage && <p className="text-ready">Stocked for every booking.</p>}
              </div>
            </li>
          ))}
        </ul>
      </section>
      <p className="mt-8 text-xs text-ink-soft">Other offices here are simulated for the demo.</p>
    </div>
  );
}
