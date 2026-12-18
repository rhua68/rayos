import { useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Search } from "lucide-react";
import { api } from "../api";
import { day, money, time } from "../fmt";
import { OfferPanel } from "../components/OfferPanel";
import { useToast } from "../components/Toast";

export function Patients() {
  const [q, setQ] = useState("");
  const [rows, setRows] = useState<any[] | null>(null);
  useEffect(() => { const t = setTimeout(() => api.patients(q).then(setRows), 150); return () => clearTimeout(t); }, [q]);
  return (
    <div className="mx-auto max-w-5xl px-6 py-10 lg:px-10">
      <h1 className="text-3xl font-semibold text-scrub">Patients</h1>
      <label className="mt-5 flex max-w-md items-center gap-2 rounded-md border border-line bg-white px-3 py-2">
        <Search size={16} className="text-ink-soft" />
        <span className="sr-only">Search patients</span>
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search by name" className="w-full bg-transparent outline-none" />
      </label>
      <table className="mt-6 w-full text-left text-sm">
        <thead className="border-b-2 border-scrub text-ink-soft">
          <tr><th className="py-2 font-medium">Name</th><th className="font-medium">Insurance</th><th className="text-right font-medium">Unscheduled</th><th className="text-right font-medium">Printable in-house</th></tr>
        </thead>
        <tbody className="divide-y divide-line">
          {(rows ?? []).map((p) => (
            <tr key={p.id} className="hover:bg-white">
              <td className="py-2.5"><Link to={`/patients/${p.id}`} className="font-medium text-ink hover:text-scrub hover:underline">{p.name}</Link></td>
              <td className="text-ink-soft">{p.plan}</td>
              <td className="text-right">{p.unscheduled_value ? money(p.unscheduled_value) : ""}</td>
              <td className="text-right text-resin-deep">{p.printable_unscheduled || ""}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {rows?.length === 0 && <p className="mt-6 text-ink-soft">No patients match "{q}".</p>}
    </div>
  );
}

const UPPER = Array.from({ length: 16 }, (_, i) => String(i + 1));
const LOWER = Array.from({ length: 16 }, (_, i) => String(32 - i));

export function PatientDetail() {
  const { id } = useParams();
  const [p, setP] = useState<any>(null);
  const [open, setOpen] = useState<number | null>(null);
  const toast = useToast();
  const load = () => api.patient(Number(id)).then(setP);
  useEffect(() => { load(); }, [id]);

  const byTooth = useMemo(() => {
    const m: Record<string, any[]> = {};
    for (const t of p?.treatment ?? []) if (t.tooth) (m[t.tooth] ??= []).push(t);
    return m;
  }, [p]);

  if (!p) return <p className="p-10 text-ink-soft">Loading patient…</p>;
  const toothState = (n: string) => {
    const items = byTooth[n] ?? [];
    if (items.some((i) => i.status === "proposed")) return "proposed";
    if (items.some((i) => i.status === "scheduled")) return "scheduled";
    if (items.some((i) => i.status === "completed")) return "completed";
    return "none";
  };
  const style: Record<string, string> = {
    proposed: "border-resin bg-resin-soft text-resin-deep border-2",
    scheduled: "border-scrub bg-scrub-soft text-scrub border-2",
    completed: "border-line bg-line text-ink-soft border",
    none: "border-line bg-white text-ink-soft border",
  };
  const Tooth = ({ n }: { n: string }) => (
    <div className={`flex h-11 items-end justify-center rounded-md pb-1 text-xs ${style[toothState(n)]}`}
      title={(byTooth[n] ?? []).map((i) => `${i.name} (${i.status})`).join("\n") || `Tooth ${n}`}>{n}</div>
  );

  return (
    <div className="mx-auto max-w-5xl px-6 py-10 lg:px-10">
      <Link to="/patients" className="text-sm text-ink-soft hover:text-scrub">Patients</Link>
      <h1 className="mt-2 text-3xl font-semibold text-scrub">{p.name}</h1>
      <p className="mt-1 text-ink-soft">Born {new Date(p.birth_date + "T12:00").toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric" })}. {p.phone}.{p.visit_today ? " In the office today." : ""}</p>
      {p.alerts && <p className="mt-3 inline-block rounded bg-short-soft px-2 py-1 text-sm text-short">{p.alerts}</p>}

      <div className="mt-8 grid gap-8 md:grid-cols-[1fr_260px]">
        <section>
          <h2 className="text-lg font-semibold text-scrub">Tooth chart</h2>
          <div className="mt-3 space-y-2 rounded-md border border-line bg-white p-4">
            <div className="grid grid-cols-16 gap-1" style={{ gridTemplateColumns: "repeat(16, minmax(0,1fr))" }}>{UPPER.map((n) => <Tooth key={n} n={n} />)}</div>
            <div className="grid gap-1" style={{ gridTemplateColumns: "repeat(16, minmax(0,1fr))" }}>{LOWER.map((n) => <Tooth key={n} n={n} />)}</div>
            <p className="flex flex-wrap gap-4 pt-2 text-xs text-ink-soft">
              <span><span className="mr-1 inline-block h-3 w-3 rounded-sm border-2 border-resin bg-resin-soft align-middle" />Diagnosed, not scheduled</span>
              <span><span className="mr-1 inline-block h-3 w-3 rounded-sm border-2 border-scrub bg-scrub-soft align-middle" />Scheduled</span>
              <span><span className="mr-1 inline-block h-3 w-3 rounded-sm bg-line align-middle" />Done</span>
            </p>
          </div>
        </section>
        <section>
          <h2 className="text-lg font-semibold text-scrub">Insurance</h2>
          {p.insurance ? (
            <dl className="mt-3 space-y-2 text-sm">
              <div className="flex justify-between"><dt className="text-ink-soft">Plan</dt><dd>{p.insurance.plan}</dd></div>
              <div className="flex justify-between"><dt className="text-ink-soft">Annual maximum</dt><dd>{money(p.insurance.annual_max)}</dd></div>
              <div className="flex justify-between"><dt className="text-ink-soft">Used this year</dt><dd>{money(p.insurance.used)}</dd></div>
              <div className="flex justify-between font-medium"><dt>Left until Dec 31</dt><dd>{money(p.insurance.remaining)}</dd></div>
              <div className="flex justify-between"><dt className="text-ink-soft">Deductible</dt><dd>{p.insurance.deductible_met ? "Met" : "Not met"}</dd></div>
            </dl>
          ) : <p className="mt-3 text-sm text-ink-soft">No insurance on file.</p>}
        </section>
      </div>

      <section className="mt-10">
        <h2 className="text-lg font-semibold text-scrub">Treatment plan</h2>
        <table className="mt-3 w-full text-left text-sm">
          <thead className="border-b-2 border-scrub text-ink-soft">
            <tr><th className="py-2 font-medium">Procedure</th><th className="font-medium">Tooth</th><th className="font-medium">Diagnosed</th><th className="font-medium">Status</th><th className="text-right font-medium">Patient pays</th><th /></tr>
          </thead>
          <tbody className="divide-y divide-line">
            {p.treatment.map((t: any) => (
              <tr key={t.id}>
                <td className="py-2.5"><span className="font-medium">{t.name}</span> <span className="text-ink-soft">{t.code}</span></td>
                <td>{t.tooth ?? ""}</td>
                <td className="text-ink-soft">{day(t.diagnosed_on)}</td>
                <td>{{ proposed: "Not scheduled", scheduled: "Scheduled", completed: "Done", declined: "Declined" }[t.status as string]}</td>
                <td className="text-right">{t.status === "completed" ? "" : money(t.estimate.patient_pays)}</td>
                <td className="text-right">
                  {t.status === "proposed" && t.printable && (
                    <button onClick={() => setOpen(t.id)} className="rounded-md border border-scrub px-3 py-1 text-xs font-medium text-scrub hover:bg-scrub-soft">Find a time</button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="mt-10">
        <h2 className="text-lg font-semibold text-scrub">Appointments</h2>
        <ul className="mt-3 divide-y divide-line text-sm">
          {p.appointments.map((a: any) => (
            <li key={a.start} className="flex justify-between py-2"><span>{a.kind.split(" (")[0]} with {a.provider}</span><span className="text-ink-soft">{day(a.start)}, {time(a.start)}</span></li>
          ))}
          {p.appointments.length === 0 && <li className="py-2 text-ink-soft">No upcoming appointments.</li>}
        </ul>
      </section>

      {open !== null && <OfferPanel itemId={open} onClose={() => setOpen(null)} onDone={(m) => { setOpen(null); toast(m); load(); }} />}
    </div>
  );
}
