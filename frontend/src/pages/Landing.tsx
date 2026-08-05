import { Link } from "react-router-dom";
import { useAuth } from "../lib/auth";
import { CURRICULA } from "../lib/scope";

const FEATURES = [
  {
    icon: "∮",
    title: "多体系全科",
    desc: "国内高考全科与 A-Level、IB、澳洲四州课程体系一键切换，语数英理化生政史地全覆盖。",
  },
  {
    icon: "◈",
    title: "题库与知识图谱",
    desc: "结构化题目按知识点、难度、题型组织；AI 按官方考纲生成知识点体系并批量出题。",
  },
  {
    icon: "卷",
    title: "智能组卷",
    desc: "选定知识点、难度区间与题型配比，秒级成卷，按难度梯度自动排版导出。",
  },
  {
    icon: "讲",
    title: "AI 逐题精讲",
    desc: "分步精解、通俗解释、苏格拉底式引导三种讲法，按学科自动切换讲解人设。",
  },
  {
    icon: "批",
    title: "作业与批改",
    desc: "试卷一键布置到班级，在线作答、客观题自动批改，错题自动归集成册。",
  },
  {
    icon: "库",
    title: "校本知识库",
    desc: "教材、教辅、试卷拖拽上传对象存储，支持从文档 AI 抽题直接入库。",
  },
];

function Seal() {
  return (
    <div
      className="relative h-9 w-9 rounded-[7px] grid place-items-center text-white font-serif text-lg shadow-seal"
      style={{ background: "var(--c-accent)" }}
    >
      <span className="absolute inset-[3px] rounded-[4px] border border-white/30" />
      <span className="relative leading-none">智</span>
    </div>
  );
}

export default function Landing() {
  const { user } = useAuth();

  return (
    <div className="min-h-screen bg-panel">
      {/* ── 顶栏 ── */}
      <header className="max-w-5xl mx-auto px-6 py-5 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Seal />
          <div>
            <div className="font-serif text-[17px] font-semibold text-fg leading-none">
              智学全科
            </div>
            <div className="text-[10px] text-muted leading-none mt-1 tracking-wide">
              教学辅助系统
            </div>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <a
            className="btn-ghost !py-1.5 !px-4 text-sm"
            href="https://github.com/zhaosijie0505-art/zhixue-edu"
            target="_blank"
            rel="noreferrer"
          >
            GitHub
          </a>
          {user ? (
            <Link className="btn-primary !py-1.5 !px-4 text-sm" to="/">
              进入工作台
            </Link>
          ) : (
            <Link className="btn-primary !py-1.5 !px-4 text-sm" to="/login">
              登录
            </Link>
          )}
        </div>
      </header>

      {/* ── Hero ── */}
      <section className="max-w-5xl mx-auto px-6 pt-16 pb-14 text-center">
        <div className="text-xs text-brand tracking-[0.3em] uppercase mb-6">
          All-Subject Teaching Assistant
        </div>
        <h1 className="font-serif text-[44px] md:text-[56px] font-semibold text-fg leading-[1.15] tracking-tight">
          为每一堂课，
          <br className="md:hidden" />
          备一份<span className="text-brand">好卷</span>。
        </h1>
        <p className="text-muted mt-6 leading-loose max-w-xl mx-auto">
          面向中小学教师的 AI 全科教学辅助系统——以知识图谱驱动的智能组卷为核心，
          按知识点与难度梯度自动选题成卷，逐题精讲、错题归集，
          把备课的力气留给真正重要的事。
        </p>
        <div className="mt-9 flex items-center justify-center gap-3">
          <Link className="btn-primary !px-7" to={user ? "/" : "/login"}>
            立即体验
          </Link>
          <a
            className="btn-ghost !px-7"
            href="https://github.com/zhaosijie0505-art/zhixue-edu"
            target="_blank"
            rel="noreferrer"
          >
            查看源码
          </a>
        </div>
        <div className="mt-10 flex flex-wrap justify-center gap-2">
          {CURRICULA.map((c) => (
            <span key={c.id} className="chip border border-line text-muted">
              {c.short}
            </span>
          ))}
        </div>
      </section>

      {/* ── 功能 ── */}
      <section className="max-w-5xl mx-auto px-6 pb-20">
        <div className="grid md:grid-cols-3 gap-4">
          {FEATURES.map((f) => (
            <div
              key={f.title}
              className="border border-line rounded-lg p-6 bg-transparent"
            >
              <div
                className="h-9 w-9 rounded-[7px] grid place-items-center font-serif text-lg mb-4"
                style={{
                  background: "var(--c-accent-soft)",
                  color: "var(--c-accent)",
                }}
              >
                {f.icon}
              </div>
              <div className="font-serif font-semibold text-fg">{f.title}</div>
              <p className="text-sm text-muted mt-2 leading-relaxed">{f.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* ── 页脚 ── */}
      <footer className="border-t border-line">
        <div className="max-w-5xl mx-auto px-6 py-8 flex flex-col md:flex-row items-center justify-between gap-3 text-xs text-muted tracking-wide">
          <span>© 2026 智学全科 · 面向中学教师的全科教学辅助系统</span>
          <span>
            MIT License ·{" "}
            <a
              className="underline hover:text-fg"
              href="https://github.com/zhaosijie0505-art/zhixue-edu"
              target="_blank"
              rel="noreferrer"
            >
              github.com/zhaosijie0505-art/zhixue-edu
            </a>
          </span>
        </div>
      </footer>
    </div>
  );
}
