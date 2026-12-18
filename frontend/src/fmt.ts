export const money = (n: number) =>
  n.toLocaleString("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 });

export const time = (iso: string) =>
  new Date(iso).toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit" });

export const day = (iso: string) =>
  new Date(iso.length === 10 ? iso + "T12:00" : iso).toLocaleDateString("en-US", { weekday: "short", month: "short", day: "numeric" });

export const longDay = (iso: string) =>
  new Date(iso.length === 10 ? iso + "T12:00" : iso).toLocaleDateString("en-US", { weekday: "long", month: "long", day: "numeric" });

export const minutesOfDay = (iso: string) => {
  const d = new Date(iso);
  return d.getHours() * 60 + d.getMinutes();
};

export const plainProcedure = (code: string, name: string) =>
  ({ D2740: "Crown", D2962: "Veneer", D9944: "Night guard", D8680: "Retainer" } as Record<string, string>)[code] ??
  name.split(" (")[0];
