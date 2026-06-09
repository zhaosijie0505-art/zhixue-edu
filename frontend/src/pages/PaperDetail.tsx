import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { api, Paper, ClassItem } from "../lib/api";
import {
  PageHeader, Spinner, DifficultyDots, Badge, QTYPE_LABEL,
} from "../components/ui";
import TeX from "../components/TeX";
import { toast } from "../lib/toast";

// ── PDF export modal ──
function PdfExportModal({ paper, onClose }: { paper: Paper; onClose: () => void }) {
  const [school, setSchool] = useState("");
  const [teacher, setTeacher] = useState("");
  const [className, setClassName] = useState("");
  const [answerSpace, setAnswerSpace] = useState("medium");
  const [showAnswer, setShowAnswer] = useState(false);
  const [busy, setBusy] = useState(false);

  const submit = async () => {
    setBusy(true);
    try {
      await api.downloadPdf(paper.id, {
        school, teacher, class_name: className,
        answer_space: answerSpace, show_answer: showAnswer,
      });
      toast("PDF 已下载");
      onClose();
    } catch (e: any) {
      toast(e.message || "导出失败");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 grid place-items-center p-4">
      <div className="absolute inset-0 bg-black/50 backdrop-blur-sm" onClick={onClose} />
      <div className="relative card w-full max-w-md p-6">
        <h3 className="font-serif text-lg text-fg mb-4">导出试卷 PDF</h3>
        <div className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="label">学校名称</label>
              <input className="input" placeholder="可选" value={school} onChange={e => setSchool(e.target.value)} />
            </div>
            <div>
              <label className="label">教师姓名</label>
              <input className="input" placeholder="可选" value={teacher} onChange={e => setTeacher(e.target.value)} />
            </div>
          </div>
          <div>
            <label className="label">班级</label>
            <input className="input" placeholder="可选" value={className} onChange={e => setClassName(e.target.value)} />
          </div>
          <div>
            <label className="label">答题区间大小</label>
            <select className="input" value={answerSpace} onChange={e => setAnswerSpace(e.target.value)}>
              <option value="small">紧凑（适合参考卷）</option>
              <option value="medium">标准（适合考试）</option>
              <option value="large">宽松（适合练习）</option>
            </select>
          </div>
          <label className="flex items-center gap-2.5 cursor-pointer select-none">
            <input type="checkbox" className="h-4 w-4 rounded" checked={showAnswer} onChange={e => setShowAnswer(e.target.checked)} />
            <span className="text-sm text-fg">附带答案与解析（教师版）</span>
          </label>
        </div>
        <div className="flex justify-end gap-2 mt-6">
          <button className="btn-ghost" onClick={onClose}>取消</button>
          <button className="btn-primary" onClick={submit} disabled={busy}>
            {busy ? "生成中…" : "生成 PDF"}
          </button>
        </div>
      </div>
    </div>
  );
}

export default function PaperDetail() {
  const { id } = useParams();
  const [paper, setPaper] = useState<Paper | null>(null);
  const [showAssign, setShowAssign] = useState(false);
  const [showPdfModal, setShowPdfModal] = useState(false);

  useEffect(() => {
    api.get<Paper>(`/papers/${id}`).then(setPaper);
  }, [id]);

  if (!paper) return <Spinner />;

  return (
    <div>
      <Link to="/papers" className="text-sm text-muted hover:text-white">← 返回试卷列表</Link>
      <PageHeader
        title={paper.title}
        desc={`共 ${paper.questions?.length} 题 · 满分 ${paper.total_score} 分 · 建议用时 ${paper.duration} 分钟`}
        actions={
          <>
            <button className="btn-ghost" onClick={() => setShowPdfModal(true)}>导出 PDF</button>
            <button className="btn-primary" onClick={() => setShowAssign(true)}>布置作业</button>
          </>
        }
      />

      <div className="card p-8 space-y-6">
        {paper.questions?.map((q, i) => (
          <div key={q.id} className="pb-6 border-b border-line last:border-0 last:pb-0">
            <div className="flex items-center gap-2 mb-2">
              <span className="font-serif text-fg">{i + 1}.</span>
              <Badge className="border border-line text-muted">{QTYPE_LABEL[q.qtype]}</Badge>
              <DifficultyDots value={q.difficulty} />
              <span className="text-xs text-muted">{q.score} 分</span>
            </div>
            <div className="text-gray-100 leading-relaxed"><TeX>{q.stem}</TeX></div>
            {q.options && (
              <div className="grid sm:grid-cols-2 gap-x-6 gap-y-1 mt-2.5 text-sm text-gray-300">
                {Object.entries(q.options).map(([k, v]) => (
                  <div key={k}><span className="text-muted mr-1.5">{k}.</span><TeX>{v}</TeX></div>
                ))}
              </div>
            )}
            <details className="mt-3 group">
              <summary className="text-xs text-brand cursor-pointer select-none">显示答案与解析</summary>
              <div className="mt-2 text-sm bg-ink border border-line rounded-lg p-3">
                <div className="text-[#4e7d5b] dark:text-[#9fb38f]">答案：<TeX>{q.answer}</TeX></div>
                {q.analysis && <div className="text-muted mt-1">解析：<TeX>{q.analysis}</TeX></div>}
              </div>
            </details>
          </div>
        ))}
      </div>

      {showPdfModal && (
        <PdfExportModal paper={paper} onClose={() => setShowPdfModal(false)} />
      )}
      {showAssign && (
        <AssignModal paperId={paper.id} title={paper.title} onClose={() => setShowAssign(false)} />
      )}
    </div>
  );
}

function AssignModal({
  paperId,
  title,
  onClose,
}: {
  paperId: number;
  title: string;
  onClose: () => void;
}) {
  const [classes, setClasses] = useState<ClassItem[]>([]);
  const [classId, setClassId] = useState("");
  const [due, setDue] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");

  useEffect(() => {
    api.get<ClassItem[]>("/classes").then((c) => {
      setClasses(c);
      if (c[0]) setClassId(String(c[0].id));
    });
  }, []);

  const submit = async () => {
    setErr("");
    setBusy(true);
    try {
      await api.post("/assignments", {
        title,
        paper_id: paperId,
        class_id: Number(classId),
        due_at: due ? new Date(due).toISOString() : null,
      });
      toast("作业已布置，学生将在作业列表看到这份试卷");
      onClose();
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
        <h3 className="font-serif text-lg text-fg mb-4">布置作业</h3>
        <div className="space-y-4">
          <div>
            <label className="label">选择班级</label>
            <select className="input" value={classId} onChange={(e) => setClassId(e.target.value)}>
              {classes.map((c) => (
                <option key={c.id} value={c.id}>{c.name}（{c.student_count} 人）</option>
              ))}
            </select>
          </div>
          <div>
            <label className="label">截止时间（可选）</label>
            <input type="datetime-local" className="input" value={due} onChange={(e) => setDue(e.target.value)} />
          </div>
          {err && <div className="text-sm text-red-500">{err}</div>}
        </div>
        <div className="flex justify-end gap-2 mt-6">
          <button className="btn-ghost" onClick={onClose}>取消</button>
          <button className="btn-primary" onClick={submit} disabled={busy || !classId}>
            {busy ? "布置中…" : "确认布置"}
          </button>
        </div>
      </div>
    </div>
  );
}
