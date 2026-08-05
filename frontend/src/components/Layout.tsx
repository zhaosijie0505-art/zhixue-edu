import { NavLink, Outlet, useMatch, useLocation } from "react-router-dom";
import { useAuth } from "../lib/auth";
import { useTheme } from "../lib/theme";
import { useScope, CURRICULA } from "../lib/scope";

const NAV = [
  { to: "/", label: "概览", en: "Overview", end: true },
  { to: "/questions", label: "题库", en: "Items" },
  { to: "/generate", label: "智能组卷", en: "Assemble" },
  { to: "/papers", label: "我的试卷", en: "Papers" },
  // { to: "/assignments", label: "作业管理", en: "Homework" },
  // { to: "/wrong", label: "错题本", en: "Wrong Book" },
  // { to: "/classes", label: "教学管理", en: "Classes" },
];

const KNOWLEDGE_SUB = [
  { to: "/knowledge/teaching", label: "教材", en: "Textbooks" },
  { to: "/knowledge/questions", label: "题源库", en: "Sources" },
];

export default function Layout() {
  const { user, logout } = useAuth();
  const { theme, toggle } = useTheme();
  const { curriculum, subject, subjects, setCurriculum, setSubject } = useScope();
  const knowledgeMatch = useMatch("/knowledge/*");
  const loc = useLocation();

  return (
    <div className="flex min-h-screen">
      {/* ── 侧栏：装订线左缘 ── */}
      <aside className="w-60 shrink-0 border-r border-line px-3 py-6 flex flex-col fixed h-full bg-panel">
        {/* 印章 + 刊名 */}
        <div className="px-2 mb-7 flex items-center gap-3">
          <div className="relative h-9 w-9 rounded-[7px] grid place-items-center text-white font-serif text-lg shadow-seal"
            style={{ background: "var(--c-accent)" }}>
            <span className="absolute inset-[3px] rounded-[4px] border border-white/30" />
            <span className="relative leading-none">智</span>
          </div>
          <div>
            <div className="font-serif text-[17px] font-semibold text-fg leading-none">智学全科</div>
            <div className="text-[10px] text-muted leading-none mt-1 tracking-wide">
              教学辅助系统
            </div>
          </div>
        </div>

        {/* 课程体系 + 学科 切换 */}
        <div className="px-1 mb-6">
          <div className="text-[10px] text-muted mb-1.5 tracking-wide">课程体系</div>
          <select
            className="input !py-1.5 !text-[13px] mb-3 !font-sans"
            value={curriculum.id}
            onChange={(e) => setCurriculum(e.target.value)}
          >
            {CURRICULA.map((c) => (
              <option key={c.id} value={c.id}>{c.label}</option>
            ))}
          </select>

          <div className="text-[10px] text-muted mb-1.5 tracking-wide">学科</div>
          <div className="grid grid-cols-2 gap-1.5">
            {subjects.map((s) => {
              const active = s.id === subject.id;
              return (
                <button
                  key={s.id}
                  onClick={() => setSubject(s.id)}
                  className={`flex items-center gap-1.5 rounded border px-2 py-1.5 text-[13px] transition-colors ${
                    active
                      ? "border-brand text-brand font-medium"
                      : "border-line text-muted hover:text-fg"
                  }`}
                  style={active ? { background: "var(--c-accent-soft)" } : undefined}
                >
                  <span className="font-serif text-[15px] leading-none">{s.icon}</span>
                  {s.label}
                </button>
              );
            })}
          </div>
        </div>

        {/* 目录 */}
        <div className="px-1 mb-1.5 text-[10px] text-muted tracking-wide">目录</div>
        <nav className="flex flex-col gap-0.5">
          {NAV.map((n, i) => (
            <NavLink
              key={n.to}
              to={n.to}
              end={n.end}
              className={({ isActive }) => `nav-link ${isActive ? "nav-link-active" : ""}`}
            >
              <span className="font-serif text-[11px] text-muted tnum w-5">
                {String(i + 1).padStart(2, "0")}
              </span>
              <span className="flex-1">{n.label}</span>
              <span className="text-[9px] text-muted/60 tracking-wider uppercase">{n.en}</span>
            </NavLink>
          ))}

          {/* 知识库 */}
          <div className="mt-1.5">
            <div className={`flex items-center gap-3 px-3 py-2 text-sm ${knowledgeMatch ? "text-fg" : "text-muted"}`}>
              <span className="font-serif text-[11px] text-muted tnum w-5">08</span>
              <span className="flex-1">知识库</span>
              <span className="text-[9px] text-muted/60 tracking-wider uppercase">Library</span>
            </div>
            <div className="pl-5 flex flex-col gap-0.5">
              {KNOWLEDGE_SUB.map((k) => (
                <NavLink
                  key={k.to}
                  to={k.to}
                  className={({ isActive }) => `nav-link py-1.5 !pl-3 ${isActive ? "nav-link-active" : ""}`}
                >
                  <span className="w-1 h-1 rounded-full bg-current opacity-50" />
                  <span className="flex-1">{k.label}</span>
                </NavLink>
              ))}
            </div>
          </div>
        </nav>

        {/* 用户 */}
        <div className="mt-auto rule-t pt-3">
          <div className="flex items-center gap-2.5 px-2 py-1.5">
            <div className="h-8 w-8 rounded-full border border-line grid place-items-center font-serif text-sm text-fg">
              {user?.name?.[0] || "U"}
            </div>
            <div className="min-w-0 flex-1">
              <div className="text-sm text-fg truncate">{user?.name}</div>
              <div className="text-[11px] text-muted">
                {user?.role === "admin" ? "管理员" : "教师"}
              </div>
            </div>
            <button
              onClick={toggle}
              title={theme === "dark" ? "切换纸张" : "切换墨板"}
              className="text-muted hover:text-brand text-sm px-1 transition-colors"
            >
              {theme === "dark" ? "☉" : "☾"}
            </button>
            <button onClick={logout} title="退出" className="text-muted hover:text-brand text-xs px-1 transition-colors">
              ⎋
            </button>
          </div>
        </div>
      </aside>

      {/* ── 正文 ── */}
      <main className="flex-1 ml-60 min-w-0">
        <div key={loc.pathname} className="max-w-6xl mx-auto px-10 py-10 page-rise">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
