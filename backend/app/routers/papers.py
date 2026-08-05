import re
import os
import random
import hashlib
import tempfile
from io import BytesIO
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, HRFlowable,
    Table, TableStyle, KeepTogether, Flowable,
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfbase.ttfonts import TTFont

from ..database import get_db
from .. import models, schemas, auth

router = APIRouter(prefix="/api/papers", tags=["papers"])

# ── 字体：CJK 用标准 CID（STSong-Light），西文/正文用 Arial 兼容的 Liberation Sans（贴近原卷）──
pdfmetrics.registerFont(UnicodeCIDFont('STSong-Light'))
_CJK_FONT = 'STSong-Light'

_SANS, _SANS_B, _SANS_I = 'LiberationSans', 'LiberationSans-Bold', 'LiberationSans-Italic'
try:
    _LIB = '/usr/share/fonts/truetype/liberation/'
    pdfmetrics.registerFont(TTFont(_SANS, _LIB + 'LiberationSans-Regular.ttf'))
    pdfmetrics.registerFont(TTFont(_SANS_B, _LIB + 'LiberationSans-Bold.ttf'))
    pdfmetrics.registerFont(TTFont(_SANS_I, _LIB + 'LiberationSans-Italic.ttf'))
    pdfmetrics.registerFontFamily(_SANS, normal=_SANS, bold=_SANS_B, italic=_SANS_I, boldItalic=_SANS_B)
except Exception:  # 字体缺失时退回 CJK 字体，保证不崩
    _SANS = _SANS_B = _SANS_I = _CJK_FONT

_FONT = _SANS  # 正文基准字体（无衬线，近 Arial）；CJK 段落由 _wrap_cjk 自动切到 STSong

# ── Constants ──
QTYPE_LABEL = {
    "single": "单选题", "multi": "多选题",
    "fill": "填空题", "solve": "解答题", "proof": "证明题",
}
QTYPE_ORDER = ["single", "multi", "fill", "solve", "proof"]
CN_NUM = ['一', '二', '三', '四', '五', '六', '七', '八', '九', '十']

# answer box heights (mm) per (qtype, space_size)
ANSWER_H: dict[str, dict[str, float]] = {
    "single": {"small": 0,    "medium": 0,    "large": 0},
    "multi":  {"small": 0,    "medium": 0,    "large": 0},
    "fill":   {"small": 12,   "medium": 18,   "large": 28},
    "solve":  {"small": 40,   "medium": 60,   "large": 90},
    "proof":  {"small": 50,   "medium": 75,   "large": 110},
}


# ── Custom flowable: ruled answer box ──
class AnswerBox(Flowable):
    def __init__(self, height_mm: float, line_spacing_mm: float = 9):
        super().__init__()
        self._h = height_mm * mm
        self._spacing = line_spacing_mm * mm

    def wrap(self, aw, ah):
        self._w = aw
        return aw, self._h

    def draw(self):
        c = self.canv
        c.saveState()
        c.setLineWidth(0.6)
        c.setStrokeColor(colors.HexColor('#cdbfb2'))
        c.roundRect(0, 0, self._w, self._h, 4)
        c.setDash(2, 4)
        c.setLineWidth(0.3)
        c.setStrokeColor(colors.HexColor('#ddd3c8'))
        y = self._spacing
        while y < self._h - 2:
            c.line(6, y, self._w - 6, y)
            y += self._spacing
        c.restoreState()


