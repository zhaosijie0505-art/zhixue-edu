import { useState } from "react";
import { api, KnowledgePoint } from "../lib/api";
import { QTYPE_LABEL } from "./ui";
import { useScope } from "../lib/scope";

export default function QuestionEditor({
  kps,
  onClose,
  onSaved,
}: {
  kps: KnowledgePoint[];
  onClose: () => void;
  onSaved: () => void;
}) {
  const { curriculum, subject } = useScope();
  const [stem, setStem] = useState("");
  const [qtype, setQtype] = useState("single");
  const [optA, setOptA] = useState("");
  const [optB, setOptB] = useState("");
  const [optC, setOptC] = useState("");
  const [optD, setOptD] = useState("");
  const [answer, setAnswer] = useState("");
  const [analysis, setAnalysis] = useState("");
  const [difficulty, setDifficulty] = useState(3);
  const [score, setScore] = useState(5);
  const [knowledgeId, setKnowledgeId] = useState("");
  const [ability, setAbility] = useState("运算");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");

  const hasOptions = qtype === "single" || qtype === "multiple";

  const save = async () => {
    setErr("");
    if (!stem.trim()) return setErr("请填写题干");
    setBusy(true);
    try {
      const options =
        hasOptions
          ? Object.fromEntries(
              Object.entries({ A: optA, B: optB, C: optC, D: optD }).filter(([, v]) => v.trim())
            )
          : qtype === "judge"
          ? { T: "正确", F: "错误" }
          : null;
      await api.post("/questions", {
        stem,
        curriculum: curriculum.id,
        subject: subject.id,
        qtype,
        options,
        answer,
        analysis,
        difficulty,
        score,
        knowledge_id: knowledgeId ? Number(knowledgeId) : null,
        ability,
        source: "教师私有库",
        status: "published",
      });
      onSaved();
    } catch (e: any) {
      setErr(e.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-black/50 backdrop-blur-sm" onClick={onClose} />
      <div className="relative card w-full max-w-2xl max-h-[90vh] overflow-y-auto shadow-soft">
        <div className="sticky top-0 bg-panel border-b border-line px-6 py-4 flex items-center justify-between">
          <h3 className="font-medium text-white">
            录入题目
            <span className="ml-2 text-xs font-normal text-muted">
              {curriculum.short} · {subject.label}
            </span>
          </h3>
          <button className="text-muted hover:text-white" onClick={onClose}>✕</button>
        </div>
        <div className="p-6 space-y-4">
          <div>
            <label className="label">题干</label>
            <textarea className="input min-h-[80px]" value={stem} onChange={(e) => setStem(e.target.value)} />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">题型</label>
              <select className="input" value={qtype} onChange={(e) => setQtype(e.target.value)}>
                {Object.entries(QTYPE_LABEL).map(([k, v]) => (
                  <option key={k} value={k}>{v}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="label">知识点</label>
              <select className="input" value={knowledgeId} onChange={(e) => setKnowledgeId(e.target.value)}>
                <option value="">未关联</option>
                {kps.map((k) => (
                  <option key={k.id} value={k.id}>{k.name}</option>
                ))}
              </select>
            </div>
          </div>

          {hasOptions && (
            <div className="grid grid-cols-2 gap-3">
              {[["A", optA, setOptA], ["B", optB, setOptB], ["C", optC, setOptC], ["D", optD, setOptD]].map(
                ([k, v, set]: any) => (
                  <div key={k} className="flex items-center gap-2">
                    <span className="text-muted text-sm w-4">{k}</span>
                    <input className="input" value={v} onChange={(e) => set(e.target.value)} />
                  </div>
                )
              )}
            </div>
          )}

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">答案 {hasOptions && "（填字母如 A）"}{qtype === "judge" && "（T / F）"}</label>
              <input className="input" value={answer} onChange={(e) => setAnswer(e.target.value)} />
            </div>
            <div>
              <label className="label">能力维度</label>
              <select className="input" value={ability} onChange={(e) => setAbility(e.target.value)}>
                {["运算", "推理", "建模", "应用"].map((a) => (
                  <option key={a} value={a}>{a}</option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">难度：{difficulty} 星</label>
              <input type="range" min={1} max={5} value={difficulty} className="w-full accent-brand"
                onChange={(e) => setDifficulty(Number(e.target.value))} />
            </div>
            <div>
              <label className="label">分值</label>
              <input type="number" className="input" value={score}
                onChange={(e) => setScore(Number(e.target.value))} />
            </div>
          </div>

          <div>
            <label className="label">解析</label>
            <textarea className="input min-h-[60px]" value={analysis} onChange={(e) => setAnalysis(e.target.value)} />
          </div>

          {err && <div className="text-sm text-red-400">{err}</div>}
        </div>
        <div className="sticky bottom-0 bg-panel border-t border-line px-6 py-3 flex justify-end gap-2">
          <button className="btn-ghost" onClick={onClose}>取消</button>
          <button className="btn-primary" onClick={save} disabled={busy}>
            {busy ? "保存中…" : "保存题目"}
          </button>
        </div>
      </div>
    </div>
  );
}
