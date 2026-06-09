"""Seed initial data: teacher/admin, a class with students, knowledge points and a question bank."""
import random
from sqlalchemy.orm import Session

from .database import SessionLocal, engine, Base
from . import models, auth

KNOWLEDGE = [
    # (name, grade)
    ("有理数及其运算", "七年级"),
    ("整式的加减", "七年级"),
    ("一元一次方程", "七年级"),
    ("几何图形初步", "七年级"),
    ("相交线与平行线", "七年级"),
    ("二元一次方程组", "七年级"),
    ("不等式与不等式组", "七年级"),
    ("三角形", "八年级"),
    ("全等三角形", "八年级"),
    ("轴对称", "八年级"),
    ("整式的乘法与因式分解", "八年级"),
    ("分式", "八年级"),
    ("勾股定理", "八年级"),
    ("一次函数", "八年级"),
    ("二次根式", "八年级"),
    ("一元二次方程", "九年级"),
    ("二次函数", "九年级"),
    ("旋转", "九年级"),
    ("圆", "九年级"),
    ("相似", "九年级"),
    ("锐角三角函数", "九年级"),
    ("概率初步", "九年级"),
]

# A compact but real question bank. answer for choice = letter; fill/solve = value/expression.
QUESTIONS = [
    # 有理数
    {"kp": "有理数及其运算", "qtype": "single", "stem": "计算 (-3) + (-5) 的结果是？",
     "options": {"A": "-8", "B": "8", "C": "-2", "D": "2"}, "answer": "A", "difficulty": 1, "ability": "运算",
     "analysis": "同号两数相加，取相同符号并把绝对值相加：-(3+5)=-8。"},
    {"kp": "有理数及其运算", "qtype": "single", "stem": "下列各数中，绝对值最大的是？",
     "options": {"A": "-3", "B": "2", "C": "-4", "D": "1"}, "answer": "C", "difficulty": 2, "ability": "运算",
     "analysis": "|-4|=4 最大。"},
    {"kp": "有理数及其运算", "qtype": "fill", "stem": "计算：(-2)³ = ____。", "answer": "-8",
     "difficulty": 2, "ability": "运算", "analysis": "(-2)³=(-2)(-2)(-2)=-8。"},
    {"kp": "有理数及其运算", "qtype": "judge", "stem": "判断：两个负数相乘结果为负数。",
     "options": {"T": "正确", "F": "错误"}, "answer": "F", "difficulty": 1, "ability": "推理",
     "analysis": "负负得正，结果为正数。"},
    # 一元一次方程
    {"kp": "一元一次方程", "qtype": "single", "stem": "方程 2x - 3 = 7 的解是？",
     "options": {"A": "x=2", "B": "x=5", "C": "x=-2", "D": "x=4"}, "answer": "B", "difficulty": 1, "ability": "运算",
     "analysis": "移项 2x=10，x=5。"},
    {"kp": "一元一次方程", "qtype": "fill", "stem": "若 3(x-1)=2x+4，则 x = ____。", "answer": "7",
     "difficulty": 2, "ability": "运算", "analysis": "3x-3=2x+4，x=7。"},
    {"kp": "一元一次方程", "qtype": "solve",
     "stem": "某班买篮球花费 240 元，每个篮球比足球贵 10 元，已知足球每个 30 元，问买了几个篮球？",
     "answer": "6个", "difficulty": 3, "ability": "应用",
     "analysis": "篮球单价 30+10=40 元，240÷40=6 个。"},
    # 二元一次方程组
    {"kp": "二元一次方程组", "qtype": "solve", "stem": "解方程组：x+y=10，x-y=2。",
     "answer": "x=6, y=4", "difficulty": 2, "ability": "运算",
     "analysis": "两式相加 2x=12，x=6；代回 y=4。"},
    {"kp": "二元一次方程组", "qtype": "single", "stem": "若 x+y=5 且 x=2y，则 x 等于？",
     "options": {"A": "10/3", "B": "5/3", "C": "2", "D": "3"}, "answer": "A", "difficulty": 3, "ability": "运算",
     "analysis": "2y+y=5，y=5/3，x=2y=10/3。"},
    # 三角形 / 勾股
    {"kp": "三角形", "qtype": "single", "stem": "三角形三个内角之和等于？",
     "options": {"A": "90°", "B": "180°", "C": "270°", "D": "360°"}, "answer": "B", "difficulty": 1, "ability": "推理",
     "analysis": "三角形内角和定理。"},
    {"kp": "勾股定理", "qtype": "single", "stem": "直角三角形两直角边为 3 和 4，斜边长为？",
     "options": {"A": "5", "B": "6", "C": "7", "D": "25"}, "answer": "A", "difficulty": 2, "ability": "运算",
     "analysis": "√(3²+4²)=√25=5。"},
    {"kp": "勾股定理", "qtype": "fill", "stem": "直角三角形斜边为 13，一条直角边为 5，另一条直角边为 ____。",
     "answer": "12", "difficulty": 2, "ability": "运算", "analysis": "√(13²-5²)=√144=12。"},
    {"kp": "勾股定理", "qtype": "solve",
     "stem": "一架 10 米长的梯子靠墙，梯子底端离墙 6 米，求梯子顶端离地面的高度。",
     "answer": "8米", "difficulty": 3, "ability": "应用", "analysis": "√(10²-6²)=√64=8 米。"},
    # 一次函数
    {"kp": "一次函数", "qtype": "single", "stem": "一次函数 y=2x+1 的图象不经过哪个象限？",
     "options": {"A": "第一象限", "B": "第二象限", "C": "第三象限", "D": "第四象限"}, "answer": "D",
     "difficulty": 3, "ability": "推理", "analysis": "k>0,b>0，图象过一、二、三象限，不过第四象限。"},
    {"kp": "一次函数", "qtype": "fill", "stem": "一次函数 y=kx+3 过点 (1,5)，则 k = ____。", "answer": "2",
     "difficulty": 2, "ability": "运算", "analysis": "5=k+3，k=2。"},
    # 一元二次方程
    {"kp": "一元二次方程", "qtype": "single", "stem": "方程 x²-5x+6=0 的两根是？",
     "options": {"A": "2和3", "B": "1和6", "C": "-2和-3", "D": "2和-3"}, "answer": "A", "difficulty": 2,
     "ability": "运算", "analysis": "因式分解 (x-2)(x-3)=0，x=2 或 x=3。"},
    {"kp": "一元二次方程", "qtype": "fill", "stem": "方程 x²=9 的解为 x = ____。", "answer": "±3",
     "difficulty": 1, "ability": "运算", "analysis": "x=3 或 x=-3。"},
    {"kp": "一元二次方程", "qtype": "solve", "stem": "用配方法解方程 x²+6x+5=0。",
     "answer": "x=-1 或 x=-5", "difficulty": 4, "ability": "推理",
     "analysis": "(x+3)²=4，x+3=±2，x=-1 或 x=-5。"},
    # 二次函数
    {"kp": "二次函数", "qtype": "single", "stem": "抛物线 y=x²-4x+3 的顶点坐标是？",
     "options": {"A": "(2,-1)", "B": "(-2,-1)", "C": "(2,1)", "D": "(1,0)"}, "answer": "A", "difficulty": 4,
     "ability": "推理", "analysis": "顶点横坐标 x=-b/2a=2，y=4-8+3=-1。"},
    {"kp": "二次函数", "qtype": "fill", "stem": "抛物线 y=2x²+1 的对称轴是直线 ____。", "answer": "x=0",
     "difficulty": 2, "ability": "推理", "analysis": "b=0，对称轴为 y 轴即 x=0。"},
    # 圆
    {"kp": "圆", "qtype": "single", "stem": "半径为 5 的圆，其周长约为（π取3.14）？",
     "options": {"A": "31.4", "B": "15.7", "C": "78.5", "D": "10"}, "answer": "A", "difficulty": 2,
     "ability": "运算", "analysis": "C=2πr=2×3.14×5=31.4。"},
    {"kp": "圆", "qtype": "fill", "stem": "半径为 3 的圆面积为（π取3.14）____。", "answer": "28.26",
     "difficulty": 2, "ability": "运算", "analysis": "S=πr²=3.14×9=28.26。"},
    # 相似
    {"kp": "相似", "qtype": "single", "stem": "两个相似三角形的相似比为 2:3，则面积比为？",
     "options": {"A": "2:3", "B": "4:9", "C": "8:27", "D": "3:2"}, "answer": "B", "difficulty": 3,
     "ability": "推理", "analysis": "面积比等于相似比的平方 (2:3)²=4:9。"},
    # 锐角三角函数
    {"kp": "锐角三角函数", "qtype": "single", "stem": "sin30° 的值是？",
     "options": {"A": "1/2", "B": "√3/2", "C": "√2/2", "D": "1"}, "answer": "A", "difficulty": 1,
     "ability": "运算", "analysis": "特殊角 sin30°=1/2。"},
    {"kp": "锐角三角函数", "qtype": "fill", "stem": "在直角三角形中，∠A=60°，对边为 3，则斜边为 ____。",
     "answer": "2√3", "difficulty": 3, "ability": "运算", "analysis": "sin60°=3/斜边，斜边=3/(√3/2)=2√3。"},
    # 概率
    {"kp": "概率初步", "qtype": "single", "stem": "掷一枚均匀骰子，出现偶数点的概率是？",
     "options": {"A": "1/6", "B": "1/3", "C": "1/2", "D": "2/3"}, "answer": "C", "difficulty": 2,
     "ability": "应用", "analysis": "偶数 2,4,6 共 3 种，概率 3/6=1/2。"},
    {"kp": "概率初步", "qtype": "judge", "stem": "判断：必然事件的概率为 1。",
     "options": {"T": "正确", "F": "错误"}, "answer": "T", "difficulty": 1, "ability": "推理",
     "analysis": "必然事件一定发生，概率为 1。"},
    # 因式分解
    {"kp": "整式的乘法与因式分解", "qtype": "fill", "stem": "分解因式：x²-9 = ____。", "answer": "(x+3)(x-3)",
     "difficulty": 2, "ability": "运算", "analysis": "平方差公式 a²-b²=(a+b)(a-b)。"},
    {"kp": "整式的乘法与因式分解", "qtype": "single", "stem": "(a+b)² 展开等于？",
     "options": {"A": "a²+b²", "B": "a²+2ab+b²", "C": "a²-2ab+b²", "D": "a²+ab+b²"}, "answer": "B",
     "difficulty": 1, "ability": "运算", "analysis": "完全平方公式。"},
    # 分式
    {"kp": "分式", "qtype": "fill", "stem": "当 x = ____ 时，分式 1/(x-2) 无意义。", "answer": "2",
     "difficulty": 2, "ability": "推理", "analysis": "分母为 0 时无意义，x-2=0，x=2。"},
    # 不等式
    {"kp": "不等式与不等式组", "qtype": "single", "stem": "不等式 2x > 6 的解集是？",
     "options": {"A": "x>3", "B": "x<3", "C": "x>6", "D": "x<6"}, "answer": "A", "difficulty": 1,
     "ability": "运算", "analysis": "两边除以 2，x>3。"},
    # 二次根式
    {"kp": "二次根式", "qtype": "fill", "stem": "化简：√48 = ____。", "answer": "4√3",
     "difficulty": 3, "ability": "运算", "analysis": "√48=√(16×3)=4√3。"},
]

