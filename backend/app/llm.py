"""LLM-backed explanation with a deterministic fallback so the app runs without any API key."""
import io
import re
import json as _json
import httpx

from .config import settings
from . import models, personas

MODE_LABEL = {"step": "分步精解", "socratic": "苏格拉底式引导", "simple": "通俗解释"}

SUBJECT_LABEL = {
    "math": "高中数学", "physics": "高中物理",
    "chemistry": "高中化学", "biology": "高中生物",
    "chinese": "高中语文", "english": "高中英语",
    "politics": "高中思想政治", "history": "高中历史",
    "geography": "高中地理",
    "spec_math": "专业数学", "gen_math": "普通数学",
    "psychology": "心理学", "it": "信息技术",
    "economics": "经济学", "accounting": "会计",
    "business": "商务管理", "legal": "法律研究",
}

SUBJECT_LABEL_EN = {
    "math": "Mathematical Methods", "physics": "Physics",
    "chemistry": "Chemistry", "biology": "Biology",
    "spec_math": "Specialist Mathematics", "gen_math": "General Mathematics",
    "psychology": "Psychology", "it": "Computing / Information Technology",
    "economics": "Economics", "accounting": "Accounting",
    "business": "Business Studies", "legal": "Legal Studies",
    "english": "English", "chinese": "Chinese",
    "politics": "Politics", "history": "History", "geography": "Geography",
}

_CURRICULUM_LABEL = {
    "alevel": "A-Level (CIE)", "ib": "IB Diploma",
    "vce": "VCE (Victoria, Australia)", "hsc": "HSC (NSW, Australia)",
    "wace": "WACE (Western Australia)", "qce": "QCE (Queensland, Australia)",
}

_QTYPE_LABEL_EN = {
    "single": "single-choice", "multiple": "multiple-choice",
    "judge": "true/false", "fill": "fill-in-the-blank", "solve": "open-ended",
}


def has_llm() -> bool:
    return settings.llm_provider != "none" and bool(settings.llm_api_key)


def _strip_think(text: str) -> str:
    """剥掉推理模型（如 MiniMax-M3/M2）的 <think>…</think> 思维链，只留最终输出。"""
    text = re.sub(r"(?s)<think>.*?</think>", "", text)
    text = re.sub(r"(?s)^.*?</think>", "", text)  # 兜底：思维链被截断只剩半个
    return text.strip()


def _chat(prompt: str, max_tokens: int = 1500, temperature: float = 0.4,
          model: str | None = None) -> str:
    """统一的对话调用，支持 anthropic / openai 兼容 / minimax。出错抛异常由调用方兜底。"""
    base = settings.llm_base_url.rstrip("/")
    mdl = model or settings.llm_model
    if settings.llm_provider == "anthropic":
        r = httpx.post(
            f"{base}/messages",
            headers={"x-api-key": settings.llm_api_key,
                     "anthropic-version": "2023-06-01", "content-type": "application/json"},
            json={"model": mdl, "max_tokens": max_tokens,
                  "messages": [{"role": "user", "content": prompt}]},
            timeout=180,
        )
        r.raise_for_status()
        return _strip_think(r.json()["content"][0]["text"])
    # openai 兼容 & minimax（均为 messages/choices 结构，仅路径不同）
    url = f"{base}/text/chatcompletion_v2" if settings.llm_provider == "minimax" else f"{base}/chat/completions"
    r = httpx.post(
        url,
        headers={"Authorization": f"Bearer {settings.llm_api_key}"},
        json={"model": mdl, "temperature": temperature, "max_tokens": max_tokens,
              "messages": [{"role": "user", "content": prompt}]},
        timeout=180,
    )
    r.raise_for_status()
    msg = r.json()["choices"][0]["message"]
    # 推理模型（M3）有时把预算耗在 reasoning_content 上，content 返回空；空则兜底取推理内容
    content = msg.get("content") or msg.get("reasoning_content", "")
    return _strip_think(content)


