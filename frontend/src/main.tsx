import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter, NavLink, Route, Routes } from "react-router-dom";
import { CalendarDays, Factory, FlaskConical, Sunrise, Users } from "lucide-react";
import "./index.css";
import { ToastProvider } from "./components/Toast";
import { Overview } from "./pages/Overview";
import { Schedule } from "./pages/Schedule";
import { Patients, PatientDetail } from "./pages/Patients";
import { Inventory } from "./pages/Inventory";
import { Fleet } from "./pages/Fleet";
import { api } from "./api";

const NAV = [
  { to: "/", label: "Morning huddle", icon: Sunrise, end: true },
  { to: "/schedule", label: "Schedule", icon: CalendarDays },
  { to: "/patients", label: "Patients", icon: Users },
  { to: "/inventory", label: "Materials", icon: FlaskConical },
];

function Shell() {
  const link = ({ isActive }: { isActive: boolean }) =>
    `flex items-center gap-3 rounded-md px-3 py-2 text-[15px] ${isActive ? "bg-white/10 text-white" : "text-scrub-soft/80 hover:bg-white/5 hover:text-white"}`;
  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[232px_1fr]">
      <div className="bg-scrub">
      <nav className="flex flex-col px-4 py-5 text-white lg:sticky lg:top-0 lg:h-screen" aria-label="Main">
        <div className="flex items-center gap-2.5 px-2">
          <svg width="28" height="28" viewBox="0 0 32 32" aria-hidden><rect width="32" height="32" rx="7" fill="#0A3738" /><path d="M9 22V10h7a4 4 0 0 1 0 8h-7m7 0 5 4" stroke="#D9901A" strokeWidth="3" fill="none" strokeLinecap="round" strokeLinejoin="round" /></svg>
          <span className="text-lg font-semibold tracking-tight">ReadyChair</span>
        </div>
        <div className="mt-8 flex flex-row flex-wrap gap-1 lg:flex-col">
          {NAV.map(({ to, label, icon: Icon, end }) => (
            <NavLink key={to} to={to} end={end} className={link}><Icon size={18} />{label}</NavLink>
          ))}
        </div>
        <div className="mt-8 border-t border-white/10 pt-4 lg:mt-auto">
          <p className="px-3 text-xs text-scrub-soft/60">For SprintRay</p>
          <NavLink to="/fleet" className={link}><Factory size={18} />Fleet view</NavLink>
          <button
            onClick={async () => { await api.reset(); window.location.href = "/"; }}
            className="mt-4 px-3 text-left text-xs text-scrub-soft/60 underline-offset-2 hover:text-white hover:underline"
          >
            Reset demo data
          </button>
        </div>
      </nav>
      </div>
      <main className="min-w-0">
        <Routes>
          <Route path="/" element={<Overview />} />
          <Route path="/schedule" element={<Schedule />} />
          <Route path="/patients" element={<Patients />} />
          <Route path="/patients/:id" element={<PatientDetail />} />
          <Route path="/inventory" element={<Inventory />} />
          <Route path="/fleet" element={<Fleet />} />
        </Routes>
      </main>
    </div>
  );
}

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <BrowserRouter>
      <ToastProvider><Shell /></ToastProvider>
    </BrowserRouter>
  </React.StrictMode>,
);
