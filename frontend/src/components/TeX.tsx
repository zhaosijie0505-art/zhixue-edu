import katex from "katex";
import "katex/dist/katex.min.css";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";

function renderMath(tex: string, display: boolean): string {
  try {
    return katex.renderToString(tex, {
      displayMode: display,
      throwOnError: false,
      output: "html",
    });
  } catch {
    return tex;
  }
}

const LATEX_HINT = /\\[a-zA-Z]+|\\[{}()[\]|]|\\\\/;

/** Simple inline TeX renderer for plain text + $...$ / $$...$$ */
function TeXInline({ text, className }: { text: string; className: string }) {
  const normalized = text
    .replace(/\\\[([\s\S]+?)\\\]/g, (_, x) => `$$${x}$$`)
    .replace(/\\\(([\s\S]+?)\\\)/g, (_, x) => `$${x}$`);

  if (!normalized.includes("$") && LATEX_HINT.test(normalized)) {
    return <span className={className} dangerouslySetInnerHTML={{ __html: renderMath(normalized, false) }} />;
  }

  const parts: { t: "text" | "inline" | "block"; v: string }[] = [];
  const re = /\$\$([\s\S]+?)\$\$|\$([^$\n]+?)\$/g;
  let last = 0;
  let m: RegExpExecArray | null;
  while ((m = re.exec(normalized))) {
    if (m.index > last) parts.push({ t: "text", v: normalized.slice(last, m.index) });
    if (m[1] !== undefined) parts.push({ t: "block", v: m[1] });
    else parts.push({ t: "inline", v: m[2] });
    last = re.lastIndex;
  }
  if (last < normalized.length) parts.push({ t: "text", v: normalized.slice(last) });

  return (
    <span className={`whitespace-pre-wrap ${className}`}>
      {parts.map((p, i) =>
        p.t === "text" ? (
          <span key={i}>{p.v}</span>
        ) : (
          <span key={i} dangerouslySetInnerHTML={{ __html: renderMath(p.v, p.t === "block") }} />
        )
      )}
    </span>
  );
}

// Detect content that needs full markdown rendering
const BLOCK_MD = /^\s*\|.+\|/m;   // markdown table row
const HAS_CODE = /```/;
const HAS_LIST = /^\s*[-*\d]\. /m; // markdown list

function needsMarkdown(text: string): boolean {
  return BLOCK_MD.test(text) || HAS_CODE.test(text) || HAS_LIST.test(text);
}

/** Renders text containing LaTeX ($...$, $$...$$), markdown tables, code blocks and lists.
 *  Falls back to lightweight inline KaTeX rendering for simple strings. */
export default function TeX({ children, className = "" }: { children?: string; className?: string }) {
  const raw = children ?? "";

  if (!needsMarkdown(raw)) {
    return <TeXInline text={raw} className={className} />;
  }

  return (
    <div className={`text-inherit leading-relaxed ${className}`}>
      <ReactMarkdown
        remarkPlugins={[remarkGfm, remarkMath]}
        rehypePlugins={[rehypeKatex]}
        components={{
          // Tables
          table: ({ children }) => (
            <table className="border-collapse text-sm my-3 w-full rounded overflow-hidden">{children}</table>
          ),
          thead: ({ children }) => <thead>{children}</thead>,
          tbody: ({ children }) => <tbody>{children}</tbody>,
          tr: ({ children }) => (
            <tr className="border-b border-line/50 even:bg-panel/40">{children}</tr>
          ),
          th: ({ children }) => (
            <th className="border-b border-line px-3 py-2 text-left font-semibold text-muted text-xs uppercase tracking-wide bg-panel/60">
              {children}
            </th>
          ),
          td: ({ children }) => (
            <td className="px-3 py-2 border-r border-line/30 last:border-r-0">{children}</td>
          ),
          // Code blocks
          pre: ({ children }) => (
            <pre className="text-sm bg-gray-900 border border-gray-700 rounded p-3 my-2 overflow-x-auto whitespace-pre">
              {children}
            </pre>
          ),
          code: ({ children, className: cls }) => {
            const isBlock = cls?.startsWith("language-");
            return isBlock ? (
              <code className={cls}>{children}</code>
            ) : (
              <code className="bg-gray-800 rounded px-1 text-sm">{children}</code>
            );
          },
          // Paragraphs — keep tight, no extra margin
          p: ({ children }) => <p className="my-1">{children}</p>,
          // Ordered / unordered lists
          ul: ({ children }) => <ul className="list-disc pl-5 my-1 space-y-0.5">{children}</ul>,
          ol: ({ children }) => <ol className="list-decimal pl-5 my-1 space-y-0.5">{children}</ol>,
          li: ({ children }) => <li>{children}</li>,
        }}
      >
        {raw}
      </ReactMarkdown>
    </div>
  );
}