# ── LaTeX → Unicode converter ──
_GREEK = {
    r'\alpha':'α', r'\beta':'β', r'\gamma':'γ', r'\delta':'δ',
    r'\epsilon':'ε', r'\varepsilon':'ε', r'\zeta':'ζ', r'\eta':'η',
    r'\theta':'θ', r'\vartheta':'θ', r'\iota':'ι', r'\kappa':'κ',
    r'\lambda':'λ', r'\mu':'μ', r'\nu':'ν', r'\xi':'ξ',
    r'\pi':'π', r'\varpi':'π', r'\rho':'ρ', r'\varrho':'ρ',
    r'\sigma':'σ', r'\varsigma':'ς', r'\tau':'τ', r'\upsilon':'υ',
    r'\phi':'φ', r'\varphi':'φ', r'\chi':'χ', r'\psi':'ψ', r'\omega':'ω',
    r'\Gamma':'Γ', r'\Delta':'Δ', r'\Theta':'Θ', r'\Lambda':'Λ',
    r'\Xi':'Ξ', r'\Pi':'Π', r'\Sigma':'Σ', r'\Phi':'Φ', r'\Psi':'Ψ', r'\Omega':'Ω',
}
_OPS = {
    r'\times':'×', r'\div':'÷', r'\pm':'±', r'\mp':'∓', r'\cdot':'·',
    r'\leq':'≤', r'\le':'≤', r'\geq':'≥', r'\ge':'≥',
    r'\neq':'≠', r'\ne':'≠', r'\approx':'≈', r'\equiv':'≡', r'\sim':'∼',
    r'\infty':'∞', r'\in':'∈', r'\notin':'∉', r'\ni':'∋',
    r'\subset':'⊂', r'\supset':'⊃', r'\subseteq':'⊆', r'\supseteq':'⊇',
    r'\cup':'∪', r'\cap':'∩', r'\emptyset':'∅', r'\varnothing':'∅',
    r'\forall':'∀', r'\exists':'∃', r'\nexists':'∄',
    r'\nabla':'∇', r'\partial':'∂', r'\circ':'°', r'\degree':'°',
    r'\int':'∫', r'\iint':'∬', r'\iiint':'∭', r'\sum':'Σ', r'\prod':'Π',
    r'\rightarrow':'→', r'\leftarrow':'←', r'\leftrightarrow':'↔',
    r'\Rightarrow':'⇒', r'\Leftarrow':'⇐', r'\Leftrightarrow':'⇔', r'\to':'→',
    r'\ldots':'…', r'\cdots':'⋯', r'\vdots':'⋮', r'\ddots':'⋱',
    r'\mathbb{R}':'ℝ', r'\mathbb{Z}':'ℤ', r'\mathbb{Q}':'ℚ',
    r'\mathbb{N}':'ℕ', r'\mathbb{C}':'ℂ',
    r'\lim':'lim', r'\max':'max', r'\min':'min', r'\sup':'sup', r'\inf':'inf',
    r'\sin':'sin', r'\cos':'cos', r'\tan':'tan', r'\cot':'cot',
    r'\sec':'sec', r'\csc':'csc',
    r'\arcsin':'arcsin', r'\arccos':'arccos', r'\arctan':'arctan',
    r'\ln':'ln', r'\log':'log', r'\exp':'exp', r'\det':'det',
    r'\left(':'(', r'\right)':')', r'\left[':'[', r'\right]':']',
    r'\left\{':'{', r'\right\}':'}', r'\left|':'|', r'\right|':'|',
    r'\langle':'⟨', r'\rangle':'⟩', r'\|':'‖', r'\{':'{', r'\}':'}',
    r'\ ':' ', r'\,':' ', r'\;':' ', r'\!':'', r'\quad':'  ', r'\qquad':'    ',
    r'\\':' ',
}
_SUP = {'0':'⁰','1':'¹','2':'²','3':'³','4':'⁴','5':'⁵',
         '6':'⁶','7':'⁷','8':'⁸','9':'⁹','n':'ⁿ','i':'ⁱ','+':'⁺','-':'⁻','=':'⁼'}
_SUB = {'0':'₀','1':'₁','2':'₂','3':'₃','4':'₄','5':'₅',
         '6':'₆','7':'₇','8':'₈','9':'₉','n':'ₙ','i':'ᵢ','j':'ⱼ','k':'ₖ',
         'a':'ₐ','e':'ₑ','o':'ₒ','r':'ᵣ','u':'ᵤ','v':'ᵥ','x':'ₓ'}


def _esc(text: str) -> str:
    # STSong-Light 缺 U+00B7「·」字形（渲染成豆腐块），换成 Adobe-GB1 有字形的全角中点 U+30FB「・」
    text = text.replace('·', '・')
    return text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def _fmt(n) -> str:
    """分值显示：整数去掉小数点（15.0→15，2.5→2.5）。"""
    f = float(n)
    return str(int(f)) if f == int(f) else f"{f:g}"


# ── CJK 自动切字体：正文基准为无衬线 Liberation，遇到中日韩字符切回 STSong ──
_CJK_RE = re.compile(r'([⺀-鿿　-〿＀-￯・·]+)')