def _teacher_persona(q: models.Question) -> str:
    """按题目所属「课程体系 × 学科」生成讲解老师人设。"""
    curriculum = getattr(q, "curriculum", "domestic") or "domestic"
    subject = getattr(q, "subject", "math") or "math"
    if curriculum != "domestic":
        cur = _CURRICULUM_LABEL.get(curriculum, curriculum.upper())
        subj = SUBJECT_LABEL_EN.get(subject, subject)
        return f"你是一位资深 {cur} {subj} 老师"
    return f"你是一位资深{SUBJECT_LABEL.get(subject, '高中')}老师"


def _build_prompt(q: models.Question, mode: str, student_answer: str | None) -> str:
    parts = [
        f"{_teacher_persona(q)}。请用「{MODE_LABEL.get(mode, '分步精解')}」的方式讲解下面这道题。",
        f"题目：{q.stem}",
    ]
    if q.options:
        parts.append("选项：" + "；".join(f"{k}. {v}" for k, v in q.options.items()))
    parts.append(f"标准答案：{q.answer}")
    if student_answer:
        parts.append(f"学生的作答：{student_answer}。请先指出错在哪一步、属于哪类错误（概念/计算/审题），再讲解。")
    if mode == "socratic":
        parts.append("不要直接给出最终答案，而是用 3-4 个递进式问题启发学生自己想出来。")
    elif mode == "simple":
        parts.append("用生活化的语言和类比，让基础薄弱的学生也能听懂。")
    else:
        parts.append("请给出清晰的分步推导，标注每一步用到的知识点。")
    return "\n".join(parts)


def _fallback(q: models.Question, mode: str, student_answer: str | None) -> str:
    """Templated explanation used when no LLM key is configured."""
    lines = [f"### {MODE_LABEL.get(mode, '分步精解')}\n"]
    if student_answer:
        lines.append(f"> 你的作答：`{student_answer}` —— 我们对照标准答案逐步看看问题出在哪。\n")
    if mode == "socratic":
        lines += [
            "**先别急着看答案，试着回答这几个问题：**",
            "1. 这道题考查的核心知识点是什么？题干给了哪些已知条件？",
            "2. 要求的目标量和已知量之间，有没有一条公式/定理能搭起桥梁？",
            "3. 如果把条件代入，第一步应该先求出什么中间量？",
            "4. 求出中间量后，离最终答案还差哪一步？",
            "\n顺着这几个问题往下推，你会发现答案自然浮现。试完再点开标准解析对照。",
        ]
    else:
        lines += [
            "**第一步 · 审题**：明确已知条件与所求目标，圈出关键数据。",
            "**第二步 · 找方法**：本题落在该知识点上，匹配对应的公式/定理建立等量关系。",
            "**第三步 · 推导计算**：代入条件，按运算顺序逐步求解，注意符号与单位。",
            "**第四步 · 回代检验**：把结果代回原题验证是否满足所有条件。",
            f"\n**标准答案：** {q.answer or '见解析'}",
        ]
    if q.analysis:
        lines.append(f"\n**参考解析：** {q.analysis}")
    lines.append("\n_（提示：配置 LLM_API_KEY 后可获得针对本题的逐题 AI 精讲。）_")
    return "\n".join(lines)


def explain(q: models.Question, mode: str = "step", student_answer: str | None = None) -> tuple[str, str]:
    if not has_llm():
        return _fallback(q, mode, student_answer), "fallback"
    try:
        return _chat(_build_prompt(q, mode, student_answer), max_tokens=4000), "llm"
    except Exception as e:
        print(f"[llm] error, using fallback: {e}")
        return _fallback(q, mode, student_answer), "fallback"


# ── Question parsing from documents ──────────────────────────────────────────