STUDENT_NAMES = [
    "王浩然", "李思", "张梓涵", "刘雨桐", "陈奕辰", "杨子墨", "黄诗琪", "赵晨曦",
    "周梦瑶", "吴俊杰", "徐若曦", "孙浩宇", "胡欣怡", "朱铭轩", "高雅静", "林子轩",
    "何思源", "郭佳怡", "马天宇", "罗梓萱",
]


def run_seed():
    Base.metadata.create_all(bind=engine)
    db: Session = SessionLocal()
    try:
        if db.query(models.User).count() > 0:
            print("[seed] data already present, skipping.")
            return

        teacher = models.User(
            username="teacher", name="张老师", role="teacher",
            password_hash=auth.hash_password("teacher123"),
        )
        admin = models.User(
            username="admin", name="管理员", role="admin",
            password_hash=auth.hash_password("admin123"),
        )
        db.add_all([teacher, admin])
        db.commit()
        db.refresh(teacher)

        # knowledge points
        kp_map = {}
        for name, grade in KNOWLEDGE:
            kp = models.KnowledgePoint(name=name, curriculum="domestic", subject="math", grade=grade)
            db.add(kp)
            db.flush()
            kp_map[name] = kp.id
        db.commit()

        # questions
        for item in QUESTIONS:
            kp_id = kp_map.get(item["kp"])
            score = {"single": 4, "multiple": 5, "judge": 3, "fill": 4, "solve": 10}.get(item["qtype"], 5)
            q = models.Question(
                stem=item["stem"], curriculum="domestic", subject="math",
                qtype=item["qtype"], options=item.get("options"),
                answer=item["answer"], analysis=item.get("analysis", ""),
                difficulty=item["difficulty"], score=score, knowledge_id=kp_id,
                ability=item.get("ability", "运算"), source="校本库", status="published",
            )
            db.add(q)
        db.commit()

        # class + students
        klass = models.SchoolClass(name="初三 (2) 班", grade="九年级", teacher_id=teacher.id)
        db.add(klass)
        db.flush()
        tiers = ["A", "B", "C"]
        for i, nm in enumerate(STUDENT_NAMES):
            db.add(models.Student(
                name=nm, student_no=f"2026{i+1:03d}", tier=tiers[i % 3], class_id=klass.id,
            ))
        klass2 = models.SchoolClass(name="初三 (5) 班", grade="九年级", teacher_id=teacher.id)
        db.add(klass2)
        db.commit()

        print(f"[seed] done. teacher/teacher123, admin/admin123. "
              f"{len(QUESTIONS)} questions, {len(KNOWLEDGE)} knowledge points.")
    finally:
        db.close()


if __name__ == "__main__":
    run_seed()