def _nbsp_paren(s: str) -> str:
    """Replace spaces inside （…） with &nbsp; so reportlab won't break mid-phrase, e.g. 'Common Law'."""
    return re.sub(r'（([^）]*)）', lambda m: '（' + m.group(1).replace(' ', '&nbsp;') + '）', s)


def _wrap_cjk(s: str) -> str:
    return _CJK_RE.sub(lambda m: f'<font name="{_CJK_FONT}">{m.group(1)}</font>', _nbsp_paren(s))


# ── 公式渲染：matplotlib mathtext 把 LaTeX 渲成 PNG（二维堆叠分数/根号/上标），贴近原卷 Cambria Math ──
import matplotlib                                       # noqa: E402
matplotlib.use('Agg')
matplotlib.rcParams['mathtext.fontset'] = 'stix'       # 类 Cambria Math 的衬线数学字体
from matplotlib.mathtext import MathTextParser          # noqa: E402
from matplotlib import mathtext as _mpl_mathtext         # noqa: E402
from matplotlib.font_manager import FontProperties       # noqa: E402

_MATH_DIR = tempfile.mkdtemp(prefix='paperqmath_')
_math_cache: dict = {}
_MATH_PARSER = MathTextParser('path')


def _flatten_envs(s: str) -> str:
    """mathtext 不支持 cases/array/matrix/aligned 等多行环境（含 \\\\ 换行、& 对齐），
    拍平成单行可渲形式，否则解析抛异常回退纯文本、露出裸 \\。"""
    def _cases(m):
        rows = [r.replace('&', ' ').strip() for r in re.split(r'\\\\', m.group(1)) if r.strip()]
        return r'\left\{\,' + r',\ \ '.join(rows) + r'\right.'
    s = re.sub(r'\\begin\{cases\}([\s\S]*?)\\end\{cases\}', _cases, s)

    def _flat(m):
        rows = [r.replace('&', ' ').strip() for r in re.split(r'\\\\', m.group(2)) if r.strip()]
        return r'\ \ '.join(rows)
    s = re.sub(
        r'\\begin\{(array|matrix|pmatrix|bmatrix|vmatrix|aligned|align\*?|gathered|split)\}'
        r'(?:\{[^}]*\})?([\s\S]*?)\\end\{\1\}', _flat, s)

    s = re.sub(r'\\\\', r',\ ', s)   # 兜底：环境外残余的换行符
    return s


def _clean_for_mathtext(latex: str) -> str:
    s = latex.strip()
    s = s.replace(r'\displaystyle', '').replace(r'\!', '')
    s = _flatten_envs(s)                                # 多行环境拍平（cases 联立方程等）
    s = re.sub(r'\\text\s*\{', r'\\mathrm{', s)         # mathtext 对 \text 支持差，换 \mathrm
    s = s.replace('°', r'^{\circ}').replace('％', r'\%').replace('%', r'\%')
    return s


def _render_math_inline(latex: str, fontsize: float) -> str | None:
    """把 LaTeX 渲成透明 PNG，返回内联 <img>（含基线对齐 valign）。失败返回 None 交给调用方兜底。"""
    key = (latex, round(float(fontsize), 1))
    if key in _math_cache:
        return _math_cache[key]
    try:
        s = _clean_for_mathtext(latex)
        prop = FontProperties(size=fontsize)
        vp = _MATH_PARSER.parse(f'${s}$', dpi=72, prop=prop)   # 点为单位（72dpi）：width/height/depth
        w_pt, h_pt, d_pt = float(vp.width), float(vp.height), float(vp.depth)
        path = os.path.join(_MATH_DIR, hashlib.md5(repr(key).encode()).hexdigest() + '.png')
        if not os.path.exists(path):
            _mpl_mathtext.math_to_image(f'${s}$', path, prop=prop, dpi=400, format='png', color='#1a1a1a')
        tag = f'<img src="{path}" width="{w_pt:.2f}" height="{h_pt:.2f}" valign="{-d_pt:.2f}"/>'
        _math_cache[key] = tag
        return tag
    except Exception:
        _math_cache[key] = None
        return None