def _extract_text(file_bytes: bytes, content_type: str, filename: str) -> str:
    if "pdf" in content_type or filename.lower().endswith(".pdf"):
        try:
            import pdfplumber
            with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
                return "\n".join(p.extract_text() or "" for p in pdf.pages)
        except ImportError:
            raise ValueError("PDF 解析需要重建容器（docker-compose up --build backend），或改用 TXT 格式上传")
    try:
        return file_bytes.decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError(f"不支持的文件格式（{filename}），请使用 TXT 或 PDF 格式")


def _parse_prompt(text: str) -> str:
    return (
        "你是一位教学助手，负责从文档中提取题目（不限学科，数理化生文史地英均可），以 JSON 格式返回。\n\n"
        "结构如下（只返回 JSON，不要其他文字）：\n"
        '{"questions": [{"stem": "题干", "qtype": "single/fill/solve/judge", '
        '"options": {"A": "...", "B": "..."} 或 null, "answer": "标准答案", '
        '"analysis": "解析（无则空字符串）", "difficulty": 3, '
        '"ability": "运算/推理/建模/应用"}]}\n\n'
        f"文档内容：\n{text[:12000]}"
    )


def _parse_fallback(filename: str) -> list[dict]:
    return [{
        "stem": f"（示例·演示模式）来自「{filename}」：解方程 2x + 5 = 13",
        "qtype": "solve",
        "options": None,
        "answer": "x = 4",
        "analysis": "两边减 5 得 2x = 8，再除以 2 得 x = 4",
        "difficulty": 2,
        "ability": "运算",
    }]


def parse_questions(file_bytes: bytes, content_type: str, filename: str) -> tuple[list[dict], str]:
    """Extract structured questions from a document. Returns (questions, source)."""
    text = _extract_text(file_bytes, content_type, filename)
    if not has_llm():
        return _parse_fallback(filename), "fallback"
    raw = ""
    try:
        # 抽题用非推理的快速模型（如 MiniMax-Text-01），避免推理模型把 token 预算耗在思维链上导致空返回
        raw = _chat(_parse_prompt(text), max_tokens=8000, temperature=0.2,
                    model=settings.llm_gen_model or None)
        questions = _extract_questions(raw)
        if not questions:
            raise ValueError("未从响应中解析出题目")
        return questions, "llm"
    except Exception as e:
        print(f"[llm] parse error: {e}; raw head={raw[:200]!r}")
        return _parse_fallback(filename), "fallback"


# ── Question generation from knowledge points ────────────────────────────────

QTYPE_LABEL = {"single": "单选", "multiple": "多选", "judge": "判断", "fill": "填空", "solve": "解答"}


