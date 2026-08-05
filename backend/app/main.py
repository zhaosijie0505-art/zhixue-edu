import time
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text, inspect

from .database import engine, Base
from .config import settings
from . import storage
from .seed import run_seed
from .routers import (
    auth_router, knowledge, questions, papers, classes, assignments, ai, docs, stats,
    submissions,
)


def wait_for_db(retries: int = 30, delay: float = 2.0):
    for i in range(retries):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return
        except Exception as e:
            print(f"[startup] waiting for db ({i+1}/{retries}): {e}")
            time.sleep(delay)
    raise RuntimeError("database not reachable")


def _run_migrations():
    insp = inspect(engine)

    def add_col(conn, table, col, ddl):
        if col not in [c["name"] for c in insp.get_columns(table)]:
            conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {ddl}"))

    with engine.connect() as conn:
        try:
            add_col(conn, "knowledge_docs", "doc_type",
                    "doc_type VARCHAR(32) DEFAULT 'teaching'")
            # 课程体系 + 学科 维度
            add_col(conn, "knowledge_points", "curriculum",
                    "curriculum VARCHAR(32) DEFAULT 'domestic'")
            add_col(conn, "questions", "curriculum",
                    "curriculum VARCHAR(32) DEFAULT 'domestic'")
            add_col(conn, "questions", "subject",
                    "subject VARCHAR(32) DEFAULT 'math'")
            add_col(conn, "knowledge_docs", "curriculum",
                    "curriculum VARCHAR(32) DEFAULT 'domestic'")
            add_col(conn, "knowledge_docs", "subject",
                    "subject VARCHAR(32) DEFAULT 'math'")
            # 试卷维度：按「课程体系 × 学科」区分
            add_col(conn, "papers", "curriculum",
                    "curriculum VARCHAR(32) DEFAULT 'domestic'")
            add_col(conn, "papers", "subject",
                    "subject VARCHAR(32) DEFAULT 'math'")
            # 回填历史试卷：优先取组卷 config 里的学科；手动卷从第一道题推断
            try:
                conn.execute(text(
                    "UPDATE papers SET curriculum = config->>'curriculum', subject = config->>'subject' "
                    "WHERE config IS NOT NULL AND config->>'subject' IS NOT NULL"
                ))
                conn.execute(text(
                    "UPDATE papers p SET curriculum = q.curriculum, subject = q.subject "
                    "FROM questions q "
                    "WHERE (p.config IS NULL OR p.config->>'subject' IS NULL) "
                    "AND jsonb_array_length(p.question_ids::jsonb) > 0 "
                    "AND q.id = (p.question_ids->>0)::int"
                ))
            except Exception:
                pass
            # 把历史中文学科名归一为 id
            conn.execute(text("UPDATE knowledge_points SET subject='math' WHERE subject='数学'"))
            conn.execute(text("UPDATE questions SET subject='math' WHERE subject='数学'"))
            # 重启会中断后台批量出题任务，标记为 interrupted
            try:
                conn.execute(text("UPDATE gen_jobs SET status='interrupted' WHERE status='running'"))
            except Exception:
                pass
            conn.commit()
        except Exception as e:
            print(f"[migration] {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    wait_for_db()
    Base.metadata.create_all(bind=engine)
    _run_migrations()
    try:
        storage.ensure_bucket()
    except Exception as e:
        print(f"[startup] minio not ready: {e}")
    try:
        run_seed()
    except Exception as e:
        print(f"[startup] seed error: {e}")
    try:
        from .routers.questions import resume_jobs
        n = resume_jobs()
        if n:
            print(f"[startup] resumed {n} batch job(s)")
    except Exception as e:
        print(f"[startup] resume jobs error: {e}")
    yield


app = FastAPI(title="智学全科教学辅助系统 API", version="2.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in (auth_router, knowledge, questions, papers, classes, assignments, ai, docs, stats, submissions):
    app.include_router(r.router)


@app.get("/api/health")
def health():
    return {"status": "ok", "llm": settings.llm_provider}