def _math_to_markup(expr: str) -> str:
    """把一段 LaTeX 数学转成 reportlab 富文本：上下标用 <super>/<sub>（字体无 ²³ 字形，必须用真实小号字抬升），
    其余符号转 Unicode。先整体转义 &<> 再插标签，避免标签被转义、也避免不等号 <> 破坏 XML。"""
    t = _esc(expr)  # 转义 + ·→・

    # 度数：45^\circ / 45^{\circ} → 45°（须在上下标处理前消化掉 ^）
    t = re.sub(r'\^\s*\{?\s*\\circ\s*\}?', '°', t)

    # 去环境（含列格式 {cc}）+ 多行换行转逗号
    t = re.sub(r'\\begin\{[^}]+\}(?:\{[^}]*\})?', '', t)
    t = re.sub(r'\\end\{[^}]+\}', '', t)
    t = re.sub(r'\s*\\\\\s*', '，', t)
    t = t.replace('&amp;', ' ').replace('&', ' ')

    # 拆字体/装饰命令
    for cmd in (r'\\text', r'\\mathrm', r'\\mathbf', r'\\mathit',
                r'\\mathsf', r'\\boldsymbol', r'\\overline', r'\\underline',
                r'\\hat', r'\\tilde', r'\\vec', r'\\bar', r'\\dot', r'\\ddot'):
        t = re.sub(cmd + r'\{([^{}]*)\}', r'\1', t)

    # 命名符号（希腊/运算符）先解析，保证上下标内容干净
    for k, v in sorted({**_GREEK, **_OPS}.items(), key=lambda x: -len(x[0])):
        t = t.replace(k, v)

    # 逐层解析嵌套结构：sqrt → 上下标(标签) → frac
    for _ in range(5):
        t = re.sub(r'\\sqrt\[([^\]]*)\]\{([^{}]*)\}', r'∜(\2)', t)
        t = re.sub(r'\\sqrt\{([^{}]*)\}', r'√(\1)', t)
        t = re.sub(r'\^\{([^{}]*)\}', r'<super>\1</super>', t)
        t = re.sub(r'\^(\w)', r'<super>\1</super>', t)
        t = re.sub(r'_\{([^{}]*)\}', r'<sub>\1</sub>', t)
        t = re.sub(r'_(\w)', r'<sub>\1</sub>', t)
        t = re.sub(r'\\[dt]?frac\{([^{}]*)\}\{([^{}]*)\}', r'(\1)/(\2)', t)

    # 清掉残余 LaTeX
    t = re.sub(r'\\[a-zA-Z]+\{([^{}]*)\}', r'\1', t)
    t = re.sub(r'\\[a-zA-Z]+\*?\s*', '', t)
    t = re.sub(r'[{}]', '', t)

    return t.strip()


# 数学分隔符：$$..$$ / \[..\] / $..$ / \(..\)
_MATH_SPAN = re.compile(r'\$\$([\s\S]+?)\$\$|\\\[([\s\S]+?)\\\]|\$([^$\n]+?)\$|\\\(([\s\S]+?)\\\)')


_EMBEDDED_OPTS = re.compile(r'\s*(?<![A-Za-z\d])[A-D][.．]\s')


def _clean_stem(stem: str, has_options: bool) -> str:
    """Fix two common LLM artefacts:
    1. Embedded options in stem ("... A. foo B. bar ...") when options dict is present.
    2. Literal newlines inside stem text (e.g. "Rule of\nLaw") → single space.
    """
    # Normalise internal newlines to space first
    stem = re.sub(r'\n+', ' ', stem).strip()
    # Strip embedded A/B/C/D options from stem tail when options are already stored separately
    if has_options:
        m = _EMBEDDED_OPTS.search(stem, 4)  # skip first 4 chars so "A. Explain..." stems survive
        if m:
            stem = stem[:m.start()].rstrip()
    return stem


def _convert_tex(text: str, fontsize: float = 11.0) -> str:
    """返回可直接喂给 reportlab Paragraph 的字符串：非数学段转义+CJK 切字体，数学段渲成 <img>（失败回退富文本标记）。"""
    text = text or ''
    out, last = [], 0
    for m in _MATH_SPAN.finditer(text):
        if m.start() > last:
            out.append(_wrap_cjk(_esc(text[last:m.start()])))
        math = next(g for g in m.groups() if g is not None)
        img = _render_math_inline(math, fontsize)
        out.append(img if img is not None else _math_to_markup(math))
        last = m.end()
    if last < len(text):
        out.append(_wrap_cjk(_esc(text[last:])))
    return ''.join(out)


