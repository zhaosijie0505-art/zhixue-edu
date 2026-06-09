import { useEffect, useState } from "react";
import { api, ClassItem, Student } from "../lib/api";
import { PageHeader, Spinner, Empty, Badge } from "../components/ui";

const TIER_COLOR: Record<string, string> = {
  A: "bg-[#4e7d5b]/12 text-[#4e7d5b] dark:text-[#9fb38f]",
  B: "bg-[#46615f]/12 text-[#46615f] dark:text-[#88b0ad]",
  C: "bg-[#8a5a2a]/12 text-[#8a5a2a] dark:text-[#d6a368]",
};

export default function Classes() {
  const [classes, setClasses] = useState<ClassItem[] | null>(null);
  const [active, setActive] = useState<ClassItem | null>(null);
  const [students, setStudents] = useState<Student[] | null>(null);

  useEffect(() => {
    api.get<ClassItem[]>("/classes").then((c) => {
      setClasses(c);
      if (c[0]) setActive(c[0]);
    });
  }, []);

  useEffect(() => {
    if (!active) return;
    setStudents(null);
    api.get<Student[]>(`/classes/${active.id}/students`).then(setStudents);
  }, [active]);

  if (classes === null) return <Spinner />;

  return (
    <div>
      <PageHeader title="教学管理" desc="班级、学生与分层分组 · 教学活动的组织底座。" />

      {classes.length === 0 ? (
        <Empty title="暂无班级" />
      ) : (
        <div className="grid lg:grid-cols-[260px_1fr] gap-5">
          {/* class list */}
          <div className="space-y-2">
            {classes.map((c) => (
              <button
                key={c.id}
                onClick={() => setActive(c)}
                className={`w-full text-left card p-4 transition-colors ${
                  active?.id === c.id ? "border-brand/50" : "hover:border-line/80"
                }`}
              >
                <div className="font-medium text-white">{c.name}</div>
                <div className="text-sm text-muted mt-1">{c.grade} · {c.student_count} 名学生</div>
              </button>
            ))}
          </div>

          {/* roster */}
          <div className="card p-6">
            {active && (
              <div className="flex items-center justify-between mb-5">
                <h3 className="font-medium text-white">{active.name} · 花名册</h3>
                <div className="flex gap-2 text-xs">
                  {["A", "B", "C"].map((t) => (
                    <Badge key={t} className={TIER_COLOR[t]}>
                      {t} 层 {students?.filter((s) => s.tier === t).length ?? "—"}
                    </Badge>
                  ))}
                </div>
              </div>
            )}
            {students === null ? (
              <Spinner />
            ) : students.length === 0 ? (
              <Empty title="该班级暂无学生" />
            ) : (
              <div className="grid sm:grid-cols-2 gap-2">
                {students.map((s) => (
                  <div key={s.id} className="flex items-center gap-3 border border-line rounded-lg px-3 py-2.5">
                    <div className="h-8 w-8 rounded-full border border-line grid place-items-center font-serif text-sm text-fg">
                      {s.name[0]}
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="text-sm text-gray-100">{s.name}</div>
                      <div className="text-xs text-muted">{s.student_no}</div>
                    </div>
                    <Badge className={TIER_COLOR[s.tier]}>{s.tier}</Badge>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
