const TOKEN_KEY = "math_saas_token";

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}
export function setToken(t: string) {
  localStorage.setItem(TOKEN_KEY, t);
}
export function clearToken() {
  localStorage.removeItem(TOKEN_KEY);
}

async function request<T>(path: string, opts: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = {
    ...(opts.headers as Record<string, string>),
  };
  const token = getToken();
  if (token) headers["Authorization"] = `Bearer ${token}`;
  if (opts.body && !(opts.body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
  }
  const res = await fetch(`/api${path}`, { ...opts, headers });
  if (res.status === 401) {
    clearToken();
    if (!location.pathname.startsWith("/login")) location.href = "/login";
    throw new Error("未授权");
  }
  if (!res.ok) {
    let detail = "请求失败";
    try {
      const j = await res.json();
      detail = j.detail || detail;
    } catch {}
    throw new Error(detail);
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

export const api = {
  get: <T>(p: string) => request<T>(p),
  post: <T>(p: string, body?: any) =>
    request<T>(p, { method: "POST", body: body ? JSON.stringify(body) : undefined }),
  put: <T>(p: string, body?: any) =>
    request<T>(p, { method: "PUT", body: JSON.stringify(body) }),
  patch: <T>(p: string, body?: any) =>
    request<T>(p, { method: "PATCH", body: body ? JSON.stringify(body) : undefined }),
  del: <T>(p: string) => request<T>(p, { method: "DELETE" }),

  login: async (username: string, password: string) => {
    const form = new URLSearchParams();
    form.set("username", username);
    form.set("password", password);
    const res = await fetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: form.toString(),
    });
    if (!res.ok) {
      let detail = "登录失败";
      try {
        detail = (await res.json()).detail || detail;
      } catch {}
      throw new Error(detail);
    }
    return res.json();
  },

  downloadPdf: async (pid: number, params: Record<string, string | boolean>) => {
    const query = new URLSearchParams(
      Object.fromEntries(Object.entries(params).map(([k, v]) => [k, String(v)]))
    ).toString();
    const res = await fetch(`/api/papers/${pid}/pdf?${query}`, {
      headers: { Authorization: `Bearer ${getToken()}` },
    });
    if (!res.ok) {
      let detail = "PDF 生成失败";
      try { detail = (await res.json()).detail || detail; } catch {}
      throw new Error(detail);
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    const cd = res.headers.get("Content-Disposition") || "";
    // 优先用带中文的 filename*=UTF-8''<卷名>，回退到 ascii filename=
    const star = cd.match(/filename\*=UTF-8''([^;]+)/i);
    const plain = cd.match(/filename="?([^";]+)"?/i);
    a.download = star ? decodeURIComponent(star[1]) : plain ? plain[1] : `paper_${pid}.pdf`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  },

  upload: (
    file: File,
    docType: "teaching" | "questions" = "teaching",
    scope?: { curriculum: string; subject: string }
  ) => {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("doc_type", docType);
    if (scope) {
      fd.append("curriculum", scope.curriculum);
      fd.append("subject", scope.subject);
    }
    return request<Doc>("/docs/upload", { method: "POST", body: fd });
  },
  parseDoc: (id: number) =>
    request<{ count: number; message: string }>(`/docs/${id}/parse`, { method: "POST" }),
};

// ---- types ----
export interface User { id: number; username: string; name: string; role: string; }
export interface KnowledgePoint { id: number; name: string; grade: string; parent_id: number | null; }
export interface Question {
  id: number; stem: string; qtype: string; options: Record<string, string> | null;
  answer: string; analysis: string; difficulty: number; score: number;
  knowledge_id: number | null; ability: string; source: string; status: string;
}
export interface Paper {
  id: number; title: string; total_score: number; duration: number;
  question_ids: number[]; config: any; created_at: string; questions?: Question[];
}
export interface ClassItem { id: number; name: string; grade: string; student_count: number; }
export interface Student { id: number; name: string; student_no: string; tier: string; }
export interface Assignment {
  id: number; title: string; paper_id: number; class_id: number;
  class_name: string; due_at: string | null; status: string; created_at: string;
}
export interface Doc { id: number; filename: string; size: number; content_type: string; doc_type: string; url: string; created_at: string; }
export interface SubmissionDetail {
  question_id: number; qtype: string; your: string; correct: string;
  ok: boolean | null; max: number; objective: boolean;
}
export interface Submission {
  id: number; paper_id: number; score: number; total: number;
  correct_count: number; obj_count: number; detail: SubmissionDetail[]; created_at: string;
}
export interface WrongQuestion {
  question: Question; your_answer: string; paper_id: number; submission_id: number; answered_at: string;
}
export interface GenJob {
  id: number; curriculum: string; subject: string; grade: string;
  target_per_kp: number; total_kps: number; done_kps: number; created_count: number;
  status: "running" | "done" | "failed" | "cancelled" | "interrupted";
  current_kp: string; error: string; created_at: string;
}
