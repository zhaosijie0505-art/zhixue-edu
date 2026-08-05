import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, Paper } from "../lib/api";
import { PageHeader, Spinner, Empty, Badge } from "../components/ui";
import { useScope } from "../lib/scope";

export default function Papers() {
  const { curriculum, subject } = useScope();
  const [items, setItems] = useState<Paper[] | null>(null);
  const nav = useNavigate();

  const load = () => {
    setItems(null);
    api
      .get<Paper[]>(`/papers?curriculum=${curriculum.id}&subject=${subject.id}`)
      .then(setItems)
      .catch(() => setItems([]));
  };
  useEffect(() => { load(); }, [curriculum.id, subject.id]);

  const del = async (id: number) => {
    if (!confirm("确定删除这份试卷？")) return;
    await api.del(`/papers/${id}`);
    load();
  };

  const rename = async (p: Paper) => {
    const t = prompt("重命名试卷", p.title);
    if (t === null || !t.trim()) return;
    await api.patch(`/papers/${p.id}`, { title: t.trim() });
    load();
  };

  return (
    <div>
      <PageHeader
        title="我的试卷"
        desc="历史生成的试卷 · 可查看详情、布置为作业或导出。"
        actions={
          <>
            <Badge className="bg-brand/15 text-brand self-center">
              {curriculum.short} · {subject.label}
            </Badge>
            <Link to="/generate" className="btn-primary">开始组卷</Link>
          </>
        }
      />
      {items === null ? (
        <Spinner />
      ) : items.length === 0 ? (
        <Empty title="还没有试卷" hint="去「智能组卷」生成你的第一份试卷。" />
      ) : (
        <div className="grid md:grid-cols-2 gap-4">
          {items.map((p) => (
            <div key={p.id} className="card p-5 hover:border-brand transition-colors">
              <div className="flex items-start justify-between">
                <Link to={`/papers/${p.id}`} className="font-serif text-[17px] text-fg hover:text-brand">
                  {p.title}
                </Link>
                <div className="flex gap-3 shrink-0">
                  <button className="text-muted hover:text-brand text-sm" onClick={() => rename(p)}>
                    重命名
                  </button>
                  <button className="text-muted hover:text-red-400 text-sm" onClick={() => del(p.id)}>
                    删除
                  </button>
                </div>
              </div>
              <div className="text-sm text-muted mt-2 flex flex-wrap gap-x-4 gap-y-1">
                <span>{p.question_ids.length} 题</span>
                <span>满分 {p.total_score}</span>
                <span>{p.duration} 分钟</span>
                <span>{new Date(p.created_at).toLocaleDateString()}</span>
              </div>
              <div className="mt-4 flex gap-2">
                <Link to={`/papers/${p.id}`} className="btn-ghost text-xs">查看 / 布置</Link>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
