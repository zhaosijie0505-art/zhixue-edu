import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../lib/api";
import { useAuth } from "../lib/auth";
import { PageHeader, Stat, Spinner } from "../components/ui";

interface Overview {
  classes: number;
  students: number;
  questions: number;
  papers: number;
  assignments: number;
  docs: number;
  by_difficulty: Record<string, number>;
  by_knowledge: { name: string; count: number }[];
}

export default function Dashboard() {
  const { user } = useAuth();
  const [data, setData] = useState<Overview | null>(null);

  useEffect(() => {
    api.get<Overview>("/stats/overview").then(setData).catch(() => {});
  }, []);

  if (!data) return <Spinner />;

  const maxKp = Math.max(1, ...data.by_knowledge.map((k) => k.count));
  const diffMax = Math.max(1, ...Object.values(data.by_difficulty));

  return (
    <div>
      <PageHeader
        title={`${user?.name}的工作台`}
        desc="一览题库、试卷与班级学情，从这里开始今天的备课。"
        actions={
          <Link to="/generate" className="btn-primary">
            开始组卷
          </Link>
        }
      />

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
        <Stat label="题库题目" value={data.questions} sub="可用于智能组卷" />
        <Stat label="我的试卷" value={data.papers} sub="已生成" />
        <Stat label="班级 / 学生" value={`${data.classes} / ${data.students}`} />
        <Stat label="知识库文档" value={data.docs} sub="MinIO 存储" />
      </div>

      <div className="grid md:grid-cols-2 gap-5">
        {/* knowledge distribution */}
        <div className="card p-6">
          <div className="flex items-center justify-between mb-5">
            <h3 className="font-medium text-white">题量分布 · 知识点 Top 8</h3>
            <Link to="/questions" className="text-xs text-brand hover:underline">
              查看题库 →
            </Link>
          </div>
          <div className="space-y-3">
            {data.by_knowledge.map((k) => (
              <div key={k.name}>
                <div className="flex justify-between text-xs mb-1">
                  <span className="text-gray-300">{k.name}</span>
                  <span className="text-muted">{k.count}</span>
                </div>
                <div className="h-1.5 bg-line overflow-hidden">
                  <div
                    className="h-full bg-brand"
                    style={{ width: `${(k.count / maxKp) * 100}%` }}
                  />
                </div>
              </div>
            ))}
            {data.by_knowledge.length === 0 && (
              <div className="text-muted text-sm">暂无数据</div>
            )}
          </div>
        </div>

        {/* difficulty */}
        <div className="card p-6">
          <h3 className="font-medium text-white mb-5">难度梯度</h3>
          <div className="flex items-end gap-3 h-44">
            {[1, 2, 3, 4, 5].map((d) => {
              const v = data.by_difficulty[String(d)] || 0;
              return (
                <div key={d} className="flex-1 flex flex-col items-center gap-2">
                  <div className="w-full flex items-end" style={{ height: "100%" }}>
                    <div
                      className="w-full bg-brand transition-all"
                      style={{ height: `${(v / diffMax) * 100}%`, minHeight: v ? 6 : 0 }}
                      title={`${v} 题`}
                    />
                  </div>
                  <div className="text-xs text-muted">{"★".repeat(d)}</div>
                  <div className="text-xs text-gray-300">{v}</div>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* quick actions */}
      <div className="grid md:grid-cols-3 gap-4 mt-5">
        {[
          { to: "/generate", t: "组卷", d: "按知识点与难度梯度自动选题成卷", i: "壹" },
          { to: "/questions", t: "题库", d: "录入 · 筛选 · 逐题精讲", i: "贰" },
          { to: "/knowledge", t: "知识库", d: "教材与题源归档入库", i: "叁" },
        ].map((a) => (
          <Link
            key={a.to}
            to={a.to}
            className="card p-5 hover:border-brand transition-colors group"
          >
            <div className="font-serif text-2xl text-brand mb-3 leading-none">{a.i}</div>
            <div className="font-serif text-[17px] text-fg group-hover:text-brand transition-colors">
              {a.t}
            </div>
            <div className="text-sm text-muted mt-1 leading-relaxed">{a.d}</div>
          </Link>
        ))}
      </div>
    </div>
  );
}