def _gen_prompt(subject: str, kp_name: str, count: int, dmin: int, dmax: int,
                qtypes: list[str], batch: int = 1, curriculum: str = "domestic") -> str:
    if curriculum != "domestic":
        cur_label = _CURRICULUM_LABEL.get(curriculum, curriculum.upper())
        subj_label = SUBJECT_LABEL_EN.get(subject, subject)
        types_en = ", ".join(_QTYPE_LABEL_EN.get(t, t) for t in qtypes) or "single-choice, fill-in-the-blank, open-ended"
        variety_en = "" if batch <= 1 else f" This is batch {batch}; create questions that differ from common types and from each other."
        return (
            f"You are an expert {cur_label} {subj_label} question author. "
            f"Write {count} exam-style questions on the topic '{kp_name}'.{variety_en}\n"
            f"Requirements: question types from [{types_en}] distributed evenly; "
            f"difficulty from {dmin}–{dmax} stars (1=easiest, 5=hardest); "
            "questions must align with the official syllabus, be precisely worded with correct answers and clear solutions; "
            "all mathematical/scientific formulas and symbols must use LaTeX wrapped in $...$ "
            "(in stem, options, answer, and analysis — e.g. $x^2 + y^2 = r^2$, not bare text).\n\n"
            "Return JSON only, no extra text:\n"
            '{"questions": [{"stem": "question text", "qtype": "single/multiple/judge/fill/solve", '
            '"options": {"A": "...", "B": "..."} or null, "answer": "model answer", '
            '"analysis": "solution", "difficulty": 3, "ability": "Reasoning/Calculation/Modelling/Application"}]}'
        )
    subj = SUBJECT_LABEL.get(subject, "高中")
    types = "、".join(QTYPE_LABEL.get(t, t) for t in qtypes) or "单选、填空、解答"
    variety = "" if batch <= 1 else f"这是第 {batch} 批，请命制与常见题型不同、互不雷同的新题。"
    return (
        f"你是一位资深{subj}命题老师。请围绕知识点「{kp_name}」，命制 {count} 道{subj}题目。{variety}\n"
        f"要求：题型在[{types}]中选择并尽量分布均匀；难度在 {dmin}~{dmax} 星之间分布（1最易5最难）；"
        "题目须符合现行人教版高中课程标准，表述严谨、答案准确、解析清晰；"
        "所有数学/物理/化学公式与符号一律用 LaTeX 并用 $...$ 包裹（题干、选项、答案、解析中都要包裹，"
        "例如选项写成 $\\{x \\mid x>0\\}$ 而不是裸写）。\n\n"
        "只返回 JSON，不要任何额外文字，结构如下：\n"
        '{"questions": [{"stem": "题干", "qtype": "single/multiple/judge/fill/solve", '
        '"options": {"A": "...", "B": "..."} 或 null, "answer": "标准答案", '
        '"analysis": "解析", "difficulty": 3, "ability": "运算/推理/建模/应用"}]}'
    )


_VALID_QTYPES = {"single", "multiple", "judge", "fill", "solve"}


def clean_q(q: dict) -> dict:
    """入库前清洗：qtype 归一到已知 5 类（保护计分/排版/标签），ability 截断到列宽（≤30）。
    防 LLM 在文科/英语题里返回超长 ability（如 'Knowledge and Understanding'）或未知 qtype 撑爆列。"""
    if not isinstance(q, dict):
        return q
    qt = str(q.get("qtype") or "solve").strip().lower()
    q["qtype"] = qt if qt in _VALID_QTYPES else "solve"
    q["ability"] = (str(q.get("ability") or "运算").strip())[:30]
    return q


def _loads_lenient(s: str):
    """LLM 常把 LaTeX 反斜杠裸写进 JSON 字符串（\\frac 而非 \\\\frac）→ 修非法转义后再解析。"""
    try:
        return _json.loads(s)
    except _json.JSONDecodeError:
        fixed = re.sub(r'\\(?!["\\/bfnrtu])', r'\\\\', s)  # 反斜杠后非合法转义字符 → 转义
        return _json.loads(fixed)


def _extract_questions(raw: str) -> list[dict]:
    # 剥掉 ```json ... ``` 代码块围栏
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.IGNORECASE).strip()
    items = None
    # 优先按 {"questions": [...]} 对象解析
    obj_s, obj_e = raw.find("{"), raw.rfind("}") + 1
    if 0 <= obj_s < obj_e:
        try:
            data = _loads_lenient(raw[obj_s:obj_e])
            if isinstance(data, dict) and isinstance(data.get("questions"), list):
                items = data["questions"]
        except _json.JSONDecodeError:
            pass
    # 兜底：顶层就是数组 [ {...}, {...} ]
    if items is None:
        arr_s, arr_e = raw.find("["), raw.rfind("]") + 1
        if 0 <= arr_s < arr_e:
            arr = _loads_lenient(raw[arr_s:arr_e])
            if isinstance(arr, list):
                items = arr
    if items is None:
        raise ValueError("响应中未找到 JSON")
    return [clean_q(q) for q in items if isinstance(q, dict)]


# ── 知识点体系生成（按官方考纲）─────────────────────────────────────────────

