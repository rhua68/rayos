import { createContext, useCallback, useContext, useState } from "react";
import { Check } from "lucide-react";

const Ctx = createContext<(msg: string) => void>(() => {});
export const useToast = () => useContext(Ctx);

export function ToastProvider({ children }: { children: React.ReactNode }) {
  const [msg, setMsg] = useState<string | null>(null);
  const show = useCallback((m: string) => {
    setMsg(m);
    window.setTimeout(() => setMsg((cur) => (cur === m ? null : cur)), 4500);
  }, []);
  return (
    <Ctx.Provider value={show}>
      {children}
      <div aria-live="polite" className="pointer-events-none fixed bottom-6 left-1/2 z-40 -translate-x-1/2">
        {msg && (
          <p className="flex items-center gap-2 rounded-md bg-scrub-deep px-4 py-3 text-sm text-white shadow-lg">
            <Check size={16} className="text-resin" /> {msg}
          </p>
        )}
      </div>
    </Ctx.Provider>
  );
}
