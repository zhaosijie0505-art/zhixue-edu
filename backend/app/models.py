from datetime import datetime
from sqlalchemy import (
    String, Integer, Float, Text, ForeignKey, DateTime, JSON, Boolean, func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(64))
    role: Mapped[str] = mapped_column(String(16), default="teacher")  # teacher|student|admin
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class SchoolClass(Base):
    __tablename__ = "classes"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(64))
    grade: Mapped[str] = mapped_column(String(32), default="")
    teacher_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    students: Mapped[list["Student"]] = relationship(back_populates="school_class")


class Student(Base):
    __tablename__ = "students"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(64))
    student_no: Mapped[str] = mapped_column(String(32), default="")
    tier: Mapped[str] = mapped_column(String(8), default="B")  # A|B|C layered grouping
    class_id: Mapped[int] = mapped_column(ForeignKey("classes.id"))
    school_class: Mapped["SchoolClass"] = relationship(back_populates="students")


class KnowledgePoint(Base):
    __tablename__ = "knowledge_points"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(128))
    curriculum: Mapped[str] = mapped_column(String(32), default="domestic", index=True)  # domestic|alevel|ib|vce
    subject: Mapped[str] = mapped_column(String(32), default="math", index=True)  # math|physics|chemistry|biology
    grade: Mapped[str] = mapped_column(String(32), default="")
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("knowledge_points.id"), nullable=True)


class Question(Base):
    __tablename__ = "questions"
    id: Mapped[int] = mapped_column(primary_key=True)
    stem: Mapped[str] = mapped_column(Text)
    curriculum: Mapped[str] = mapped_column(String(32), default="domestic", index=True)  # domestic|alevel|ib|vce
    subject: Mapped[str] = mapped_column(String(32), default="math", index=True)  # math|physics|chemistry|biology
    qtype: Mapped[str] = mapped_column(String(16), default="single")  # single|multiple|judge|fill|solve
    options: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # {"A": "...", ...}
    answer: Mapped[str] = mapped_column(Text, default="")
    analysis: Mapped[str] = mapped_column(Text, default="")
    difficulty: Mapped[int] = mapped_column(Integer, default=3)  # 1..5
    score: Mapped[float] = mapped_column(Float, default=5)
    knowledge_id: Mapped[int | None] = mapped_column(ForeignKey("knowledge_points.id"), nullable=True)
    ability: Mapped[str] = mapped_column(String(32), default="运算")  # 运算|推理|建模|应用（文科/英语能力词较长）
    source: Mapped[str] = mapped_column(String(64), default="校本库")
    status: Mapped[str] = mapped_column(String(16), default="published")  # published|pending
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Paper(Base):
    __tablename__ = "papers"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(128))
    curriculum: Mapped[str] = mapped_column(String(32), default="domestic", index=True)  # domestic|alevel|ib|vce|...
    subject: Mapped[str] = mapped_column(String(32), default="math", index=True)
    total_score: Mapped[float] = mapped_column(Float, default=0)
    duration: Mapped[int] = mapped_column(Integer, default=45)  # minutes
    question_ids: Mapped[list] = mapped_column(JSON, default=list)
    config: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Assignment(Base):
    __tablename__ = "assignments"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(128))
    paper_id: Mapped[int] = mapped_column(ForeignKey("papers.id"))
    class_id: Mapped[int] = mapped_column(ForeignKey("classes.id"))
    due_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="open")  # open|closed
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Submission(Base):
    __tablename__ = "submissions"
    id: Mapped[int] = mapped_column(primary_key=True)
    paper_id: Mapped[int] = mapped_column(ForeignKey("papers.id"))
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))  # 作答人
    answers: Mapped[dict] = mapped_column(JSON, default=dict)      # {question_id: 作答}
    detail: Mapped[list] = mapped_column(JSON, default=list)        # 每题批改结果
    score: Mapped[float] = mapped_column(Float, default=0)          # 客观题得分
    total: Mapped[float] = mapped_column(Float, default=0)          # 客观题满分
    correct_count: Mapped[int] = mapped_column(Integer, default=0)
    obj_count: Mapped[int] = mapped_column(Integer, default=0)      # 客观题数
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class GenJob(Base):
    __tablename__ = "gen_jobs"
    id: Mapped[int] = mapped_column(primary_key=True)
    curriculum: Mapped[str] = mapped_column(String(32), default="domestic")
    subject: Mapped[str] = mapped_column(String(32), default="math")
    grade: Mapped[str] = mapped_column(String(32), default="")  # 空=整科；否则某册
    target_per_kp: Mapped[int] = mapped_column(Integer, default=5)
    difficulty_min: Mapped[int] = mapped_column(Integer, default=2)
    difficulty_max: Mapped[int] = mapped_column(Integer, default=5)
    qtypes: Mapped[list] = mapped_column(JSON, default=list)
    total_kps: Mapped[int] = mapped_column(Integer, default=0)
    done_kps: Mapped[int] = mapped_column(Integer, default=0)
    created_count: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(16), default="running")  # running|done|failed|cancelled|interrupted
    current_kp: Mapped[str] = mapped_column(String(128), default="")
    error: Mapped[str] = mapped_column(Text, default="")
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class KnowledgeDoc(Base):
    __tablename__ = "knowledge_docs"
    id: Mapped[int] = mapped_column(primary_key=True)
    filename: Mapped[str] = mapped_column(String(255))
    object_key: Mapped[str] = mapped_column(String(255))
    size: Mapped[int] = mapped_column(Integer, default=0)
    content_type: Mapped[str] = mapped_column(String(128), default="")
    doc_type: Mapped[str] = mapped_column(String(32), default="teaching")  # teaching | questions
    curriculum: Mapped[str] = mapped_column(String(32), default="domestic", index=True)  # domestic|alevel|ib|vce
    subject: Mapped[str] = mapped_column(String(32), default="math", index=True)  # math|physics|chemistry|biology
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