def _para(text: str, style) -> Paragraph:
    return Paragraph(_convert_tex(text, getattr(style, 'fontSize', 11)), style)


_INK = colors.HexColor('#1a1a1a')
_MUTE = colors.HexColor('#6b7280')
_ACCENT = colors.HexColor('#b0432f')        # 朱砂红，全站强调色
_SECTION_BG = colors.HexColor('#f6efe9')    # 暖白卷面底纹
_RULE = colors.HexColor('#d8ccc2')


def _build_styles():
    # Liberation Sans 段落不能用 wordWrap='CJK'——CJK splitter 遇到 <img> 空 fragment 会崩
    # 只有真正输出中文（填写栏/说明）的样式才加 wordWrap='CJK'
    ck = dict(wordWrap='CJK')
    return {
        'title':     ParagraphStyle('title',     fontName=_SANS_B, fontSize=17, leading=22, alignment=TA_CENTER, textColor=_INK, spaceAfter=4),
        'meta':      ParagraphStyle('meta',      fontName=_SANS,   fontSize=9.5, leading=15, alignment=TA_CENTER, textColor=_MUTE, spaceAfter=2),
        'fill':      ParagraphStyle('fill',      **ck, fontName=_CJK_FONT, fontSize=10.5, leading=16, textColor=_INK),
        'section':   ParagraphStyle('section',   fontName=_SANS_B, fontSize=12.5, leading=17, textColor=_INK),
        'section_r': ParagraphStyle('section_r', fontName=_SANS_B, fontSize=11, leading=17, alignment=TA_RIGHT, textColor=_INK),
        'q':         ParagraphStyle('q',         fontName=_SANS,   fontSize=11, leading=18, textColor=_INK),
        'marks':     ParagraphStyle('marks',     fontName=_SANS_B, fontSize=10.5, leading=18, alignment=TA_RIGHT, textColor=_INK),
        'opt':       ParagraphStyle('opt',       fontName=_SANS,   fontSize=11, leading=18, leftIndent=16, textColor=_INK),
        'ans_lbl':   ParagraphStyle('ans_lbl',   **ck, fontName=_CJK_FONT, fontSize=10, leading=15, leftIndent=16, textColor=_MUTE),
        'answer':    ParagraphStyle('answer',    fontName=_SANS,   fontSize=10, leading=16, leftIndent=16, textColor=colors.HexColor('#2d6a2d')),
        'small':     ParagraphStyle('small',     fontName=_SANS,   fontSize=9,  leading=13, textColor=_MUTE),
    }


def _make_header_footer(title: str, score_text: str, margin: float):
    def decorator(canvas, doc):
        canvas.saveState()
        w, h = A4
        # 运行页眉（仅第 2 页起，避免与首页标题重复）：左卷名、右满分、细分隔线
        if doc.page > 1:
            canvas.setFont(_CJK_FONT, 8.5)
            canvas.setFillColor(_MUTE)
            canvas.drawString(margin, h - 13 * mm, title[:38])
            canvas.drawRightString(w - margin, h - 13 * mm, score_text)
            canvas.setStrokeColor(_RULE)
            canvas.setLineWidth(0.5)
            canvas.line(margin, h - 14.5 * mm, w - margin, h - 14.5 * mm)
        # 页脚页码
        canvas.setFont(_CJK_FONT, 9)
        canvas.setFillColor(colors.HexColor('#999999'))
        canvas.drawCentredString(w / 2, 11 * mm, f"— {doc.page} —")
        canvas.restoreState()
    return decorator


