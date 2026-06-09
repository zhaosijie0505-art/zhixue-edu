import { ReactNode } from "react";

export const QTYPE_LABEL: Record<string, string> = {
  single: "单选",
  multiple: "多选",
  judge: "判断",
  fill: "填空",
  solve: "解答",
};

export const ABILITY_COLOR: Record<string, string> = {
  运算: "bg-[#5a6b4f]/15 text-[#5a6b4f] dark:text-[#9fb38f]",
  推理: "bg-[#7a5a3a]/15 text-[#7a5a3a] dark:text-[#cba37a]",
  建模: "bg-[#8a5a2a]/15 text-[#8a5a2a] dark:text-[#d6a368]",
  应用: "bg-[#46615f]/15 text-[#46615f] dark:text-[#88b0ad]",
};

export function DifficultyDots({ value }: { value: number }) {
  // 卷面批改感：实心方块计难度
  return (
    <span className="inline-flex gap-[3px] items-center" title={`难度 ${value}/5`}>
      {[1, 2, 3, 4, 5].map((i) => (
        <span
          key={i}
          className={`h-[7px] w-[7px] rounded-[1px] ${
            i <= value ? "bg-brand" : "bg-line"
          }`}
        />
      ))}
    </span>
  );
}

export function Badge({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <span className={`chip ${className}`}>{children}</span>;
}

export function Spinner({ label }: { label?: string }) {
  return (
    <div className="flex items-center gap-3 text-muted text-sm py-10 justify-center">
      <span className="h-4 w-4 animate-spin rounded-full border-2 border-line border-t-brand" />
      {label || "加载中…"}
    </div>
  );
}

export function Empty({ title, hint }: { title: string; hint?: string }) {
  return (
    <div className="text-center py-16 text-muted">
      <div className="text-3xl mb-3 opacity-40">∅</div>
      <div className="text-gray-300 font-medium">{title}</div>
      {hint && <div className="text-sm mt-1">{hint}</div>}
    </div>
  );
}

export function PageHeader({
  title,
  desc,
  actions,
}: {
  title: string;
  desc?: string;
  actions?: ReactNode;
}) {
  return (
    <div className="flex items-start justify-between gap-4 mb-9 pb-8 relative">
      <div>
        <h1 className="font-serif text-[27px] font-semibold text-fg tracking-tight leading-tight">
          {title}
        </h1>
        {desc && <p className="text-muted text-sm mt-3 max-w-2xl leading-relaxed">{desc}</p>}
      </div>
      {actions && <div className="flex gap-2 shrink-0 items-start">{actions}</div>}
      <span className="absolute left-0 bottom-0 h-px w-full bg-line" />
    </div>
  );
}

export function Stat({ label, value, sub }: { label: string; value: ReactNode; sub?: string }) {
  return (
    <div className="card p-5 relative overflow-hidden">
      <span className="absolute top-0 left-0 h-0.5 w-10 bg-brand" />
      <div className="text-[11px] text-muted uppercase tracking-[0.12em]">{label}</div>
      <div className="font-serif text-[34px] font-semibold text-fg mt-2 leading-none tnum">
        {value}
      </div>
      {sub && <div className="text-xs text-muted mt-2">{sub}</div>}
    </div>
  );
}