_SYLLABUS = {
    ("domestic", "math"): "中国大陆人教版高中数学",
    ("domestic", "physics"): "中国大陆人教版高中物理",
    ("domestic", "chemistry"): "中国大陆人教版高中化学",
    ("domestic", "biology"): "中国大陆人教版高中生物",
    ("domestic", "chinese"): "中国大陆统编版高中语文",
    ("domestic", "english"): "中国大陆人教版高中英语",
    ("domestic", "politics"): "中国大陆统编版高中思想政治",
    ("domestic", "history"): "中国大陆统编版高中历史",
    ("domestic", "geography"): "中国大陆人教版高中地理",
    ("domestic", "it"): "中国大陆高中信息技术（新课标）",
    ("alevel", "math"): "Cambridge International AS & A Level Mathematics (9709)",
    ("alevel", "physics"): "Cambridge International AS & A Level Physics (9702)",
    ("alevel", "chemistry"): "Cambridge International AS & A Level Chemistry (9701)",
    ("alevel", "biology"): "Cambridge International AS & A Level Biology (9700)",
    ("ib", "math"): "IB Diploma Programme Mathematics: Analysis and Approaches (SL & HL)",
    ("ib", "physics"): "IB Diploma Programme Physics (SL & HL)",
    ("ib", "chemistry"): "IB Diploma Programme Chemistry (SL & HL)",
    ("ib", "biology"): "IB Diploma Programme Biology (SL & HL)",
    ("vce", "math"): "VCE Mathematical Methods Units 1-4 (VCAA, Victoria Australia)",
    ("vce", "physics"): "VCE Physics Units 1-4 (VCAA)",
    ("vce", "chemistry"): "VCE Chemistry Units 1-4 (VCAA)",
    ("vce", "biology"): "VCE Biology Units 1-4 (VCAA)",
    ("hsc", "math"): "NSW HSC Stage 6 Mathematics Advanced & Extension 1 (NESA, New South Wales Australia)",
    ("hsc", "physics"): "NSW HSC Stage 6 Physics (NESA)",
    ("hsc", "chemistry"): "NSW HSC Stage 6 Chemistry (NESA)",
    ("hsc", "biology"): "NSW HSC Stage 6 Biology (NESA)",
    ("wace", "math"): "WACE ATAR Mathematics Methods Units 1-4 (SCSA, Western Australia)",
    ("wace", "physics"): "WACE ATAR Physics Units 1-4 (SCSA)",
    ("wace", "chemistry"): "WACE ATAR Chemistry Units 1-4 (SCSA)",
    ("wace", "biology"): "WACE ATAR Biology Units 1-4 (SCSA)",
    ("qce", "math"): "QCE General Mathematical Methods Units 1-4 (QCAA, Queensland Australia)",
    ("qce", "physics"): "QCE General Physics Units 1-4 (QCAA)",
    ("qce", "chemistry"): "QCE General Chemistry Units 1-4 (QCAA)",
    ("qce", "biology"): "QCE General Biology Units 1-4 (QCAA)",
    # ── 澳洲四州·全科扩展（数学细分 / 心理 / IT / 商科社科 / 语言）──
    ("vce", "spec_math"): "VCE Specialist Mathematics Units 1-4 (VCAA, Victoria Australia)",
    ("vce", "gen_math"): "VCE General Mathematics Units 1-4 (VCAA)",
    ("vce", "psychology"): "VCE Psychology Units 1-4 (VCAA)",
    ("vce", "it"): "VCE Applied Computing / Computing Units 1-4 (VCAA)",
    ("vce", "economics"): "VCE Economics Units 1-4 (VCAA)",
    ("vce", "accounting"): "VCE Accounting Units 1-4 (VCAA)",
    ("vce", "business"): "VCE Business Management Units 1-4 (VCAA)",
    ("vce", "legal"): "VCE Legal Studies Units 1-4 (VCAA)",
    ("vce", "english"): "VCE English / EAL Units 1-4 (VCAA)",
    ("vce", "chinese"): "VCE Chinese Second Language Units 1-4 (VCAA)",
    ("hsc", "spec_math"): "NSW HSC Stage 6 Mathematics Extension 2 (NESA, New South Wales Australia)",
    ("hsc", "gen_math"): "NSW HSC Stage 6 Mathematics Standard 2 (NESA)",
    ("hsc", "psychology"): "NSW HSC Stage 6 Psychology / Society and Culture (NESA)",
    ("hsc", "it"): "NSW HSC Stage 6 Software Engineering / Enterprise Computing (NESA)",
    ("hsc", "economics"): "NSW HSC Stage 6 Economics (NESA)",
    ("hsc", "accounting"): "NSW HSC Stage 6 Accounting & Finance (NESA framework)",
    ("hsc", "business"): "NSW HSC Stage 6 Business Studies (NESA)",
    ("hsc", "legal"): "NSW HSC Stage 6 Legal Studies (NESA)",
    ("hsc", "english"): "NSW HSC Stage 6 English Advanced (NESA)",
    ("hsc", "chinese"): "NSW HSC Stage 6 Chinese and Literature / Chinese in Context (NESA)",
    ("wace", "spec_math"): "WACE ATAR Mathematics Specialist Units 1-4 (SCSA, Western Australia)",
    ("wace", "gen_math"): "WACE ATAR Mathematics Applications Units 1-4 (SCSA)",
    ("wace", "psychology"): "WACE ATAR Psychology Units 1-4 (SCSA)",
    ("wace", "it"): "WACE ATAR Computer Science / Applied Information Technology Units 1-4 (SCSA)",
    ("wace", "economics"): "WACE ATAR Economics Units 1-4 (SCSA)",
    ("wace", "accounting"): "WACE ATAR Accounting and Finance Units 1-4 (SCSA)",
    ("wace", "business"): "WACE ATAR Business Management and Enterprise Units 1-4 (SCSA)",
    ("wace", "legal"): "WACE ATAR Politics and Law Units 1-4 (SCSA)",
    ("wace", "english"): "WACE ATAR English Units 1-4 (SCSA)",
    ("wace", "chinese"): "WACE ATAR Chinese: Second Language Units 1-4 (SCSA)",
    ("qce", "spec_math"): "QCE General Specialist Mathematics Units 1-4 (QCAA, Queensland Australia)",
    ("qce", "gen_math"): "QCE General Mathematics Units 1-4 (QCAA)",
    ("qce", "psychology"): "QCE General Psychology Units 1-4 (QCAA)",
    ("qce", "it"): "QCE General Digital Solutions Units 1-4 (QCAA)",
    ("qce", "economics"): "QCE General Economics Units 1-4 (QCAA)",
    ("qce", "accounting"): "QCE General Accounting Units 1-4 (QCAA)",
    ("qce", "business"): "QCE General Business Units 1-4 (QCAA)",
    ("qce", "legal"): "QCE General Legal Studies Units 1-4 (QCAA)",
    ("qce", "english"): "QCE General English Units 1-4 (QCAA)",
    ("qce", "chinese"): "QCE General Chinese Units 1-4 (QCAA)",
}


