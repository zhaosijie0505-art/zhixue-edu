import { useEffect, useRef, useState } from "react";
import { useParams } from "react-router-dom";
import { api, Doc } from "../lib/api";
import { PageHeader, Spinner, Empty, Badge } from "../components/ui";
import { useScope } from "../lib/scope";

const TYPE_CONFIG = {
  teaching: {
    label: "教材",
    desc: "上传教材、教辅等参考资料 · 存入 MinIO 对象存储，作为 AI 讲解的素材来源。",
    hint: "支持 PDF / Word / 图片等，单文件建议 ≤ 50MB",
  },
  questions: {
    label: "题源库",
    desc: "上传含有题目的原始文档 · 点击「解析入库」由 AI 自动提取结构化题目并导入题库。",
    hint: "推荐 TXT 格式，每题一段包含题干与答案；PDF 需重建容器以安装依赖",
  },
} as const;
type DocType = keyof typeof TYPE_CONFIG;

function fmtSize(n: number) {
  if (n < 1024) return n + " B";
  if (n < 1024 * 1024) return (n / 1024).toFixed(1) + " KB";
  return (n / 1024 / 1024).toFixed(1) + " MB";
}

type ParseState = { loading: boolean; msg?: string; error?: string };

export default function Knowledge() {
  const { docType = "teaching" } = useParams<{ docType: string }>();
  const type = (docType in TYPE_CONFIG ? docType : "teaching") as DocType;
  const cfg = TYPE_CONFIG[type];
  const { curriculum, subject } = useScope();

  const [docs, setDocs] = useState<Doc[] | null>(null);
  const [uploadBusy, setUploadBusy] = useState(false);
  const [uploadErr, setUploadErr] = useState("");
  const [drag, setDrag] = useState(false);
  const [parseState, setParseState] = useState<Record<number, ParseState>>({});
  const inputRef = useRef<HTMLInputElement>(null);

  const load = () =>
    api
      .get<Doc[]>(
        `/docs?doc_type=${type}&curriculum=${curriculum.id}&subject=${subject.id}`
      )
      .then(setDocs)
      .catch(() => setDocs([]));

  useEffect(() => {
    setDocs(null);
    setParseState({});
    load();
  }, [type, curriculum.id, subject.id]);

  const upload = async (file: File) => {
    setUploadErr("");
    setUploadBusy(true);
    try {
      await api.upload(file, type, { curriculum: curriculum.id, subject: subject.id });
      load();
    } catch (e: any) {
      setUploadErr(e.message);
    } finally {
      setUploadBusy(false);
    }
  };

  const handleParse = async (doc: Doc) => {
    setParseState((s) => ({ ...s, [doc.id]: { loading: true } }));
    try {
      const res = await api.parseDoc(doc.id);
      setParseState((s) => ({ ...s, [doc.id]: { loading: false, msg: res.message } }));
    } catch (e: any) {
      setParseState((s) => ({ ...s, [doc.id]: { loading: false, error: e.message } }));
    }
  };

  return (
    <div>
      {/* breadcrumb */}
      <div className="flex items-center gap-1.5 text-sm text-muted mb-4">
        <span>知识库</span>
        <span className="opacity-40 mx-0.5">/</span>
        <span className="text-fg font-medium">{cfg.label}</span>
      </div>

      <PageHeader
        title={cfg.label}
        desc={cfg.desc}
        actions={
          <Badge className="bg-brand/15 text-brand">
            {curriculum.short} · {subject.label}
          </Badge>
        }
      />

      {/* uploader */}
      <div
        className={`card border-dashed p-10 text-center transition-colors mb-6 cursor-pointer ${
          drag ? "border-brand bg-brand/5" : ""
        }`}
        onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
        onDragLeave={() => setDrag(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDrag(false);
          if (e.dataTransfer.files[0]) upload(e.dataTransfer.files[0]);
        }}
        onClick={() => inputRef.current?.click()}
      >
        <div className="text-3xl opacity-40 mb-3">❏</div>
        <div className="text-fg font-medium">拖拽文件到此处，或点击上传</div>
        <div className="text-sm text-muted mt-1">{cfg.hint}</div>
        <button
          className="btn-primary mt-4"
          onClick={(e) => { e.stopPropagation(); inputRef.current?.click(); }}
          disabled={uploadBusy}
        >
          {uploadBusy ? "上传中…" : "选择文件"}
        </button>
        <input
          ref={inputRef}
          type="file"
          className="hidden"
          onChange={(e) => e.target.files?.[0] && upload(e.target.files[0])}
        />
        {uploadErr && <div className="text-sm text-red-400 mt-3">{uploadErr}</div>}
      </div>

      {/* list */}
      {docs === null ? (
        <Spinner />
      ) : docs.length === 0 ? (
        <Empty title={`${cfg.label}还是空的`} hint="上传第一份资料试试。" />
      ) : (
        <div className="card divide-y divide-line">
          {docs.map((d) => {
            const ps = parseState[d.id];
            return (
              <div key={d.id} className="p-4 flex items-center gap-4">
                <div className="h-10 w-10 rounded-lg bg-ink border border-line grid place-items-center font-serif text-brand shrink-0">
                  文
                </div>
                <div className="flex-1 min-w-0">
                  <div className="text-fg truncate">{d.filename}</div>
                  <div className="text-xs text-muted mt-0.5">
                    {fmtSize(d.size)} · {new Date(d.created_at).toLocaleString()}
                  </div>
                  {ps?.msg && (
                    <div className="text-xs text-[#4e7d5b] dark:text-[#9fb38f] mt-1">✓ {ps.msg}</div>
                  )}
                  {ps?.error && (
                    <div className="text-xs text-red-400 mt-1">✕ {ps.error}</div>
                  )}
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  {type === "questions" && (
                    <button
                      className="btn-ghost text-xs"
                      onClick={() => handleParse(d)}
                      disabled={ps?.loading}
                    >
                      {ps?.loading ? "解析中…" : "解析入库"}
                    </button>
                  )}
                  <a
                    href={d.url}
                    target="_blank"
                    rel="noreferrer"
                    className="btn-ghost text-xs"
                    onClick={(e) => e.stopPropagation()}
                  >
                    下载
                  </a>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
