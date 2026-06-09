# -*- coding: utf-8 -*-
"""从人教版理科四科电子课本目录抽取章节级知识点，写入 knowledge_points 表。
用法：
  python3 extract_knowledge.py            # dry-run，仅打印
  python3 extract_knowledge.py --write     # 写入数据库（幂等，按 name+curriculum+subject+grade 去重）
依赖：pymupdf psycopg2-binary （见 .venv-ingest）
"""
import re, os, glob, sys
import fitz

ROOT = os.environ.get("ROOT", "/Users/zsj/Downloads/高中全科电子课本")
DB = dict(host=os.environ.get("DB_HOST", "localhost"), port=int(os.environ.get("DB_PORT", "5432")),
          dbname="mathsaas", user="saas", password="saas")
CURRICULUM = "domestic"
MAP = [("高中数学/人教版(A版)", "math"), ("高中物理/人教版", "physics"),
       ("高中化学/人教版", "chemistry"), ("高中生物/人教版", "biology")]
CN = "一二三四五六七八九十"


def cn_digit(s):
    s = s.strip(); m = {str(i + 1): CN[i] for i in range(9)}
    fw = {chr(0xFF10 + i): str(i) for i in range(10)}
    s = "".join(fw.get(c, c) for c in s); return m.get(s, s)


def volume_label(fn):
    name = os.path.basename(fn); elective = "选择性必修" in name; num = None
    mm = re.search(r"第([一二三四五六七八九])册", name)
    if mm: num = mm.group(1)
    if not num:
        mm = re.search(r"(选择性必修|必修)\s*([0-9０-９一二三四五六七八九])", name)
        if mm: num = cn_digit(mm.group(2))
    return ("选必" if elective else "必修") + (num or "")


SKIP = re.compile(r"^(阅读与思考|小结|复习参考题|复习与提高|信息技术应用|探究与发现|数学建模|"
    r"文献阅读|实验活动|整理与提升|课题研究|学生实验|索引|附录|绪言|序言|章末|本章|"
    r"科学|资料卡片|研究与实践|方法导引|信息搜索|化学与职业|练习与应用|思考与讨论|探究|"
    r"生物科技进展|生物科学史话|科学家访谈|致同学们|走进|主编寄语|目\s*录|学业)")
CHAP = re.compile(r"^第\s*([一二三四五六七八九十]+|\d+)\s*章[\s　]*(.+)$")
SEC_JIE = re.compile(r"^第\s*([一二三四五六七八九十]+|\d+)\s*节[\s　]*(.+)$")
SEC_NN = re.compile(r"^[０-９0-9]+[．\.][０-９0-9]+(?:[．\.][０-９0-9]+)?[\s　]+(.+)$")
SEC_N = re.compile(r"^(\d{1,2})[．\.]\s*([^\d\s].+)$")


def clean(s):
    s = s.strip()
    s = re.sub(r"[\.·・…‥　\s]{2,}.*$", "", s)
    s = re.sub(r"[\s　]*\d+\s*$", "", s)
    s = re.sub(r"[\.·・…‥]+$", "", s)
    s = re.sub(r"\s{2,}", " ", s).strip()
    return s


def hits(text):
    c = s = 0
    for ln in text.split("\n"):
        ln = ln.strip()
        if CHAP.match(ln): c += 1
        elif SEC_JIE.match(ln) or SEC_NN.match(ln): s += 1
    return c, s


def extract(path):
    doc = fitz.open(path); kps = []; cur = None; seen = set(); use_N = False
    toc_pages = []
    for i in range(min(14, len(doc))):
        t = doc[i].get_text(); c, s = hits(t)
        if c >= 1 and s >= 2: toc_pages.append((i, t))
    if not toc_pages:
        for i in range(min(14, len(doc))):
            t = doc[i].get_text()
            cN = sum(1 for ln in t.split("\n") if CHAP.match(ln.strip()))
            sN = sum(1 for ln in t.split("\n") if SEC_N.match(ln.strip()))
            if cN >= 1 and sN >= 2: toc_pages.append((i, t)); use_N = True
    for i, t in toc_pages:
        for raw in t.split("\n"):
            ln = raw.strip()
            if not ln: continue
            mc = CHAP.match(ln)
            if mc: cur = clean(mc.group(2)); continue
            nm = None
            for rgx, gi in ((SEC_JIE, 2), (SEC_NN, 1)):
                m = rgx.match(ln)
                if m: nm = clean(m.group(gi)); break
            if nm is None and use_N:
                m = SEC_N.match(ln)
                if m: nm = clean(m.group(2))
            if nm and not SKIP.match(nm) and 1 < len(nm) <= 40 and nm not in seen:
                seen.add(nm); kps.append((cur, nm))
    return kps


def collect():
    rows = []  # (name, subject, grade)
    for d, sid in MAP:
        for f in sorted(glob.glob(os.path.join(ROOT, d, "*.pdf"))):
            vol = volume_label(f)
            for ch, nm in extract(f):
                rows.append((nm, sid, vol))
    return rows


def main():
    write = "--write" in sys.argv
    rows = collect()
    print(f"抽取 {len(rows)} 个知识点（{'写库' if write else 'dry-run'}）")
    if not write:
        for nm, sid, vol in rows[:10]:
            print(f"  {sid}·{vol}  {nm}")
        return
    import psycopg2
    conn = psycopg2.connect(**DB); cur = conn.cursor()
    cur.execute("SELECT name,subject,grade FROM knowledge_points WHERE curriculum=%s", (CURRICULUM,))
    existing = set(cur.fetchall())
    ins = 0
    for nm, sid, vol in rows:
        if (nm, sid, vol) in existing:
            continue
        cur.execute(
            "INSERT INTO knowledge_points (name,curriculum,subject,grade,parent_id) VALUES (%s,%s,%s,%s,NULL)",
            (nm, CURRICULUM, sid, vol))
        existing.add((nm, sid, vol)); ins += 1
    conn.commit(); cur.close(); conn.close()
    print(f"新增 {ins}，跳过 {len(rows) - ins}（已存在）。")


if __name__ == "__main__":
    main()
