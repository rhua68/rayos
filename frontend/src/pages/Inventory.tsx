import { useEffect, useState } from "react";
import { api, type Forecast } from "../api";
import { day, money } from "../fmt";
import { useToast } from "../components/Toast";

export function Inventory() {
  const [rows, setRows] = useState<Forecast[] | null>(null);
  const toast = useToast();
  const load = () => api.inventory().then(setRows);
  useEffect(() => { load(); }, []);
  const update = async (id: number, body: { auto_order?: boolean; reorder_point_ml?: number }) => {
    const r = await api.updateMaterial(id, body);
    r.auto_ordered.forEach((msg) => toast(msg));
    load();
  };
  if (!rows) return <p className="p-10 text-ink-soft">Loading materials…</p>;

  return (
    <div className="mx-auto max-w-5xl px-6 py-10 lg:px-10">
      <h1 className="text-3xl font-semibold text-scrub">Printing materials</h1>
      <p className="mt-2 max-w-2xl text-ink-soft">
        Every booked print reserves its resin. A date is only offered when the resin is on the shelf after
        everything already reserved, so nobody is booked for a crown the printer can't make.
      </p>
      <ul className="mt-8 space-y-4">
        {rows.map((f) => (
          <li key={f.material_id} className="grid items-center gap-6 rounded-md border border-line bg-white p-5 md:grid-cols-[84px_1fr_1.3fr_auto]">
            <Bottle f={f} />
            <div>
              <p className="text-lg font-semibold">{f.name}</p>
              <p className="text-sm text-ink-soft">{f.on_hand_ml.toLocaleString()} mL on hand, {f.reserved_14d_ml.toLocaleString()} mL reserved for the next 3 weeks</p>
              <p className={`mt-2 text-sm font-medium ${f.status === "shortage" ? "text-short" : f.status === "reorder" ? "text-resin-deep" : "text-ready"}`}>
                {f.status === "shortage" && `Runs out ${day(f.shortage_on!)}. Order by ${day(f.reorder_by!)} to keep every booking.`}
                {f.status === "reorder" && `Drops below the reorder point. Order by ${day(f.reorder_by!)}.`}
                {f.status === "ok" && "Enough for every booking in the next 3 weeks."}
              </p>
              <div className="mt-3 flex flex-wrap items-center gap-x-2 gap-y-1 text-sm">
                <label className="inline-flex cursor-pointer items-center gap-2">
                  <input type="checkbox" className="h-4 w-4 accent-scrub" checked={f.auto_order}
                    onChange={(e) => update(f.material_id, { auto_order: e.target.checked })} />
                  Auto-order from SprintRay below
                </label>
                <input type="number" min={0} step={50} defaultValue={f.reorder_point_ml} key={f.reorder_point_ml}
                  aria-label={`Reorder point for ${f.name}, in mL`}
                  className="w-20 rounded border border-line px-2 py-0.5 text-right"
                  onBlur={(e) => {
                    const v = Number(e.target.value);
                    if (e.target.value !== "" && v >= 0 && v !== f.reorder_point_ml) update(f.material_id, { reorder_point_ml: v });
                  }} />
                <span className="text-ink-soft">mL</span>
              </div>
            </div>
            <Spark f={f} />
            <div className="md:text-right">
              {f.suggested_bottles > 0 ? (
                <button
                  onClick={async () => { await api.order(f.material_id, f.suggested_bottles); toast(`Ordered ${f.suggested_bottles} ${f.suggested_bottles === 1 ? "bottle" : "bottles"} of ${f.name.toLowerCase()}. In the demo it arrives right away.`); load(); }}
                  className="rounded-md bg-scrub px-4 py-2 text-sm font-medium text-white hover:bg-scrub-deep">
                  Order {f.suggested_bottles} from SprintRay
                </button>
              ) : <span className="text-sm text-ink-soft">No order needed</span>}
              {f.suggested_bottles > 0 && <p className="mt-1 text-xs text-ink-soft">{money(f.suggested_bottles * f.bottle_price)}, {f.bottle_ml} mL each</p>}
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}

/** A resin bottle: amber is free stock, hatched is already reserved by booked prints. */
function Bottle({ f }: { f: Forecast }) {
  const cap = Math.max(f.on_hand_ml, f.bottle_ml);
  const onHand = f.on_hand_ml / cap;
  const reserved = Math.min(f.reserved_14d_ml, f.on_hand_ml) / cap;
  const H = 84, top = 18;
  const body = H - top;
  return (
    <svg width="64" height={H + 4} viewBox={`0 0 64 ${H + 4}`} role="img" aria-label={`${f.on_hand_ml} mL on hand, ${f.reserved_14d_ml} mL reserved`}>
      <defs>
        <pattern id={`h${f.material_id}`} width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <rect width="6" height="6" fill="#FBEFD9" /><line x1="0" y1="0" x2="0" y2="6" stroke="#D9901A" strokeWidth="3" />
        </pattern>
        <clipPath id={`c${f.material_id}`}><rect x="8" y={top} width="48" height={body} rx="7" /></clipPath>
      </defs>
      <rect x="22" y="2" width="20" height="12" rx="2" fill="#0E4A4B" />
      <g clipPath={`url(#c${f.material_id})`}>
        <rect x="8" y={top} width="48" height={body} fill="#fff" />
        <rect x="8" y={top + body * (1 - onHand)} width="48" height={body * onHand} fill="#D9901A" />
        <rect x="8" y={top + body * (1 - reserved)} width="48" height={body * reserved} fill={`url(#h${f.material_id})`} />
      </g>
      <rect x="8" y={top} width="48" height={body} rx="7" fill="none" stroke="#0E4A4B" strokeWidth="2" />
    </svg>
  );
}

/** Balance over the next 3 weeks if nothing is reordered. */
function Spark({ f }: { f: Forecast }) {
  const W = 260, H = 70, pad = 4;
  const vals = [f.on_hand_ml, ...f.days.map((d) => d.end_ml)];
  const max = Math.max(...vals, f.reorder_point_ml) * 1.05;
  const min = Math.min(...vals, 0);
  const x = (i: number) => pad + (i / (vals.length - 1)) * (W - 2 * pad);
  const y = (v: number) => pad + (1 - (v - min) / (max - min)) * (H - 2 * pad);
  const pts = vals.map((v, i) => `${x(i)},${y(v)}`).join(" ");
  return (
    <figure>
      <svg viewBox={`0 0 ${W} ${H}`} className="h-[70px] w-full" role="img" aria-label="Projected resin over the next three weeks">
        <line x1={pad} x2={W - pad} y1={y(f.reorder_point_ml)} y2={y(f.reorder_point_ml)} stroke="#D9901A" strokeDasharray="4 4" />
        {min < 0 && <rect x={pad} y={y(0)} width={W - 2 * pad} height={H - pad - y(0)} fill="#F7E1E4" />}
        <line x1={pad} x2={W - pad} y1={y(0)} y2={y(0)} stroke="#DCE3E1" />
        <polyline points={pts} fill="none" stroke="#0E4A4B" strokeWidth="2" />
      </svg>
      <figcaption className="flex justify-between text-[11px] text-ink-soft"><span>Today</span><span>Dashed line: reorder point</span><span>{day(f.days[f.days.length - 1].date)}</span></figcaption>
    </figure>
  );
}
