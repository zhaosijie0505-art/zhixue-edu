import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, KnowledgePoint, Paper, Question } from "../lib/api";
import { PageHeader, DifficultyDots, Badge, QTYPE_LABEL } from "../components/ui";
import { useScope } from "../lib/scope";
import TeX from "../components/TeX";

type Mode = "kp" | "bank";

export default function Generate() {
  const nav = useNavigate();
  const { curriculum, subject } = useScope();
  const [mode, setMode] = useState<Mode>("kp");

  // —— 通用 ——
  const [title, setTitle] = useState(`${curriculum.short}·${subject.label}测验卷`);
  const [titleTouched, setTitleTouched] = useState(false);
  const [duration, setDuration] = useState(45);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [result, setResult] = useState<Paper | null>(null);

  // —— 按知识点 ——
  const [kps, setKps] = useState<KnowledgePoint[]>([]);
  const [selected, setSelected] = useState<number[]>([]);
  const [count, setCount] = useState(10);
  const [diffMin, setDiffMin] = useState(1);
  const [diffMax, setDiffMax] = useState(5);
  const [qtypes, setQtypes] = useState<string[]>(["single", "fill", "solve"]);

  // —— 按题库 ——
  const [bankQs, setBankQs] = useState<Question[]>([]);
  const [picked, setPicked] = useState<number[]>([]);
  const [search, setSearch] = useState("");
  const [typeFilter, setTypeFilter] = useState<string>("");

  useEffect(() => {
    setSelected([]);
    api
      .get<KnowledgePoint[]>(`/knowledge/points?curriculum=${curriculum.id}&subject=${subject.id}`)
      .then(setKps);
  }, [curriculum.id, subject.id]);

  // 学科切换时刷新默认标题（用户手动改过则不覆盖）
  useEffect(() => {
    if (!titleTouched) setTitle(`${curriculum.short}·${subject.label}测验卷`);
  }, [curriculum.id, subject.id]);

  // 拉题库（按题库模式用），并接收「题库页带入」的预选
  useEffect(() => {
    api
      .get<Question[]>(`/questions?curriculum=${curriculum.id}&subject=${subject.id}&status=published`)
      .then(setBankQs);
  }, [curriculum.id, subject.id]);

  useEffect(() => {
    const raw = sessionStorage.getItem("assembleIds");
    if (raw) {
      try {
        const ids = JSON.parse(raw) as number[];
        if (ids.length) {
          setMode("bank");
          setPicked(ids);
        }
      } catch {}
      sessionStorage.removeItem("assembleIds");
    }
  }, []);

  const toggleKp = (id: number) =>
    setSelected((s) => (s.includes(id) ? s.filter((x) => x !== id) : [...s, id]));
  const toggleType = (t: string) =>
    setQtypes((s) => (s.includes(t) ? s.filter((x) => x !== t) : [...s, t]));
  const togglePick = (id: number) =>
    setPicked((s) => (s.includes(id) ? s.filter((x) => x !== id) : [...s, id]));

  const grades = [...new Set(kps.map((k) => k.grade))];

  const visibleBank = useMemo(() => {
    const kw = search.trim().toLowerCase();
    return bankQs.filter(
      (q) =>
        (!typeFilter || q.qtype === typeFilter) &&
        (!kw || (q.stem + " " + q.answer).toLowerCase().includes(kw))
    );
  }, [bankQs, search, typeFilter]);

  const pickedQs = useMemo(
    () => picked.map((id) => bankQs.find((q) => q.id === id)).filter(Boolean) as Question[],
    [picked, bankQs]
  );
  const pickedScore = pickedQs.reduce((s, q) => s + q.score, 0);

  const generate = async () => {
    setErr("");
    setBusy(true);
    setResult(null);
    try {
      const paper =
        mode === "kp"
          ? await api.post<Paper>("/papers/generate", {
              title,
              curriculum: curriculum.id,
              subject: subject.id,
              knowledge_ids: selected,
              difficulty_min: diffMin,
              difficulty_max: diffMax,
              qtypes,
              count,
              duration,
            })
          : await api.post<Paper>("/papers/manual", {
              title,
              question_ids: picked,
              duration,
            });
      setResult(paper);
    } catch (e: any) {
      setErr(e.message);
    } finally {
      setBusy(false);
    }
  };

  const TabBtn = ({ m, label }: { m: Mode; label: string }) => (
    <button
      onClick={() => { setMode(m); setResult(null); setErr(""); }}
      className={`px-4 py-2 rounded-lg text-sm font-medium transition ${
        mode === m ? "bg-brand text-white" : "text-muted hover:text-gray-300"
      }`}
    >
      {label}
    </button>
  );

  return (
    <div>
      <PageHeader
        title="智能组卷"
        desc={
          mode === "kp"
            ? "设定知识点、难度区间与题型配比，系统从题库自动选题、按难度梯度排版成卷。"
            : "直接从题库勾选具体题目成卷，系统按题型分组、组内按难度从易到难自动排版。"
        }
        actions={<Badge className="bg-brand/15 text-brand">{curriculum.short} · {subject.label}</Badge>}
      />

      <div className="inline-flex gap-1 p-1 rounded-xl bg-black/5 dark:bg-white/5 border border-line mb-5">
        <TabBtn m="kp" label="按知识点" />
        <TabBtn m="bank" label="按题库" />
      </div>

      <div className="grid lg:grid-cols-[1fr_360px] gap-5">
        {/* config */}
        <div className="space-y-5">
          <div className="card p-6">
            <label className="label">试卷标题</label>
            <input className="input" value={title}
              onChange={(e) => { setTitleTouched(true); setTitle(e.target.value); }} />

            {mode === "kp" ? (
              <>
                <div className="grid grid-cols-3 gap-4 mt-4">
                  <div>
                    <label className="label">题量</label>
                    <input type="number" min={1} max={50} className="input" value={count}
                      onChange={(e) => setCount(Number(e.target.value))} />
                  </div>
                  <div>
                    <label className="label">时长（分钟）</label>
                    <input type="number" className="input" value={duration}
                      onChange={(e) => setDuration(Number(e.target.value))} />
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

                <div className="mt-4">
                  <label className="label">题型配比</label>
                  <div className="flex flex-wrap gap-2">
                    {Object.entries(QTYPE_LABEL).map(([k, v]) => (
                      <button key={k} onClick={() => toggleType(k)}
                        className={`chip border ${
                          qtypes.includes(k)
                            ? "bg-brand/15 border-brand/40 text-brand"
                            : "border-line text-muted hover:text-gray-300"
                        }`}>
                        {v}
                      </button>
                    ))}
                  </div>
                </div>
              </>
            ) : (
              <div className="mt-4">
                <label className="label">时长（分钟）</label>
                <input type="number" className="input w-32" value={duration}
                  onChange={(e) => setDuration(Number(e.target.value))} />
              </div>
            )}
          </div>

          {/* —— 按知识点：选知识点 —— */}
          {mode === "kp" && (
            <div className="card p-6">
              <div className="flex items-center justify-between mb-3">
                <label className="label !mb-0">选择知识点</label>
                <span className="text-xs text-muted">已选 {selected.length} 个 · 不选则覆盖全部</span>
              </div>
              <div className="space-y-4 max-h-[320px] overflow-y-auto pr-1">
                {kps.length === 0 && (
                  <div className="text-sm text-muted py-6 text-center">
                    {curriculum.short} · {subject.label} 暂无知识点，先到「知识库」上传教材并解析入库。
                  </div>
                )}
                {grades.map((g) => (
                  <div key={g}>
                    <div className="text-xs text-muted mb-2">{g}</div>
                    <div className="flex flex-wrap gap-2">
                      {kps.filter((k) => k.grade === g).map((k) => (
                        <button key={k.id} onClick={() => toggleKp(k.id)}
                          className={`chip border ${
                            selected.includes(k.id)
                              ? "bg-brand/15 border-brand/40 text-brand"
                              : "border-line text-gray-300 hover:bg-white/5"
                          }`}>
                          {k.name}
                        </button>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* —— 按题库：勾选具体题目 —— */}
          {mode === "bank" && (
            <div className="card p-6">
              <div className="flex items-center justify-between mb-3 gap-3 flex-wrap">
                <label className="label !mb-0">从题库勾选</label>
                <div className="flex items-center gap-2">
                  <select className="input !py-1.5 text-sm" value={typeFilter}
                    onChange={(e) => setTypeFilter(e.target.value)}>
                    <option value="">全部题型</option>
                    {Object.entries(QTYPE_LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
                  </select>
                  <input className="input !py-1.5 text-sm" placeholder="搜索题干/答案…"
                    value={search} onChange={(e) => setSearch(e.target.value)} />
                </div>
              </div>
              <div className="space-y-2 max-h-[460px] overflow-y-auto pr-1">
                {visibleBank.length === 0 && (
                  <div className="text-sm text-muted py-6 text-center">
                    {curriculum.short} · {subject.label} 题库暂无匹配题目，先到「知识库 · 题源库」上传并解析入库。
                  </div>
                )}
                {visibleBank.map((q) => {
                  const on = picked.includes(q.id);
                  return (
                    <button key={q.id} onClick={() => togglePick(q.id)}
                      className={`w-full text-left border rounded-lg p-3 transition flex gap-3 ${
                        on ? "border-brand/50 bg-brand/5" : "border-line hover:bg-white/5"
                      }`}>
                      <span className={`mt-0.5 w-4 h-4 rounded border flex-shrink-0 flex items-center justify-center text-[10px] ${
                        on ? "bg-brand border-brand text-white" : "border-line"
                      }`}>{on ? "✓" : ""}</span>
                      <span className="min-w-0 flex-1">
                        <span className="flex items-center gap-2 mb-1">
                          <Badge className="border border-line text-muted">{QTYPE_LABEL[q.qtype] || q.qtype}</Badge>
                          <DifficultyDots value={q.difficulty} />
                          <span className="text-xs text-muted">{q.score} 分</span>
                        </span>
                        <span className="block text-sm text-gray-200 line-clamp-2"><TeX>{q.stem}</TeX></span>
                      </span>
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          {err && (
            <div className="text-sm text-red-400 bg-red-500/10 border border-red-500/20 rounded-lg px-4 py-3">
              {err}
            </div>
          )}
        </div>

        {/* action / preview */}
        <div className="space-y-4">
          <div className="card p-6 sticky top-6">
            <div className="text-sm text-gray-300 mb-4">组卷摘要</div>
            <ul className="text-sm space-y-2 text-muted">
              {mode === "kp" ? (
                <>
                  <li className="flex justify-between"><span>题量</span><span className="text-gray-200">{count} 题</span></li>
                  <li className="flex justify-between"><span>难度</span><span className="text-gray-200">{diffMin}~{diffMax} 星</span></li>
                  <li className="flex justify-between"><span>题型</span><span className="text-gray-200">{qtypes.map((t) => QTYPE_LABEL[t]).join("/") || "—"}</span></li>
                  <li className="flex justify-between"><span>知识点</span><span className="text-gray-200">{selected.length || "全部"}</span></li>
                </>
              ) : (
                <>
                  <li className="flex justify-between"><span>已选题目</span><span className="text-gray-200">{picked.length} 题</span></li>
                  <li className="flex justify-between"><span>合计分值</span><span className="text-gray-200">{pickedScore} 分</span></li>
                  <li className="flex justify-between"><span>时长</span><span className="text-gray-200">{duration} 分钟</span></li>
                  <li className="flex justify-between"><span>排版</span><span className="text-gray-200">题型+难度</span></li>
                </>
              )}
            </ul>
            <button className="btn-primary w-full mt-5" onClick={generate}
              disabled={busy || (mode === "bank" && picked.length === 0)}>
              {busy ? "组卷中…" : "一键组卷"}
            </button>
            {mode === "bank" && picked.length > 0 && (
              <button className="btn-ghost w-full mt-2 text-xs" onClick={() => setPicked([])}>清空已选</button>
            )}
            {result && (
              <button className="btn-ghost w-full mt-2" onClick={() => nav(`/papers/${result.id}`)}>
                查看试卷详情 →
              </button>
            )}
          </div>
        </div>
      </div>

      {/* result preview */}
      {result && (
        <div className="card p-6 mt-5">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-lg font-semibold text-white">{result.title}</h3>
              <div className="text-sm text-muted mt-1">
                共 {result.questions?.length} 题 · 满分 {result.total_score} 分 · {result.duration} 分钟
              </div>
            </div>
            <Badge className="bg-[#4e7d5b]/12 text-[#4e7d5b] dark:text-[#9fb38f]">组卷成功</Badge>
          </div>
          <div className="space-y-3">
            {result.questions?.map((qq, i) => (
              <div key={qq.id} className="border border-line rounded-lg p-4">
                <div className="flex items-center gap-2 mb-1.5">
                  <span className="text-muted text-sm">{i + 1}.</span>
                  <Badge className="border border-line text-muted">{QTYPE_LABEL[qq.qtype]}</Badge>
                  <DifficultyDots value={qq.difficulty} />
                  <span className="text-xs text-muted">{qq.score} 分</span>
                </div>
                <div className="text-gray-100"><TeX>{qq.stem}</TeX></div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