# ── PDF endpoint ──
@router.get("/{pid}/pdf")
def export_pdf(
    pid: int,
    school: str = Query("", description="学校名称"),
    teacher: str = Query("", description="教师姓名"),
    class_name: str = Query("", description="班级"),
    date: str = Query("", description="考试日期"),
    show_answer: bool = Query(False, description="含答案"),
    answer_space: str = Query("medium", description="答题区大小 small/medium/large"),
    db: Session = Depends(get_db),
    _: models.User = Depends(auth.get_current_user),
):
    paper = db.get(models.Paper, pid)
    if not paper:
        raise HTTPException(404, "试卷不存在")

    qs = db.query(models.Question).filter(
        models.Question.id.in_(paper.question_ids or [])
    ).all()
    order = {qid: i for i, qid in enumerate(paper.question_ids or [])}
    qs.sort(key=lambda x: order.get(x.id, 0))

    space = answer_space if answer_space in ("small", "medium", "large") else "medium"
    S = _build_styles()
    buf = BytesIO()
    MARGIN = 22 * mm

    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        leftMargin=MARGIN, rightMargin=MARGIN,
        topMargin=MARGIN, bottomMargin=22 * mm,
    )

    story: list = []

    # ── 试卷标题 ──
    story.append(_para(paper.title, S['title']))

    info_parts = []
    if school:     info_parts.append(f"学校：{school}")
    if teacher:    info_parts.append(f"教师：{teacher}")
    if class_name: info_parts.append(f"班级：{class_name}")
    score_parts = [f"满分 {_fmt(paper.total_score)} 分", f"时长 {paper.duration} 分钟"]
    # 学校/教师一行，满分/时长一行，避免挤成一长串
    if info_parts:
        story.append(_para("　　".join(info_parts), S['meta']))
    story.append(_para("　　".join(score_parts), S['meta']))
    story.append(HRFlowable(width="100%", thickness=1.0, color=_INK, spaceBefore=6, spaceAfter=10))

    # ── 姓名 / 班级 / 考号填写栏（CJK，用 STSong）──
    col_w = (A4[0] - MARGIN * 2) / 3
    fill_table = Table(
        [["姓名：＿＿＿＿＿＿＿", "班级：＿＿＿＿＿＿＿", "考号：＿＿＿＿＿＿＿"]],
        colWidths=[col_w] * 3,
    )
    fill_table.setStyle(TableStyle([
        ('FONT', (0, 0), (-1, -1), _CJK_FONT, 10.5),
        ('TEXTCOLOR', (0, 0), (-1, -1), _INK),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 9),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(fill_table)
    story.append(HRFlowable(width="100%", thickness=0.6, color=_RULE, spaceAfter=2))

    # ── 按题型分区 ──
    type_groups: dict[str, list] = {}
    for q in qs:
        type_groups.setdefault(q.qtype, []).append(q)

    global_idx = 1
    section_num = 0

    for qtype in QTYPE_ORDER:
        group = type_groups.get(qtype, [])
        if not group:
            continue

        content_w = A4[0] - MARGIN * 2
        scores = [q.score for q in group]
        total_score = sum(scores)
        score_note = f"每题 {_fmt(scores[0])} 分，" if len(set(scores)) == 1 else ""
        section_label = CN_NUM[section_num] if section_num < len(CN_NUM) else str(section_num + 1)
        # 原卷风格：加粗小节名居左，分值右对齐加粗，下方一条细线
        sec_left = _para(f"{section_label}、{QTYPE_LABEL.get(qtype, qtype)}", S['section'])
        sec_right = _para(f"共 {len(group)} 题　{score_note}共 {_fmt(total_score)} 分", S['section_r'])
        sec_tbl = Table([[sec_left, sec_right]], colWidths=[content_w * 0.5, content_w * 0.5])
        sec_tbl.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'BOTTOM'),
            ('LEFTPADDING', (0, 0), (-1, -1), 0),
            ('RIGHTPADDING', (0, 0), (-1, -1), 0),
            ('TOPPADDING', (0, 0), (-1, -1), 0),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
        ]))
        story.append(Spacer(1, 13))
        story.append(sec_tbl)
        story.append(HRFlowable(width="100%", thickness=0.8, color=_INK, spaceBefore=1, spaceAfter=8))
        section_num += 1

        for q in group:
            items: list = []

            # 题号(加粗) + 题干 ｜ 分值右对齐加粗（原卷格式）
            mark_w = 58
            stem_html = _convert_tex(
                _clean_stem(q.stem, bool(q.options)), S['q'].fontSize
            )
            stem_para = Paragraph(f"<b>{global_idx}.</b>　{stem_html}", S['q'])
            mark_para = _para(f"（{_fmt(q.score)} 分）", S['marks'])
            qrow = Table([[stem_para, mark_para]], colWidths=[content_w - mark_w, mark_w])
            qrow.setStyle(TableStyle([
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('LEFTPADDING', (0, 0), (-1, -1), 0),
                ('RIGHTPADDING', (0, 0), (-1, -1), 0),
                ('TOPPADDING', (0, 0), (-1, -1), 0),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
            ]))
            items.append(qrow)

            # Options for choice questions
            if q.options and qtype in ('single', 'multi'):
                opts = sorted(q.options.items()) if isinstance(q.options, dict) else []
                if len(opts) == 4:
                    # 2×2 grid
                    row1 = [_para(f"{opts[0][0]}．{opts[0][1]}", S['opt']),
                            _para(f"{opts[1][0]}．{opts[1][1]}", S['opt'])]
                    row2 = [_para(f"{opts[2][0]}．{opts[2][1]}", S['opt']),
                            _para(f"{opts[3][0]}．{opts[3][1]}", S['opt'])]
                    opt_w = content_w / 2
                    opt_tbl = Table([row1, row2], colWidths=[opt_w, opt_w])
                    opt_tbl.setStyle(TableStyle([
                        ('TOPPADDING', (0, 0), (-1, -1), 2),
                        ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
                        ('LEFTPADDING', (0, 0), (-1, -1), 6),
                    ]))
                    items.append(opt_tbl)
                else:
                    for k, v in opts:
                        items.append(_para(f"{k}．{v}", S['opt']))

            # 答题区：选择题给括号；其余留白（贴近原卷，无横线框）
            box_h = ANSWER_H.get(qtype, {}).get(space, 0)
            if qtype in ('single', 'multi'):
                items.append(_para("答：（　　　　）", S['ans_lbl']))
            elif box_h > 0:
                items.append(Spacer(1, box_h * mm))

            # Optional answer key
            if show_answer and q.answer:
                items.append(_para(f"【答案】{q.answer}", S['answer']))
            if show_answer and q.analysis:
                items.append(_para(f"【解析】{q.analysis}", S['answer']))

            # 题干+选项保持同页不拆；大段留白与答案可自然跨页
            keep_block, flow = [], []
            seen_spacer = False
            for it in items:
                if isinstance(it, Spacer):
                    seen_spacer = True
                (flow if seen_spacer else keep_block).append(it)
            story.append(KeepTogether(keep_block))
            for it in flow:
                story.append(it)

            story.append(Spacer(1, 6))
            global_idx += 1

    score_text = f"满分 {_fmt(paper.total_score)} 分"
    dec = _make_header_footer((paper.title or "").replace('·', '・'), score_text, MARGIN)
    doc.build(story, onFirstPage=dec, onLaterPages=dec)

    buf.seek(0)
    safe_title = re.sub(r'[^\w一-鿿\-]', '_', paper.title)[:40]
    ascii_name = f"paper_{pid}.pdf"
    utf8_name = quote(f"{safe_title}.pdf", safe='')
    return StreamingResponse(
        buf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename=\"{ascii_name}\"; filename*=UTF-8''{utf8_name}",
            "Access-Control-Expose-Headers": "Content-Disposition",
        },
    )


