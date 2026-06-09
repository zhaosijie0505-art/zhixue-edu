import { useEffect, useState } from "react";
import { api, WrongQuestion, Question } from "../lib/api";
import { PageHeader, Spinner, Empty, Badge, DifficultyDots, QTYPE_LABEL } from "../components/ui";
import TeX from "../components/TeX";
import ExplainDrawer from "../components/ExplainDrawer";

export default function WrongBook() {
  const [items, setItems] = useState<WrongQuestion[] | null>(null);
  const [explain, setExplain] = useState<Question | null>(null);

  useEffect(() => {
    api.get<WrongQuestion[]>("/submissions/wrong").then(setItems).catch(() => setItems([]));
  }, []);

  return (
    <div>
      <PageHeader
        title="错题本"
        desc="自动归集你做错的客观题 · 对照正确答案与解析，点「AI 辅导」彻底弄懂。"
      />
      {items === null ? (
        <Spinner />
      ) : items.length === 0 ? (
        <Empty title="还没有错题" hint="去作答一份试卷，做错的客观题会自动收进这里。" />
      ) : (
        <div className="space-y-4">
          <div className="text-xs text-muted">共 {items.length} 道错题</div>
          {items.map((w) => (
            <div key={w.question.id} className="card p-5">
              <div className="flex items-center gap-2 mb-2.5">
                <Badge className="border border-line text-muted">{QTYPE_LABEL[w.question.qtype]}</Badge>
                <DifficultyDots value={w.question.difficulty} />
                <span className="text-xs text-muted">
                  {new Date(w.answered_at).toLocaleDateString()} 答错
                </span>
              </div>
              <div className="text-gray-100 leading-relaxed mb-2.5"><TeX>{w.question.stem}</TeX></div>
              {w.question.options && (
                <div className="grid sm:grid-cols-2 gap-x-6 gap-y-1 mb-2.5 text-sm text-gray-300">
                  {Object.entries(w.question.options).map(([k, v]) => (
                    <div key={k} className={w.question.answer === k ? "text-[#4e7d5b] dark:text-[#9fb38f]" : ""}>
                      <span className="text-muted mr-1.5">{k}.</span><TeX>{v}</TeX>
                    </div>
                  ))}
                </div>
              )}
              <div className="text-sm flex flex-wrap gap-x-6 gap-y-1">
                <span><span className="text-muted">你的作答：</span><span className="text-brand"><TeX>{w.your_answer || "未作答"}</TeX></span></span>
                <span><span className="text-muted">正确答案：</span><span className="text-[#4e7d5b] dark:text-[#9fb38f]"><TeX>{w.question.answer}</TeX></span></span>
              </div>
              <button className="btn-ghost text-xs mt-3" onClick={() => setExplain(w.question)}>AI 辅导讲解</button>
            </div>
          ))}
        </div>
      )}
      {explain && <ExplainDrawer question={explain} onClose={() => setExplain(null)} />}
    </div>
  );
}
