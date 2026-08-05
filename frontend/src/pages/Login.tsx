import { useState } from "react";
import { useNavigate, Navigate } from "react-router-dom";
import { useAuth } from "../lib/auth";

export default function Login() {
  const { login, user } = useAuth();
  const nav = useNavigate();
  const [username, setUsername] = useState("teacher");
  const [password, setPassword] = useState("teacher123");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  if (user) return <Navigate to="/" replace />;

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr("");
    setBusy(true);
    try {
      await login(username, password);
      nav("/");
    } catch (e: any) {
      setErr(e.message || "登录失败");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen grid lg:grid-cols-2">
      {/* left: 卷面封面 */}
      <div className="hidden lg:flex flex-col justify-between p-14 border-r border-line relative overflow-hidden bg-panel">
        {/* 装订孔暗示：左缘竖排点 */}
        <div className="absolute left-5 top-0 h-full flex flex-col justify-center gap-6 opacity-30">
          {Array.from({ length: 7 }).map((_, i) => (
            <span key={i} className="w-1.5 h-1.5 rounded-full border border-muted" />
          ))}
        </div>

        <div className="relative flex items-center gap-3 pl-6">
          <div className="relative h-9 w-9 rounded-[7px] grid place-items-center text-white font-serif text-lg shadow-seal"
            style={{ background: "var(--c-accent)" }}>
            <span className="absolute inset-[3px] rounded-[4px] border border-white/30" />
            <span className="relative leading-none">智</span>
          </div>
          <span className="font-serif text-lg font-semibold text-fg">智学 · 全科教学辅助系统</span>
        </div>

        <div className="relative max-w-md pl-6">
          <div className="text-xs text-brand tracking-[0.3em] uppercase mb-5">
            All-Subject Teaching Assistant
          </div>
          <h1 className="font-serif text-[44px] font-semibold text-fg leading-[1.15] tracking-tight">
            为每一堂课，
            <br />
            备一份<span className="text-brand">好卷</span>。
          </h1>
          <p className="text-muted mt-6 leading-loose">
            国内高中与 A-Level、IB、VCE 多体系全科，按知识点与难度梯度自动选题成卷，逐题精讲、错题归集，
            把备课的力气留给真正重要的事。
          </p>
          <div className="mt-9 flex flex-wrap gap-2">
            {["国内", "A-Level", "IB", "VCE", "组卷", "题库", "学情"].map((t) => (
              <span key={t} className="chip border border-line text-muted">
                {t}
              </span>
            ))}
          </div>
        </div>

        <div className="relative text-xs text-muted pl-6 tracking-wide">
          © 2026 智学全科 · 面向中学教师的全科教学辅助系统
        </div>
      </div>

      {/* right: form */}
      <div className="flex items-center justify-center p-8">
        <div className="w-full max-w-sm page-rise">
          <div className="lg:hidden flex items-center gap-2.5 mb-8">
            <div className="relative h-9 w-9 grid place-items-center text-white font-serif text-lg shadow-seal"
              style={{ background: "var(--c-accent)" }}>
              <span className="absolute inset-[3px] border border-white/30" />
              <span className="relative leading-none">智</span>
            </div>
            <span className="font-serif text-lg font-semibold text-fg">智学全科</span>
          </div>

          <h2 className="font-serif text-2xl font-semibold text-fg">欢迎回来</h2>
          <p className="text-muted text-sm mt-2">登录你的备课工作台</p>

          <form onSubmit={submit} className="mt-7 space-y-4">
            <div>
              <label className="label">用户名</label>
              <input
                className="input"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                autoFocus
              />
            </div>
            <div>
              <label className="label">密码</label>
              <input
                className="input"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </div>
            {err && (
              <div className="text-sm text-red-400 bg-red-500/10 border border-red-500/20 rounded-lg px-3 py-2">
                {err}
              </div>
            )}
            <button className="btn-primary w-full" disabled={busy}>
              {busy ? "登录中…" : "登录"}
            </button>
          </form>

          <div className="mt-6 text-xs text-muted bg-white/[0.03] border border-line rounded-lg px-3 py-2.5 leading-relaxed">
            <span className="text-gray-300">演示账号</span>　教师 <code className="text-brand">teacher / teacher123</code>
            　·　管理员 <code className="text-brand">admin / admin123</code>
          </div>
        </div>
      </div>
    </div>
  );
}