# ── existing endpoints ──

@router.post("/generate", response_model=schemas.PaperDetailOut)
def generate_paper(
    cfg: schemas.PaperGenConfig,
    db: Session = Depends(get_db),
    current: models.User = Depends(auth.get_current_user),
):
    query = db.query(models.Question).filter(models.Question.status == "published")
    if cfg.curriculum:
        query = query.filter(models.Question.curriculum == cfg.curriculum)
    if cfg.subject:
        query = query.filter(models.Question.subject == cfg.subject)
    if cfg.knowledge_ids:
        query = query.filter(models.Question.knowledge_id.in_(cfg.knowledge_ids))
    if cfg.qtypes:
        query = query.filter(models.Question.qtype.in_(cfg.qtypes))
    query = query.filter(
        models.Question.difficulty >= cfg.difficulty_min,
        models.Question.difficulty <= cfg.difficulty_max,
    )
    pool = query.all()
    if not pool:
        raise HTTPException(400, "题库中没有符合条件的题目，请放宽筛选条件或先录入题目。")

    random.shuffle(pool)
    selected = pool[: cfg.count]
    selected.sort(key=lambda x: x.difficulty)

    total = sum(q.score for q in selected)
    paper = models.Paper(
        title=cfg.title,
        curriculum=cfg.curriculum,
        subject=cfg.subject,
        total_score=total,
        duration=cfg.duration,
        question_ids=[q.id for q in selected],
        config=cfg.model_dump(),
        owner_id=current.id,
    )
    db.add(paper)
    db.commit()
    db.refresh(paper)

    out = schemas.PaperDetailOut.model_validate(paper)
    out.questions = [schemas.QuestionOut.model_validate(q) for q in selected]
    return out