def _kp_prompt(curriculum: str, subject: str) -> str:
    syl = _SYLLABUS.get((curriculum, subject), f"{curriculum} {subject}")
    cn = curriculum == "domestic"
    lang = "知识点名称用中文" if cn else "知识点名称用英文（沿用该课程通用术语）"
    group_hint = (
        "group 用教材分册（如「必修一」「选择性必修二」）" if cn else
        "VCE 用「Unit 1&2」「Unit 3&4」；A-Level 用「Pure」「Mechanics」「Statistics」等大模块；"
        "IB 用官方主题编号（如「Topic 1: Number and algebra」）"
    )
    return (
        f"你是「{syl}」课程专家。请严格按该课程官方考纲，列出完整的知识点体系。\n"
        f"要求：\n"
        f"- 覆盖该课程所有主要主题与子主题，颗粒度到「可命题的知识点」，共 40~80 个；\n"
        f"- {lang}；\n"
        f"- 每个知识点标注所属分组 group：{group_hint}；\n"
        f"- 按教学顺序排列。\n"
        '只返回 JSON，不要任何额外文字：{"points": [{"name": "知识点名称", "group": "分组"}]}'
    )


def _extract_points(raw: str) -> list[dict]:
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.IGNORECASE).strip()
    obj_s, obj_e = raw.find("{"), raw.rfind("}") + 1
    if 0 <= obj_s < obj_e:
        try:
            data = _json.loads(raw[obj_s:obj_e])
            if isinstance(data, dict) and isinstance(data.get("points"), list):
                return data["points"]
        except _json.JSONDecodeError:
            pass
    arr_s, arr_e = raw.find("["), raw.rfind("]") + 1
    if 0 <= arr_s < arr_e:
        arr = _json.loads(raw[arr_s:arr_e])
        if isinstance(arr, list):
            return arr
    raise ValueError("响应中未找到 JSON")


