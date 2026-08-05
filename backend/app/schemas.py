from datetime import datetime
from pydantic import BaseModel


# ---- Auth ----
class LoginIn(BaseModel):
    username: str
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: "UserOut"


class UserOut(BaseModel):
    id: int
    username: str
    name: str
    role: str

    class Config:
        from_attributes = True


# ---- Knowledge ----
class KnowledgePointOut(BaseModel):
    id: int
    name: str
    curriculum: str
    subject: str
    grade: str
    parent_id: int | None

    class Config:
        from_attributes = True


class KnowledgeGenIn(BaseModel):
    curriculum: str = "vce"
    subject: str = "math"
    replace: bool = False  # True=清空该课程该科目原有知识点后重建


class KnowledgeGenOut(BaseModel):
    created: int
    existing: int
    source: str  # "llm" | "fallback"
    message: str


class ClassifyIn(BaseModel):
    curriculum: str = "vce"
    subject: str = "math"
    reclassify_all: bool = False  # False=只归类无知识点的孤儿题；True=全部重新归类


class ClassifyOut(BaseModel):
    updated: int
    total: int
    message: str


# ---- Questions ----
class QuestionIn(BaseModel):
    stem: str
    curriculum: str = "domestic"
    subject: str = "math"
    qtype: str = "single"
    options: dict | None = None
    answer: str = ""
    analysis: str = ""
    difficulty: int = 3
    score: float = 5
    knowledge_id: int | None = None
    ability: str = "运算"
    source: str = "校本库"
    status: str = "published"


class QuestionOut(QuestionIn):
    id: int

    class Config:
        from_attributes = True


class GenerateIn(BaseModel):
    curriculum: str = "domestic"
    subject: str = "math"
    knowledge_ids: list[int] = []
    count: int = 5  # 每个知识点生成的题量
    difficulty_min: int = 1
    difficulty_max: int = 5
    qtypes: list[str] = ["single", "fill", "solve"]


class GenerateOut(BaseModel):
    created: int
    source: str  # "llm" | "fallback"
    message: str


class BatchGenIn(BaseModel):
    curriculum: str = "domestic"
    subject: str = "math"
    grade: str | None = None  # 空=整科；否则某册（必修一…）
    count: int = 5            # 每知识点目标题量（只补到这个数）
    difficulty_min: int = 2
    difficulty_max: int = 5
    qtypes: list[str] = ["single", "fill", "solve"]


class GenJobOut(BaseModel):
    id: int
    curriculum: str
    subject: str
    grade: str
    target_per_kp: int
    total_kps: int
    done_kps: int
    created_count: int
    status: str
    current_kp: str
    error: str
    created_at: datetime

    class Config:
        from_attributes = True


# ---- Papers ----
class PaperGenConfig(BaseModel):
    title: str = "自动组卷"
    curriculum: str = "domestic"
    subject: str = "math"
    knowledge_ids: list[int] = []
    difficulty_min: int = 1
    difficulty_max: int = 5
    qtypes: list[str] = ["single", "fill", "solve"]
    count: int = 10
    duration: int = 45


class PaperManualConfig(BaseModel):
    title: str = "自定义组卷"
    question_ids: list[int] = []  # 直接指定的题目，按题型+难度自动排版
    duration: int = 45


class PaperUpdate(BaseModel):
    title: str | None = None
    duration: int | None = None


class PaperOut(BaseModel):
    id: int
    title: str
    curriculum: str = "domestic"
    subject: str = "math"
    total_score: float
    duration: int
    question_ids: list
    config: dict | None
    created_at: datetime

    class Config:
        from_attributes = True


class PaperDetailOut(PaperOut):
    questions: list[QuestionOut] = []


# ---- Classes / Students ----
class StudentOut(BaseModel):
    id: int
    name: str
    student_no: str
    tier: str

    class Config:
        from_attributes = True


class ClassOut(BaseModel):
    id: int
    name: str
    grade: str
    student_count: int = 0

    class Config:
        from_attributes = True


# ---- Assignments ----
class AssignmentIn(BaseModel):
    title: str
    paper_id: int
    class_id: int
    due_at: datetime | None = None


class AssignmentOut(BaseModel):
    id: int
    title: str
    paper_id: int
    class_id: int
    class_name: str = ""
    due_at: datetime | None
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


# ---- Submissions / 答题批改 ----
class SubmitIn(BaseModel):
    paper_id: int
    answers: dict[str, str] = {}  # {"question_id": "作答"}


class SubmissionOut(BaseModel):
    id: int
    paper_id: int
    score: float
    total: float
    correct_count: int
    obj_count: int
    detail: list
    created_at: datetime

    class Config:
        from_attributes = True


class WrongQuestionOut(BaseModel):
    question: QuestionOut
    your_answer: str
    paper_id: int
    submission_id: int
    answered_at: datetime


# ---- AI ----
class ExplainIn(BaseModel):
    question_id: int
    mode: str = "step"  # step|socratic|simple
    student_answer: str | None = None


class ExplainOut(BaseModel):
    explanation: str
    source: str  # "llm" | "fallback"


class ChatMsg(BaseModel):
    role: str  # user | assistant
    content: str


class ChatIn(BaseModel):
    question_id: int
    mode: str = "step"
    history: list[ChatMsg] = []  # 不含开场讲解请求；[assistant首讲, user追问, ...]


# ---- Docs ----
class DocOut(BaseModel):
    id: int
    filename: str
    size: int
    content_type: str
    doc_type: str = "teaching"
    curriculum: str = "domestic"
    subject: str = "math"
    url: str = ""
    created_at: datetime

    class Config:
        from_attributes = True


class ParseOut(BaseModel):
    count: int
    message: str


TokenOut.model_rebuild()
