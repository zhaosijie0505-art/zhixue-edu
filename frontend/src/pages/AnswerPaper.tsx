import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { api, Paper, Submission, Question } from "../lib/api";
import { PageHeader, Spinner, Badge, DifficultyDots, QTYPE_LABEL } from "../components/ui";
import TeX from "../components/TeX";
import ExplainDrawer from "../components/ExplainDrawer";

export default function AnswerPaper() {
  const { id } = useParams();
  const [paper, setPaper] = useState<Paper | null>(null);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [result, setResult] = useState<Submission | null>(null);
  const [busy, setBusy] = useState(false);
  const [explain, setExplain] = useState<Question | null>(null);

  useEffect(() => {
    api.get<Paper>(`/papers/${id}`).then(setPaper);
  }, [id]);

  if (!paper) return <Spinner />;

  const set = (qid: number, v: string) => setAnswers((a) => ({ ...a, [qid]: v }));
  const toggleMulti = (qid: number, letter: string) =>
    setAnswers((a) => {
      const cur = new Set((a[qid] || "").split("").filter(Boolean));
      cur.has(letter) ? cur.delete(letter) : cur.add(letter);
      return { ...a, [qid]: [...cur].sort().join("") };
    });

  const submit = async () => {
    setBusy(true);
    try {
      const r = await api.post<Submission>("/submissions", { paper_id: paper.id, answers });
      setResult(r);
      window.scrollTo({ top: 0, behavior: "smooth" });
    } finally {
      setBusy(false);
    }
  };

  // 每题批改结果索引
  const detailOf = (qid: number) => result?.detail.find((d) => d.question_id === qid);

  return (
    <div>
      <Link to={`/papers/${paper.id}`} className="text-sm text-muted hover:text-brand">← 返回试卷</Link>
      <PageHeader
        title={result ? "作答结果" : `作答 · ${paper.title}`}
        desc={
          result
            ? undefined
            : `共 ${paper.questions?.length} 题 · 满分 ${paper.total_score} · 客观题自动批改，解答题对照参考答案自评。`
        }
        actions={result ? <Link to="/wrong" className="btn-ghost">查看错题本 →</Link> : undefined}
      />

      {/* 成绩卡 */}
      {result && (
        <div className="card p-6 mb-5 flex items-center gap-8">
          <div>
            <div className="text-xs text-muted uppercase tracking-wide">客观题得分</div>
            <div className="font-serif text-4xl text-fg mt-1 tnum">
              {result.score}<span className="text-muted text-xl"> / {result.total}</span>
            </div>
          </div>
          <div className="text-sm text-muted">
            答对 <span className="text-[#4e7d5b] dark:text-[#9fb38f] font-medium">{result.correct_count}</span>
            {" / "}{result.obj_count} 道客观题
            <div className="mt-1">解答题 {(paper.questions?.length || 0) - result.obj_count} 道，请对照参考答案自评。</div>
          </div>
        </div>
      )}

      <div className="space-y-4">
        {paper.questions?.map((q, i) => {
          const d = detailOf(q.id);
          const your = answers[q.id] || "";
          return (
            <div key={q.id} className="card p-5">
              <div className="flex items-center gap-2 mb-2.5">
                <span className="font-serif text-fg">{i + 1}.</span>
                <Badge className="border border-line text-muted">{QTYPE_LABEL[q.qtype]}</Badge>
                <DifficultyDots value={q.difficulty} />
                <span className="text-xs text-muted">{q.score} 分</span>
                {d && d.ok === true && <Badge className="bg-[#4e7d5b]/12 text-[#4e7d5b] dark:text-[#9fb38f]">✓ 正确</Badge>}
                {d && d.ok === false && <Badge className="bg-brand/12 text-brand">✕ 错误</Badge>}
                {d && d.ok === null && <Badge className="border border-line text-muted">主观题</Badge>}
              </div>
              <div className="text-gray-100 leading-relaxed mb-3"><TeX>{q.stem}</TeX></div>

              {/* 作答区 */}
              {!result ? (
                <AnswerInput q={q} value={your} onSet={(v) => set(q.id, v)} onMulti={(l) => toggleMulti(q.id, l)} />
              ) : (
                <ResultView q={q} detail={d} onExplain={() => setExplain(q)} />
              )}
            </div>
          );
        })}
      </div>

      {!result && (
        <div className="sticky bottom-0 mt-5 py-4 bg-ink/80 backdrop-blur">
          <button className="btn-primary w-full max-w-xs" onClick={submit} disabled={busy}>
            {busy ? "批改中…" : "提交并批改"}
          </button>
        </div>
      )}

      {explain && <ExplainDrawer question={explain} onClose={() => setExplain(null)} />}
    </div>
  );
}

function AnswerInput({ q, value, onSet, onMulti }: {
  q: Question; value: string; onSet: (v: string) => void; onMulti: (letter: string) => void;
}) {
  if (q.options && (q.qtype === "single" || q.qtype === "judge")) {
    return (
      <div className="grid sm:grid-cols-2 gap-2">
        {Object.entries(q.options).map(([k, v]) => (
          <label key={k} className={`flex items-center gap-2.5 border rounded-lg px-3 py-2 cursor-pointer transition-colors ${
            value === k ? "border-brand bg-brand/5" : "border-line hover:border-brand/40"
          }`}>
            <input type="radio" name={`q${q.id}`} checked={value === k} onChange={() => onSet(k)} className="accent-[var(--c-accent)]" />
            <span className="text-muted text-sm">{k}.</span>
            <span className="text-sm text-gray-200"><TeX>{v}</TeX></span>
          </label>
        ))}
      </div>
    );
  }
  if (q.options && q.qtype === "multiple") {
    const sel = new Set(value.split(""));
    return (
      <div className="grid sm:grid-cols-2 gap-2">
        {Object.entries(q.options).map(([k, v]) => (
          <label key={k} className={`flex items-center gap-2.5 border rounded-lg px-3 py-2 cursor-pointer transition-colors ${
            sel.has(k) ? "border-brand bg-brand/5" : "border-line hover:border-brand/40"
          }`}>
            <input type="checkbox" checked={sel.has(k)} onChange={() => onMulti(k)} className="accent-[var(--c-accent)]" />
            <span className="text-muted text-sm">{k}.</span>
            <span className="text-sm text-gray-200"><TeX>{v}</TeX></span>
          </label>
        ))}
      </div>
    );
  }
  if (q.qtype === "fill") {
    return (
      <input className="input max-w-sm" placeholder="填写答案…" value={value} onChange={(e) => onSet(e.target.value)} />
    );
  }
  return (
    <textarea className="input resize-none" rows={3} placeholder="写出解答过程…" value={value} onChange={(e) => onSet(e.target.value)} />
  );
}

function ResultView({ q, detail, onExplain }: {
  q: Question; detail: any; onExplain: () => void;
}) {
  return (
    <div className="text-sm space-y-1.5">
      <div>
        <span className="text-muted">你的作答：</span>
        <span className={detail?.ok === false ? "text-brand" : "text-gray-200"}>
          <TeX>{detail?.your || "（未作答）"}</TeX>
        </span>
      </div>
      <div>
        <span className="text-muted">参考答案：</span>
        <span className="text-[#4e7d5b] dark:text-[#9fb38f]"><TeX>{q.answer}</TeX></span>
      </div>
      {q.analysis && (
        <div className="text-muted">解析：<TeX>{q.analysis}</TeX></div>
      )}
      <button className="btn-ghost text-xs mt-1" onClick={onExplain}>AI 辅导讲解</button>
    </div>
  );
}