def generate_knowledge_points(curriculum: str, subject: str) -> tuple[list[dict], str]:
    """按官方考纲生成知识点体系，返回 ([{name, group}], source)。"""
    if not has_llm():
        return [], "fallback"
    raw = ""
    try:
        # 用快速生成模型，给足 token（知识点列表较长）
        raw = _chat(_kp_prompt(curriculum, subject), max_tokens=8000, temperature=0.3,
                    model=settings.llm_gen_model or None)
        points = _extract_points(raw)
        cleaned = []
        seen = set()
        for p in points:
            name = (p.get("name") or "").strip()
            if not name or name in seen:
                continue
            seen.add(name)
            cleaned.append({"name": name[:128], "group": (p.get("group") or "").strip()[:32]})
        return cleaned, "llm"
    except Exception as e:
        print(f"[llm] kp gen error: {e}; raw head={raw[:200]!r}")
        return [], "fallback"


def classify_questions(subject: str, items: list[tuple[int, str]],
                       kps: list[tuple[int, str]]) -> dict[int, int]:
    """为题目自动匹配最合适的知识点。items=[(qid, stem)]，kps=[(kp_id, name)]，返回 {qid: kp_id}。"""
    if not has_llm() or not items or not kps:
        return {}
    subj = SUBJECT_LABEL.get(subject, "")
    kp_list = "\n".join(f"{i + 1}. {name}" for i, (_, name) in enumerate(kps))
    result: dict[int, int] = {}
    BATCH = 12
    for start in range(0, len(items), BATCH):
        chunk = items[start:start + BATCH]
        q_list = "\n".join(f"Q{j + 1}: {stem[:300]}" for j, (_, stem) in enumerate(chunk))
        prompt = (
            f"你是一位{subj}老师。下面是知识点编号清单和若干题目，请为每道题选出**最匹配的一个**知识点编号。\n\n"
            f"知识点清单：\n{kp_list}\n\n"
            f"题目：\n{q_list}\n\n"
            '只返回 JSON，键是题号数字、值是知识点编号，例如 {"1": 3, "2": 12}。无法判断的题目省略不写。'
        )
        try:
            raw = _chat(prompt, max_tokens=1500, temperature=0, model=settings.llm_gen_model or None)
            s, e = raw.find("{"), raw.rfind("}") + 1
            data = _json.loads(raw[s:e]) if 0 <= s < e else {}
            for j, (qid, _) in enumerate(chunk):
                num = data.get(str(j + 1))
                if isinstance(num, int) and 1 <= num <= len(kps):
                    result[qid] = kps[num - 1][0]
        except Exception as ex:
            print(f"[llm] classify error: {ex}")
    return result


def _gen_fallback(kp_name: str, count: int) -> list[dict]:
    return [{
        "stem": f"（演示模式·未配置 LLM）关于「{kp_name}」的示例题 {i + 1}：请简述其核心概念与一个应用。",
        "qtype": "solve", "options": None, "answer": "见解析",
        "analysis": f"本题考查「{kp_name}」。配置 LLM 后将生成真实题目。",
        "difficulty": 2, "ability": "推理",
    } for i in range(min(count, 2))]


