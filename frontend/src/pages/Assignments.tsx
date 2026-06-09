import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, Assignment } from "../lib/api";
import { PageHeader, Spinner, Empty, Badge } from "../components/ui";

export default function Assignments() {
  const [items, setItems] = useState<Assignment[] | null>(null);

  useEffect(() => {
    api.get<Assignment[]>("/assignments").then(setItems).catch(() => setItems([]));
  }, []);

  return (
    <div>
      <PageHeader
        title="作业管理"
        desc="已布置的作业与考试 · 可跟踪班级完成情况。"
        actions={<Link to="/papers" className="btn-primary">从试卷布置</Link>}
      />
      {items === null ? (
        <Spinner />
      ) : items.length === 0 ? (
        <Empty title="还没有布置作业" hint="进入「我的试卷」，选择一份试卷布置给班级。" />
      ) : (
        <div className="card divide-y divide-line">
          {items.map((a) => (
            <div key={a.id} className="p-5 flex items-center justify-between gap-4">
              <div>
                <div className="font-serif text-[17px] text-fg">{a.title}</div>
                <div className="text-sm text-muted mt-1 flex flex-wrap gap-x-4">
                  <span>班级：{a.class_name}</span>
                  <span>布置于 {new Date(a.created_at).toLocaleDateString()}</span>
                  {a.due_at && <span>截止 {new Date(a.due_at).toLocaleString()}</span>}
                </div>
              </div>
              <Badge
                className={
                  a.status === "open"
                    ? "bg-[#4e7d5b]/12 text-[#4e7d5b] dark:text-[#9fb38f]"
                    : "border border-line text-muted"
                }
              >
                {a.status === "open" ? "进行中" : "已截止"}
              </Badge>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
