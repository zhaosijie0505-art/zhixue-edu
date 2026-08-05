import { createContext, useContext, useEffect, useMemo, useState, ReactNode } from "react";

// ── 课程体系(curriculum)──
export interface Curriculum {
  id: string;
  label: string; // 切换器里完整名
  short: string; // 标题/摘要里的短名
}

export const CURRICULA: Curriculum[] = [
  { id: "domestic", label: "国内高中", short: "国内" },
  { id: "alevel", label: "A-Level · CIE", short: "A-Level" },
  { id: "ib", label: "IB · DP", short: "IB" },
  { id: "vce", label: "VCE · 维州", short: "VCE" },
  { id: "hsc", label: "HSC · 新州", short: "HSC" },
  { id: "wace", label: "WACE · 西澳", short: "WACE" },
  { id: "qce", label: "QCE · 昆州", short: "QCE" },
];

// ── 学科(subject)── 全科覆盖:理科 + 文科 + 语言 + 商科社科
export interface Subject {
  id: string;
  label: string;
  icon: string;
}

export const SUBJECTS: Subject[] = [
  { id: "math", label: "数学", icon: "∑" },
  { id: "spec_math", label: "专业数学", icon: "∮" },
  { id: "gen_math", label: "普通数学", icon: "∝" },
  { id: "physics", label: "物理", icon: "⚛" },
  { id: "chemistry", label: "化学", icon: "⚗" },
  { id: "biology", label: "生物", icon: "✿" },
  { id: "psychology", label: "心理学", icon: "ψ" },
  { id: "it", label: "信息技术", icon: "⌨" },
  { id: "economics", label: "经济学", icon: "¥" },
  { id: "accounting", label: "会计", icon: "账" },
  { id: "business", label: "商务管理", icon: "商" },
  { id: "legal", label: "法律研究", icon: "⚖" },
  { id: "english", label: "英语", icon: "A" },
  { id: "chinese", label: "中文", icon: "中" },
  { id: "politics", label: "思想政治", icon: "☆" },
  { id: "history", label: "历史", icon: "史" },
  { id: "geography", label: "地理", icon: "◍" },
];

// 澳洲四州的全科清单（顺序即切换器展示顺序）
const AU_FULL = [
  "math", "spec_math", "gen_math", "physics", "chemistry", "biology",
  "psychology", "it", "economics", "accounting", "business", "legal",
  "english", "chinese",
];

// 各体系开放的学科。国内开高考全科;A-Level/IB 为理科四科;澳洲四州开全科。
const SUBJECTS_BY_CURRICULUM: Record<string, string[]> = {
  domestic: [
    "chinese", "math", "english", "physics", "chemistry", "biology",
    "politics", "history", "geography", "it",
  ],
  alevel: ["math", "physics", "chemistry", "biology"],
  ib: ["math", "physics", "chemistry", "biology"],
  // 澳洲四州开全科：数学三档(Methods/Specialist/General)+理科+心理+IT+商科社科+语言
  vce: AU_FULL,
  hsc: AU_FULL,
  wace: AU_FULL,
  qce: AU_FULL,
};

// 个别学科在不同体系下叫法不同（国内叫「语文」,海外语言科叫「中文」）
const LABEL_OVERRIDES: Record<string, Record<string, string>> = {
  domestic: { chinese: "语文" },
};

interface ScopeCtx {
  curriculum: Curriculum;
  subject: Subject;
  subjects: Subject[]; // 当前体系可选的学科
  setCurriculum: (id: string) => void;
  setSubject: (id: string) => void;
}

const Ctx = createContext<ScopeCtx>(null!);

const LS_CURRICULUM = "scope_curriculum";
const LS_SUBJECT = "scope_subject";

export function ScopeProvider({ children }: { children: ReactNode }) {
  const [curriculumId, setCurriculumId] = useState<string>(
    () => localStorage.getItem(LS_CURRICULUM) ?? CURRICULA[0].id
  );
  const [subjectId, setSubjectId] = useState<string>(
    () => localStorage.getItem(LS_SUBJECT) ?? SUBJECTS[0].id
  );

  const curriculum = CURRICULA.find((c) => c.id === curriculumId) ?? CURRICULA[0];
  const subjects = useMemo(
    () =>
      (SUBJECTS_BY_CURRICULUM[curriculum.id] ?? [])
        .map((id) => SUBJECTS.find((s) => s.id === id)!)
        .filter(Boolean)
        .map((s) => {
          const label = LABEL_OVERRIDES[curriculum.id]?.[s.id];
          return label ? { ...s, label } : s;
        }),
    [curriculum.id]
  );

  // 切体系后,若当前学科不在新体系里,回退到该体系第一个学科
  useEffect(() => {
    if (subjects.length && !subjects.some((s) => s.id === subjectId)) {
      setSubjectId(subjects[0].id);
    }
  }, [subjects, subjectId]);

  const subject =
    subjects.find((s) => s.id === subjectId) ?? subjects[0] ?? SUBJECTS[0];

  useEffect(() => {
    localStorage.setItem(LS_CURRICULUM, curriculum.id);
  }, [curriculum.id]);
  useEffect(() => {
    localStorage.setItem(LS_SUBJECT, subject.id);
  }, [subject.id]);

  return (
    <Ctx.Provider
      value={{
        curriculum,
        subject,
        subjects,
        setCurriculum: setCurriculumId,
        setSubject: setSubjectId,
      }}
    >
      {children}
    </Ctx.Provider>
  );
}

export const useScope = () => useContext(Ctx);
