import { useState } from "react";
import { api, KnowledgePoint } from "../lib/api";
import { QTYPE_LABEL } from "./ui";
import { useScope } from "../lib/scope";

export default function GenerateModal({
  kps,
  currentKp,
  onClose,
  onDone,
}: {
  kps: KnowledgePoint[];
  currentKp: string;
  onClose: () => void;
  onDone: () => void;
}) {
  const { curriculum, subject } = useScope();
  const [kpId, setKpId] = useState(currentKp || (kps[0] ? String(kps[0].id) : ""));
  const [count, setCount] = useState(5);
  const [diffMin, setDiffMin] = useState(1);
  const [diffMax, setDiffMax] = useState(5);
  const [qtypes, setQtypes] = useState<string[]>(["single", "fill", "solve"]);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [msg, setMsg] = useState("");

  const toggleType = (t: string) =>
    setQtypes((s) => (s.includes(t) ? s.filter((x) => x !== t) : [...s, t]));

  const run = async () => {
    setErr(""); setMsg(""); setBusy(true);
    try {
      const res = await api.post<{ created: number; source: string; message: string }>(
        "/questions/generate",
        {
          curriculum: curriculum.id,
          subject: subject.id,
          knowledge_ids: kpId ? [Number(kpId)] : [],
          count,
          difficulty_min: diffMin,
          difficulty_max: diffMax,
          qtypes,
        }
      );
      setMsg(res.message);
    } catch (e: any) {
      setErr(e.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 grid place-items-center p-4">
      <div className="absolute inset-0 bg-black/50 backdrop-blur-sm" onClick={onClose} />
      <div className="relative card w-full max-w-md p-6">
        <div className="flex items-center gap-2.5 mb-1">
          <span className="font-serif text-brand text-lg leading-none">拟</span>
          <h3 className="font-serif text-lg text-fg">AI 出题</h3>
        </div>
        <p className="text-xs text-muted mb-5">
          {curriculum.short} · {subject.label} · 按所选知识点用大模型命制题目并入库。
        </p>

        {msg ? (
          <div className="text-center py-6">
            <div className="text-3xl mb-3 text-[#4e7d5b] dark:text-[#9fb38f]">✓</div>
            <div className="text-fg">{msg}</div>
            <div className="flex justify-center gap-2 mt-5">
              <button className="btn-ghost" onClick={() => setMsg("")}>继续生成</button>
              <button className="btn-primary" onClick={onDone}>查看题库</button>
            </div>
          </div>
        ) : (
          <div className="space-y-4">
            <div>
              <label className="label">知识点</label>
              <select className="input" value={kpId} onChange={(e) => setKpId(e.target.value)}>
                {kps.map((k) => (
                  <option key={k.id} value={k.id}>{k.grade} · {k.name}</option>
                ))}
              </select>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="label">题量</label>
                <input type="number" min={1} max={20} className="input" value={count}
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
                      qtypes.includes(k)
                        ? "border-brand text-brand bg-brand/10"
                        : "border-line text-muted hover:text-fg"
                    }`}>
                    {v}
                  </button>
                ))}
              </div>
            </div>
            {err && <div className="text-sm text-red-500">{err}</div>}
            <div className="flex justify-end gap-2 pt-1">
              <button className="btn-ghost" onClick={onClose}>取消</button>
              <button className="btn-primary" onClick={run} disabled={busy || !kpId || !qtypes.length}>
                {busy ? `命题中…（约 ${Math.ceil(count / 5) * 40} 秒，请勿关闭）` : "开始生成"}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
