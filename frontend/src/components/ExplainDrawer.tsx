import { useEffect, useRef, useState } from "react";
import renderMathInElement from "katex/contrib/auto-render";
import "katex/dist/katex.min.css";
import { Question, getToken } from "../lib/api";
import TeX from "./TeX";

const MODES = [
  { key: "step", label: "分步精解" },
  { key: "simple", label: "通俗解释" },
  { key: "socratic", label: "引导启发" },
];

type Msg = { role: "user" | "assistant"; content: string };

// 渲染 LLM 输出的 HTML，并对其中的 $...$ / $$...$$ 用 KaTeX 排版
function HtmlMath({ html }: { html: string }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!ref.current) return;
    try {
      renderMathInElement(ref.current, {
        delimiters: [
          { left: "$$", right: "$$", display: true },
          { left: "$", right: "$", display: false },
          { left: "\\(", right: "\\)", display: false },
          { left: "\\[", right: "\\]", display: true },
        ],
        throwOnError: false,
      });
    } catch {}
  }, [html]);
  return <div className="md" ref={ref} dangerouslySetInnerHTML={{ __html: html }} />;
}

export default function ExplainDrawer({
  question,
  onClose,
}: {
  question: Question;
  onClose: () => void;
}) {
  const [mode, setMode] = useState("step");
  const [messages, setMessages] = useState<Msg[]>([]);
  const [busy, setBusy] = useState(false);
  const [input, setInput] = useState("");
  const scrollRef = useRef<HTMLDivElement>(null);
  const abortRef = useRef<AbortController | null>(null);

  // 流式请求：history 为可见对话（不含开场指令），新回复逐 token 追加
  const stream = async (history: Msg[]) => {
    setBusy(true);
    setMessages((m) => [...m, { role: "assistant", content: "" }]);
    const ctrl = new AbortController();
    abortRef.current = ctrl;
    try {
      const res = await fetch("/api/ai/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${getToken()}` },
        body: JSON.stringify({ question_id: question.id, mode, history }),
        signal: ctrl.signal,
      });
      if (!res.ok || !res.body) throw new Error("讲解服务不可用");
      const reader = res.body.getReader();
      const dec = new TextDecoder();
      let buf = "";
      const setLast = (fn: (prev: string) => string) =>
        setMessages((m) => {
          const copy = [...m];
          const last = copy[copy.length - 1];
          copy[copy.length - 1] = { ...last, content: fn(last.content) };
          return copy;
        });
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buf += dec.decode(value, { stream: true });
        const parts = buf.split("\n\n");
        buf = parts.pop() ?? "";
        for (const part of parts) {
          const line = part.trim();
          if (!line.startsWith("data:")) continue;
          let obj: any;
          try { obj = JSON.parse(line.slice(5).trim()); } catch { continue; }
          if (obj.type === "delta" && obj.text) setLast((c) => c + obj.text);
          else if (obj.type === "error") setLast(() => "（" + (obj.message || "讲解失败") + "）");
          // obj.type === "done" → 结束（将来可携带 usage / message id）
        }
      }
    } catch (e: any) {
      if (e.name !== "AbortError") {
        setMessages((m) => {
          const copy = [...m];
          copy[copy.length - 1] = { role: "assistant", content: "（讲解失败：" + e.message + "）" };
          return copy;
        });
      }
    } finally {
      setBusy(false);
    }
  };

  // 开场讲解 / 切换讲法时重置对话
  const restart = (m: string) => {
    abortRef.current?.abort();
    setMode(m);
  };
  useEffect(() => {
    setMessages([]);
    stream([]);
    return () => abortRef.current?.abort();
    // eslint-disable-next-line
  }, [mode]);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight });
  }, [messages]);

  const ask = () => {
    const text = input.trim();
    if (!text || busy) return;
    setInput("");
    const next: Msg[] = [...messages, { role: "user", content: text }];
    setMessages(next);
    stream(next);
  };

  return (
    <div className="fixed inset-0 z-50 flex justify-end">
      <div className="absolute inset-0 bg-black/50 backdrop-blur-sm" onClick={onClose} />
      <div className="relative w-full max-w-lg bg-panel border-l border-line h-full flex flex-col shadow-soft animate-[slidein_.2s_ease]">
        <style>{`@keyframes slidein{from{transform:translateX(20px);opacity:.6}to{transform:none;opacity:1}}`}</style>

        {/* header */}
        <div className="border-b border-line px-5 py-4 flex items-center justify-between shrink-0">
          <div className="flex items-center gap-2.5">
            <span className="font-serif text-brand text-lg leading-none">释</span>
            <span className="font-serif text-fg text-[17px]">AI 辅导</span>
          </div>
          <button className="text-muted hover:text-brand" onClick={onClose}>✕</button>
        </div>

        {/* mode tabs */}
        <div className="px-5 pt-3 flex gap-2 shrink-0">
          {MODES.map((m) => (
            <button
              key={m.key}
              onClick={() => restart(m.key)}
              disabled={busy && mode !== m.key}
              className={`btn text-xs border ${
                mode === m.key ? "bg-brand/10 border-brand text-brand" : "border-line text-muted hover:border-brand/50"
              }`}
            >
              {m.label}
            </button>
          ))}
        </div>

        {/* 题目卡 */}
        <div className="px-5 pt-3 shrink-0">
          <div className="card p-3 text-sm">
            <div className="text-fg leading-relaxed"><TeX>{question.stem}</TeX></div>
            <div className="text-xs text-[#4e7d5b] dark:text-[#9fb38f] mt-1.5">答案：<TeX>{question.answer}</TeX></div>
          </div>
        </div>

        {/* 对话区 */}
        <div ref={scrollRef} className="flex-1 overflow-y-auto px-5 py-4 space-y-4 min-h-0">
          {messages.map((m, i) =>
            m.role === "user" ? (
              <div key={i} className="flex justify-end">
                <div className="max-w-[85%] rounded-lg rounded-tr-sm px-3 py-2 text-sm text-white" style={{ background: "var(--c-btn)" }}>
                  {m.content}
                </div>
              </div>
            ) : (
              <div key={i} className="max-w-[92%]">
                {!m.content ? (
                  <div className="flex items-center gap-2 text-muted text-sm py-2">
                    <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-line border-t-brand" />
                    正在思考…
                  </div>
                ) : (
                  <HtmlMath html={m.content} />
                )}
              </div>
            )
          )}
        </div>

        {/* 追问输入 */}
        <div className="border-t border-line px-4 py-3 shrink-0">
          <div className="flex items-end gap-2">
            <textarea
              className="input resize-none !py-2 max-h-28"
              rows={1}
              placeholder="继续追问，例如：第三步为什么用勾股定理？"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); ask(); }
              }}
            />
            <button className="btn-primary shrink-0" onClick={ask} disabled={busy || !input.trim()}>
              {busy ? "…" : "发送"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