# 排版用题型顺序：选择→多选→判断→填空→解答
_QTYPE_ORDER = {"single": 0, "multiple": 1, "judge": 2, "fill": 3, "solve": 4}


@router.post("/manual", response_model=schemas.PaperDetailOut)
def assemble_paper(
    cfg: schemas.PaperManualConfig,
    db: Session = Depends(get_db),
    current: models.User = Depends(auth.get_current_user),
):
    """从题库直接指定题目组卷：按题型分组、组内按难度从易到难排版。"""
    if not cfg.question_ids:
        raise HTTPException(400, "请至少选择一道题。")
    rows = db.query(models.Question).filter(models.Question.id.in_(cfg.question_ids)).all()
    by_id = {q.id: q for q in rows}
    selected = [by_id[i] for i in cfg.question_ids if i in by_id]
    if not selected:
        raise HTTPException(400, "所选题目不存在或已被删除。")
    selected.sort(key=lambda q: (_QTYPE_ORDER.get(q.qtype, 99), q.difficulty))

    total = sum(q.score for q in selected)
    paper = models.Paper(
        title=cfg.title,
        # 手动组卷没有显式 scope：从第一道题推断（勾选来源于同一学科的题库列表）
        curriculum=selected[0].curriculum,
        subject=selected[0].subject,
        total_score=total,
        duration=cfg.duration,
        question_ids=[q.id for q in selected],
        config=cfg.model_dump(),
        owner_id=current.id,
    )
    db.add(paper)
    db.commit()
    db.refresh(paper)

    out = schemas.PaperDetailOut.model_validate(paper)
    out.questions = [schemas.QuestionOut.model_validate(q) for q in selected]
    return out


@router.get("", response_model=list[schemas.PaperOut])
def list_papers(
    curriculum: str | None = None,
    subject: str | None = None,
    db: Session = Depends(get_db),
    current: models.User = Depends(auth.get_current_user),
):
    query = db.query(models.Paper).filter(models.Paper.owner_id == current.id)
    if curriculum:
        query = query.filter(models.Paper.curriculum == curriculum)
    if subject:
        query = query.filter(models.Paper.subject == subject)
    return query.order_by(models.Paper.id.desc()).all()


@router.get("/{pid}", response_model=schemas.PaperDetailOut)
def get_paper(pid: int, db: Session = Depends(get_db), _: models.User = Depends(auth.get_current_user)):
    paper = db.get(models.Paper, pid)
    if not paper:
        raise HTTPException(404, "试卷不存在")
    qs = db.query(models.Question).filter(models.Question.id.in_(paper.question_ids or [])).all()
    order = {qid: i for i, qid in enumerate(paper.question_ids or [])}
    qs.sort(key=lambda x: order.get(x.id, 0))
    out = schemas.PaperDetailOut.model_validate(paper)
    out.questions = [schemas.QuestionOut.model_validate(q) for q in qs]
    return out


@router.patch("/{pid}", response_model=schemas.PaperOut)
def update_paper(
    pid: int,
    body: schemas.PaperUpdate,
    db: Session = Depends(get_db),
    current: models.User = Depends(auth.get_current_user),
):
    paper = db.get(models.Paper, pid)
    if not paper:
        raise HTTPException(404, "试卷不存在")
    if body.title is not None:
        t = body.title.strip()
        if not t:
            raise HTTPException(400, "标题不能为空")
        paper.title = t
    if body.duration is not None:
        paper.duration = body.duration
    db.commit()
    db.refresh(paper)
    return schemas.PaperOut.model_validate(paper)


@router.delete("/{pid}")
def delete_paper(pid: int, db: Session = Depends(get_db), current: models.User = Depends(auth.get_current_user)):
    paper = db.get(models.Paper, pid)
    if not paper:
        raise HTTPException(404, "试卷不存在")
    db.delete(paper)
    db.commit()
    return {"ok": True}
