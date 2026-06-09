import { useEffect, useMemo, useRef, useState } from "react";
import { api, KnowledgePoint, GenJob } from "../lib/api";
import { QTYPE_LABEL } from "./ui";
import { useScope } from "../lib/scope";

export default function BatchGenModal({
  kps,
  onClose,
  onDone,
}: {
  kps: KnowledgePoint[];
  onClose: () => void;
  onDone: () => void;
}) {
  const { curriculum, subject } = useScope();
  const grades = useMemo(() => [...new Set(kps.map((k) => k.grade))], [kps]);
  const [grade, setGrade] = useState<string>(""); // "" = 整科
  const [count, setCount] = useState(5);
  const [diffMin, setDiffMin] = useState(2);
  const [diffMax, setDiffMax] = useState(5);
  const [qtypes, setQtypes] = useState<string[]>(["single", "fill", "solve"]);
  const [job, setJob] = useState<GenJob | null>(null);
  const [err, setErr] = useState("");
  const timer = useRef<number | null>(null);

  const toggleType = (t: string) =>
    setQtypes((s) => (s.includes(t) ? s.filter((x) => x !== t) : [...s, t]));

  const kpCount = grade ? kps.filter((k) => k.grade === grade).length : kps.length;
  const etaMin = Math.ceil((kpCount * Math.ceil(count / 5) * 40) / 60);

  // 进入时若已有运行中的任务，自动接管显示
  useEffect(() => {
    api
      .get<GenJob | null>(`/questions/gen-jobs/latest?curriculum=${curriculum.id}&subject=${subject.id}`)
      .then((j) => { if (j && j.status === "running") setJob(j); })
      .catch(() => {});
  }, [curriculum.id, subject.id]);

  // 轮询进度
  useEffect(() => {
    if (job && job.status === "running") {
      timer.current = window.setInterval(async () => {
        try {
          const j = await api.get<GenJob>(`/questions/gen-jobs/${job.id}`);
          setJob(j);
          if (j.status !== "running" && timer.current) {
            clearInterval(timer.current);
            onDone(); // 刷新题库
          }
        } catch {}
      }, 3000);
      return () => { if (timer.current) clearInterval(timer.current); };
    }
  }, [job?.id, job?.status]);

  const start = async () => {
    setErr("");
    try {
      const j = await api.post<GenJob>("/questions/generate-batch", {
        curriculum: curriculum.id, subject: subject.id, grade: grade || null,
        count, difficulty_min: diffMin, difficulty_max: diffMax, qtypes,
      });
      setJob(j);
    } catch (e: any) {
      setErr(e.message);
    }
  };

  const cancel = async () => {
    if (!job) return;
    await api.post(`/questions/gen-jobs/${job.id}/cancel`).catch(() => {});
  };

  const pct = job && job.total_kps ? Math.round((job.done_kps / job.total_kps) * 100) : 0;
  const STATUS_LABEL: Record<string, string> = {
    running: "生成中", done: "已完成", failed: "失败", cancelled: "已取消", interrupted: "已中断",
  };

  return (
    <div className="card p-6 mb-5 relative max-w-2xl">
      <button
        className="absolute top-3 right-3 text-muted hover:text-fg text-lg leading-none"
        onClick={onClose}
        title="收起（任务在后台继续）"
      >
        ✕
      </button>
      <div>
        <div className="flex items-center gap-2.5 mb-1">
          <span className="font-serif text-brand text-lg leading-none">册</span>
          <h3 className="font-serif text-lg text-fg">批量铺题库</h3>
        </div>
        <p className="text-xs text-muted mb-5">
          {curriculum.short} · {subject.label} · 逐知识点补到目标题量（已够的跳过），后台运行。
        </p>

        {job ? (
          <div className="space-y-4">
            <div className="flex items-center justify-between text-sm">
              <span className="text-muted">状态</span>
              <span className={job.status === "done" ? "text-[#4e7d5b] dark:text-[#9fb38f]" : "text-fg"}>
                {STATUS_LABEL[job.status] || job.status}
              </span>
            </div>
            <div>
              <div className="h-2 rounded-full bg-line overflow-hidden">
                <div className="h-full bg-brand transition-all" style={{ width: `${pct}%` }} />
              </div>
              <div className="flex justify-between text-xs text-muted mt-1.5 tnum">
                <span>知识点 {job.done_kps}/{job.total_kps}（{pct}%）</span>
                <span>已入库 {job.created_count} 题</span>
              </div>
            </div>
            {job.status === "running" && (
              <>
                <div className="text-xs text-muted truncate">正在出题：{job.current_kp || "…"}</div>
                <div className="text-xs text-muted">可关闭此窗口，任务在后台继续；重新打开「批量铺题」可查看进度。</div>
              </>
            )}
            {job.error && <div className="text-xs text-red-500">{job.error}</div>}
            <div className="flex justify-end gap-2 pt-1">
              {job.status === "running" ? (
                <>
                  <button className="btn-ghost" onClick={cancel}>停止</button>
                  <button className="btn-primary" onClick={onClose}>后台运行</button>
                </>
              ) : (
                <>
                  <button className="btn-ghost" onClick={() => setJob(null)}>再来一批</button>
                  <button className="btn-primary" onClick={onClose}>完成</button>
                </>
              )}
            </div>
          </div>
        ) : (
          <div className="space-y-4">
            <div>
              <label className="label">范围</label>
              <select className="input" value={grade} onChange={(e) => setGrade(e.target.value)}>
                <option value="">整科（全部 {kps.length} 个知识点）</option>
                {grades.map((g) => (
                  <option key={g} value={g}>{g}（{kps.filter((k) => k.grade === g).length} 个）</option>
                ))}
              </select>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="label">每知识点题量</label>
                <input type="number" min={1} max={15} className="input" value={count}
                  onChange={(e) => setCount(Number(e.target.value))} />
              </div>
              <div>
                <label className="label">难度区间</label>
                <div className="flex items-center gap-2">
                  <select className="input" value={diffMin} onChange={(e) => setDiffMin(Number(e.target.value))}>
                    {[1, 2, 3, 4, 5].map((d) => <option key={d} value={d}>{d}</option>)}
                  </select>
                  <span className="text-muted">~</span>
                  <select className="input" value={diffMax} onChange={(e) => setDiffMax(Number(e.target.value))}>
                    {[1, 2, 3, 4, 5].map((d) => <option key={d} value={d}>{d}</option>)}
                  </select>
                </div>
              </div>
            </div>
            <div>
              <label className="label">题型</label>
              <div className="flex flex-wrap gap-2">
                {Object.entries(QTYPE_LABEL).map(([k, v]) => (
                  <button key={k} onClick={() => toggleType(k)}
                    className={`chip border ${
                      qtypes.includes(k) ? "border-brand text-brand bg-brand/10" : "border-line text-muted hover:text-fg"
                    }`}>
                    {v}
                  </button>
                ))}
              </div>
            </div>
            <div className="text-xs text-muted">
              范围 {kpCount} 个知识点 · 预计最多约 {etaMin} 分钟（已有题的知识点会跳过，通常更快）。
            </div>
            {err && <div className="text-sm text-red-500">{err}</div>}
            <div className="flex justify-end gap-2 pt-1">
              <button className="btn-ghost" onClick={onClose}>取消</button>
              <button className="btn-primary" onClick={start} disabled={!qtypes.length || !kpCount}>
                开始铺题
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
