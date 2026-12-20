export type Slot = {
  treatment_item_id: number;
  start: string;
  end: string;
  provider_name: string;
  operatory_name: string;
  printer_name: string | null;
  print_start: string | null;
  print_end: string | null;
  ready_at: string | null;
  material_name: string | null;
  material_ml: number;
  resin_left_after_ml: number | null;
};

export type Match = {
  treatment_item_id: number;
  status: string;
  patient: { id: number; name: string; phone: string; alerts: string };
  visit: { start: string; end: string; kind: string; provider: string } | null;
  procedure: { code: string; name: string; tooth: string | null; fee: number; chair_minutes: number; printable: boolean };
  diagnosed_on: string;
  days_waiting: number;
  note: string;
  estimate: { fee: number; insurance_pays: number; patient_pays: number; plan: string | null; benefits_remaining: number };
  tags: { kind: "benefits" | "waiting" | "alert"; text: string }[];
  same_day: Slot | null;
  why_not_today: string[];
  later_slots: Slot[];
  why_no_later: string[];
  offer_outcome?: "booked_today" | "booked_later" | "declined" | null;
  booked?: { start: string; end: string; provider: string; operatory: string };
};

export type Overview = {
  date: string;
  office: { name: string; city: string };
  summary: {
    patients_today: number; matches: number; same_day: number; same_day_value: number;
    total_value: number; booked: number; booked_value: number;
  };
  matches: Match[];
};

export type Forecast = {
  material_id: number; sku: string; name: string; on_hand_ml: number; reorder_point_ml: number; auto_order: boolean;
  reserved_14d_ml: number; status: "ok" | "reorder" | "shortage"; shortage_on: string | null;
  reorder_by: string | null; suggested_bottles: number; bottle_ml: number; bottle_price: number;
  days: { date: string; use_ml: number; end_ml: number }[];
};

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(path, { headers: { "Content-Type": "application/json" }, ...init });
  if (!r.ok) {
    let msg = `Request failed (${r.status})`;
    try {
      const body = await r.json();
      const d = body.detail;
      msg = typeof d === "string" ? d : d?.message ? [d.message, ...(d.reasons ?? [])].join(". ") : msg;
    } catch { /* keep default */ }
    throw new Error(msg);
  }
  return r.json();
}

export const api = {
  overview: () => req<Overview>("/api/huddle"),
  options: (id: number) => req<Match>(`/api/treatment/${id}/options`),
  script: (id: number) => req<{ script: string; source: "ai" | "template"; note?: string }>(`/api/treatment/${id}/script`, { method: "POST" }),
  book: (id: number, start: string) => req<{ outcome: string; auto_ordered: string[] }>(`/api/treatment/${id}/book`, { method: "POST", body: JSON.stringify({ start }) }),
  decline: (id: number) => req(`/api/treatment/${id}/decline`, { method: "POST" }),
  schedule: (day?: string) => req<any>(`/api/schedule${day ? `?day=${day}` : ""}`),
  patients: (q = "") => req<any[]>(`/api/patients?q=${encodeURIComponent(q)}`),
  patient: (id: number) => req<any>(`/api/patients/${id}`),
  inventory: () => req<Forecast[]>("/api/inventory"),
  order: (id: number, bottles: number) => req<Forecast>(`/api/inventory/${id}/order?bottles=${bottles}`, { method: "POST" }),
  updateMaterial: (id: number, body: { auto_order?: boolean; reorder_point_ml?: number }) =>
    req<{ auto_ordered: string[] }>(`/api/inventory/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
  dashboard: () => req<any>("/api/dashboard"),
  fleet: () => req<any>("/api/fleet"),
  reset: () => req("/api/reset", { method: "POST" }),
};
