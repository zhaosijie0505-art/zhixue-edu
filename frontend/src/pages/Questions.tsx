import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, Question, KnowledgePoint } from "../lib/api";
import {
  PageHeader, Spinner, Empty, DifficultyDots, Badge,
  QTYPE_LABEL, ABILITY_COLOR,
} from "../components/ui";
import { toast } from "../lib/toast";
import ExplainDrawer from "../components/ExplainDrawer";
import QuestionEditor from "../components/QuestionEditor";
import GenerateModal from "../components/GenerateModal";
import BatchGenModal from "../components/BatchGenModal";
import TeX from "../components/TeX";
import { useScope } from "../lib/scope";

export default function Questions() {
  const nav = useNavigate();
  const { curriculum, subject } = useScope();
  const [items, setItems] = useState<Question[] | null>(null);
  const [selecting, setSelecting] = useState(false);
  const [picked, setPicked] = useState<number[]>([]);
  const [kps, setKps] = useState<KnowledgePoint[]>([]);
  const [kp, setKp] = useState<string>("");
  const [qtype, setQtype] = useState<string>("");
  const [difficulty, setDifficulty] = useState<string>("");
  const [q, setQ] = useState("");
  const [explain, setExplain] = useState<Question | null>(null);
  const [editorOpen, setEditorOpen] = useState(false);
  const [genOpen, setGenOpen] = useState(false);
  const [batchOpen, setBatchOpen] = useState(false);
  const [kpGenBusy, setKpGenBusy] = useState(false);

  const kpName = useMemo(() => {
    const m: Record<number, string> = {};
    kps.forEach((k) => (m[k.id] = k.name));
    return m;
  }, [kps]);

  const load = () => {
    const params = new URLSearchParams();
    params.set("curriculum", curriculum.id);
    params.set("subject", subject.id);
    if (kp) params.set("knowledge_id", kp);
    if (qtype) params.set("qtype", qtype);
    if (difficulty) params.set("difficulty", difficulty);
    if (q) params.set("q", q);
    setItems(null);
    api.get<Question[]>(`/questions?${params}`).then(setItems).catch(() => setItems([]));
  };

  const loadKps = () =>
    api
      .get<KnowledgePoint[]>(`/knowledge/points?curriculum=${curriculum.id}&subject=${subject.id}`)
      .then(setKps);

  useEffect(() => {
    setKp("");
    loadKps();
  }, [curriculum.id, subject.id]);
  useEffect(load, [kp, qtype, difficulty, curriculum.id, subject.id]);

  const [classifyBusy, setClassifyBusy] = useState(false);
  const classifyQs = async () => {
    setClassifyBusy(true);
    try {
      const r = await api.post<{ updated: number; total: number; message: string }>("/questions/classify", {
        curriculum: curriculum.id,
        subject: subject.id,
      });
      toast(r.message || "归类完成");
      load();
    } catch (e: any) {
      toast(e.message || "归类失败", "err");
    } finally {
      setClassifyBusy(false);
    }
  };

  const genKps = async () => {
    if (kps.length && !confirm(`${curriculum.short}·${subject.label} 已有 ${kps.length} 个知识点，确定重新生成并覆盖？`)) return;
    setKpGenBusy(true);
    try {
      const r = await api.post<{ created: number; message: string }>("/knowledge/points/generate", {
        curriculum: curriculum.id,
        subject: subject.id,
        replace: kps.length > 0,
      });
      toast(r.message || `已生成 ${r.created} 个知识点`);
      await loadKps();
    } catch (e: any) {
      toast(e.message || "生成失败", "err");
    } finally {
      setKpGenBusy(false);
    }
  };

  const togglePick = (id: number) =>
    setPicked((s) => (s.includes(id) ? s.filter((x) => x !== id) : [...s, id]));
  const goAssemble = () => {
    if (!picked.length) return;
    sessionStorage.setItem("assembleIds", JSON.stringify(picked));
    nav("/generate");
  };

  return (
    <div>
      <PageHeader
        title="题库"
        desc="结构化题目库 · 按知识点、题型、难度筛选，支持逐题精讲。"
        actions={
          <>
            <Badge className="bg-brand/15 text-brand self-center">
              {curriculum.short} · {subject.label}
            </Badge>
            <button
              className={selecting ? "btn-primary" : "btn-ghost"}
              onClick={() => { setSelecting((v) => !v); if (selecting) setPicked([]); }}
            >
              {selecting ? "退出选题" : "勾选组卷"}
            </button>
            <button className="btn-ghost" onClick={genKps} disabled={kpGenBusy}>
              {kpGenBusy ? "生成知识点中…" : kps.length ? "重建知识点" : "AI 生成知识点"}
            </button>
            <button className="btn-ghost" onClick={classifyQs} disabled={classifyBusy}>
              {classifyBusy ? "归类中…" : "AI 归类知识点"}
            </button>
            <button className="btn-ghost" onClick={() => setBatchOpen(true)}>
              批量铺题
            </button>
            <button className="btn-ghost" onClick={() => setGenOpen(true)}>
              AI 出题
            </button>
            <button className="btn-primary" onClick={() => setEditorOpen(true)}>
              ＋ 录入题目
            </button>
          </>
        }
      />

      {batchOpen && (
        <BatchGenModal kps={kps} onClose={() => setBatchOpen(false)} onDone={load} />
      )}

      {/* filters */}
      <div className="card p-4 mb-5 flex flex-wrap gap-3 items-end">
        <div className="flex-1 min-w-[180px]">
          <label className="label">搜索题干</label>
          <div className="flex gap-2">
            <input
              className="input"
              placeholder="输入关键字…"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && load()}
            />
            <button className="btn-ghost" onClick={load}>搜索</button>
          </div>
        </div>
        <div>
          <label className="label">知识点</label>
          <select className="input min-w-[150px]" value={kp} onChange={(e) => setKp(e.target.value)}>
            <option value="">全部</option>
            {kps.map((k) => (
              <option key={k.id} value={k.id}>{k.name}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="label">题型</label>
          <select className="input" value={qtype} onChange={(e) => setQtype(e.target.value)}>
            <option value="">全部</option>
            {Object.entries(QTYPE_LABEL).map(([k, v]) => (
              <option key={k} value={k}>{v}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="label">难度</label>
          <select className="input" value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
            <option value="">全部</option>
            {[1, 2, 3, 4, 5].map((d) => (
              <option key={d} value={d}>{d} 星</option>
            ))}
          </select>
        </div>
      </div>

      {items === null ? (
        <Spinner />
      ) : items.length === 0 ? (
        <Empty title="没有符合条件的题目" hint="试着放宽筛选条件，或录入新题目。" />
      ) : (
        <div className="space-y-3">
          <div className="text-xs text-muted">共 {items.length} 道题</div>
          {items.map((item) => (
            <div
              key={item.id}
              onClick={selecting ? () => togglePick(item.id) : undefined}
              className={`card p-5 transition-colors ${
                selecting
                  ? "cursor-pointer " + (picked.includes(item.id) ? "border-brand/60 bg-brand/5" : "hover:border-line/80")
                  : "hover:border-line/80"
              }`}
            >
              <div className="flex items-start justify-between gap-4">
                {selecting && (
                  <span className={`mt-1 w-5 h-5 rounded border flex-shrink-0 flex items-center justify-center text-xs ${
                    picked.includes(item.id) ? "bg-brand border-brand text-white" : "border-line"
                  }`}>{picked.includes(item.id) ? "✓" : ""}</span>
                )}
                <div className="flex-1 min-w-0">
                  <div className="flex flex-wrap items-center gap-2 mb-2">
                    <Badge className="border border-line text-muted">
                      {QTYPE_LABEL[item.qtype] || item.qtype}
                    </Badge>
                    {item.knowledge_id && (
                      <Badge className="bg-brand/15 text-brand">
                        {kpName[item.knowledge_id] || "知识点"}
                      </Badge>
                    )}
                    <Badge className={ABILITY_COLOR[item.ability] || "border border-line text-muted"}>
                      {item.ability}
                    </Badge>
                    <DifficultyDots value={item.difficulty} />
                    <span className="text-xs text-muted">{item.score} 分</span>
                  </div>
                  <div className="text-gray-100 leading-relaxed"><TeX>{item.stem}</TeX></div>
                  {item.options && (
                    <div className="grid sm:grid-cols-2 gap-x-6 gap-y-1 mt-2.5 text-sm text-gray-300">
                      {Object.entries(item.options).map(([k, v]) => (
                        <div key={k} className={item.answer === k ? "text-brand" : ""}>
                          <span className="text-muted mr-1.5">{k}.</span>
                          <TeX>{v}</TeX>
                        </div>
                      ))}
                    </div>
                  )}
                  <div className="mt-2.5 text-sm">
                    <span className="text-muted">答案：</span>
                    <span className="text-[#4e7d5b] dark:text-[#9fb38f] font-medium"><TeX>{item.answer}</TeX></span>
                  </div>
                </div>
                {!selecting && (
                  <button className="btn-ghost shrink-0" onClick={(e) => { e.stopPropagation(); setExplain(item); }}>
                    讲解
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {selecting && picked.length > 0 && (
        <div className="fixed bottom-6 left-1/2 -translate-x-1/2 z-40 flex items-center gap-4 bg-brand text-white rounded-full shadow-lg px-6 py-3">
          <span className="text-sm">已选 {picked.length} 题</span>
          <button className="text-sm/none underline opacity-80 hover:opacity-100" onClick={() => setPicked([])}>清空</button>
          <button className="bg-white text-brand rounded-full px-4 py-1.5 text-sm font-medium" onClick={goAssemble}>
            去组卷 →
          </button>
        </div>
      )}

      {explain && <ExplainDrawer question={explain} onClose={() => setExplain(null)} />}
      {editorOpen && (
        <QuestionEditor
          kps={kps}
          onClose={() => setEditorOpen(false)}
          onSaved={() => {
            setEditorOpen(false);
            load();
          }}
        />
      )}
      {genOpen && (
        <GenerateModal
          kps={kps}
          currentKp={kp}
          onClose={() => setGenOpen(false)}
          onDone={() => {
            setGenOpen(false);
            load();
          }}
        />
      )}
    </div>
  );
}