# ── 讲解对话（流式）────────────────────────────────────────────────────────

CHAT_MODE_INSTR = {
    "step": "请用「分步精解」的方式讲解这道题：分步骤推导，每一步标注用到的知识点。",
    "simple": "请用「通俗解释」的方式讲解这道题：用生活化的语言和类比，让基础薄弱的学生也能听懂。",
    "socratic": "请用「引导启发」的方式：不要直接给出最终答案，用 3-4 个递进式问题启发学生自己想出来。",
}


def _q_context(q: models.Question) -> str:
    parts = [f"【当前题目】\n{q.stem}"]
    if q.options:
        parts.append("选项：" + "；".join(f"{k}. {v}" for k, v in q.options.items()))
    parts.append(f"参考答案：{q.answer}")
    if q.analysis:
        parts.append(f"参考解析：{q.analysis}")
    return "\n".join(parts)


def _stream_raw(messages: list[dict], model: str, max_tokens: int = 4000):
    """流式调用 MiniMax / OpenAI 兼容接口，逐 token yield 文本。"""
    base = settings.llm_base_url.rstrip("/")
    url = f"{base}/text/chatcompletion_v2" if settings.llm_provider == "minimax" else f"{base}/chat/completions"
    payload = {"model": model, "messages": messages, "temperature": 0.6,
               "max_tokens": max_tokens, "stream": True}
    with httpx.stream("POST", url, headers={"Authorization": f"Bearer {settings.llm_api_key}"},
                      json=payload, timeout=180) as r:
        r.raise_for_status()
        for line in r.iter_lines():
            if not line or not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            try:
                j = _json.loads(data)
                delta = (j.get("choices") or [{}])[0].get("delta", {}).get("content")
            except Exception:
                continue
            if delta:
                yield delta


def chat_stream(curriculum: str, subject: str, q: models.Question, mode: str, history: list[dict]):
    """讲解对话流：system=该体系学科老师人设+题目；首轮按 mode 出讲解，之后接续对话。"""
    if not has_llm():
        yield _fallback(q, mode, None)
        return
    system = personas.system_prompt(curriculum, subject) + "\n\n" + _q_context(q)
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": CHAT_MODE_INSTR.get(mode, CHAT_MODE_INSTR["step"])},
    ]
    messages += history or []
    model = settings.llm_gen_model or settings.llm_model  # 用快速模型，流式更顺
    yield from _stream_raw(messages, model)  # 异常上抛，由端点包成 error 事件


def generate_questions(subject: str, kp_name: str, count: int = 5,
                       dmin: int = 1, dmax: int = 5,
                       qtypes: list[str] | None = None,
                       curriculum: str = "domestic") -> tuple[list[dict], str]:
    """Generate fresh questions for a knowledge point. Returns (questions, source)."""
    qtypes = qtypes or ["single", "fill", "solve"]
    if not has_llm():
        return _gen_fallback(kp_name, count), "fallback"
    # 分批生成（每批 ≤5 题）：避免单次输出超 token 被截断，且可累积部分成功
    BATCH = 5
    out: list[dict] = []
    remaining, batch_no = count, 0
    while remaining > 0:
        n = min(BATCH, remaining)
        batch_no += 1
        try:
            raw = _chat(_gen_prompt(subject, kp_name, n, dmin, dmax, qtypes, batch_no, curriculum),
                        max_tokens=12000, temperature=0.7,
                        model=settings.llm_gen_model or settings.llm_model)
            out.extend(_extract_questions(raw))
        except Exception as e:
            print(f"[llm] generate batch {batch_no} error: {e}")
            break  # 保留已成功批次
        remaining -= n
    if not out:
        return _gen_fallback(kp_name, count), "fallback"
    return out, "llm"
