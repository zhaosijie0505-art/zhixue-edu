import { useEffect, useState } from "react";

type Kind = "ok" | "err";
type Toast = { id: number; msg: string; kind: Kind };

let toasts: Toast[] = [];
let listeners: ((t: Toast[]) => void)[] = [];
let nid = 1;

function emit() {
  listeners.forEach((l) => l(toasts));
}

export function toast(msg: string, kind: Kind = "ok") {
  const t: Toast = { id: nid++, msg, kind };
  toasts = [...toasts, t];
  emit();
  setTimeout(() => {
    toasts = toasts.filter((x) => x.id !== t.id);
    emit();
  }, 3000);
}

/** 顶部居中提示，挂在全局一次即可。 */
export function Toaster() {
  const [ts, setTs] = useState<Toast[]>(toasts);
  useEffect(() => {
    listeners.push(setTs);
    return () => { listeners = listeners.filter((l) => l !== setTs); };
  }, []);

  return (
    <div className="fixed top-4 inset-x-0 z-[60] flex flex-col items-center gap-2 pointer-events-none">
      {ts.map((t) => (
        <div
          key={t.id}
          className="card px-4 py-2.5 text-sm shadow-soft animate-[toastin_.2s_ease] flex items-center gap-2"
          style={{ borderColor: t.kind === "err" ? "var(--c-accent)" : "var(--c-line)" }}
        >
          <span
            className="font-serif leading-none"
            style={{ color: t.kind === "err" ? "var(--c-accent)" : "#4e7d5b" }}
          >
            {t.kind === "err" ? "✕" : "✓"}
          </span>
          <span className="text-fg">{t.msg}</span>
        </div>
      ))}
      <style>{`@keyframes toastin{from{transform:translateY(-8px);opacity:0}to{transform:none;opacity:1}}`}</style>
    </div>
  );
}
