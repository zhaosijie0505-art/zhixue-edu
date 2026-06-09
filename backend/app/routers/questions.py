import threading
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db, SessionLocal
from .. import models, schemas, auth, llm

router = APIRouter(prefix="/api/questions", tags=["questions"])

SCORE_BY_QTYPE = {"single": 4, "multiple": 5, "judge": 3, "fill": 4, "solve": 10}

# 已请求取消的批量任务 id
_cancelled: set[int] = set()


def _insert_q(db: Session, q: dict, kp: models.KnowledgePoint, job: models.GenJob) -> bool:
    stem = (q.get("stem") or "").strip()
    if not stem:
        return False
    qtype = q.get("qtype", "solve")
    db.add(models.Question(
        stem=stem, curriculum=job.curriculum, subject=job.subject, qtype=qtype,
        options=q.get("options"), answer=q.get("answer", ""), analysis=q.get("analysis", ""),
        difficulty=max(1, min(5, int(q.get("difficulty", 3)))),
        score=SCORE_BY_QTYPE.get(qtype, 5), knowledge_id=kp.id,
        ability=q.get("ability", "运算"), source="AI 生成", status="published",
    ))
    return True


def _run_batch(job_id: int):
    """后台逐知识点出题：每个知识点补到 target 题量（只补缺），跳过 LLM 失败的批次。"""
    db = SessionLocal()
    try:
        job = db.get(models.GenJob, job_id)
        if not job:
            return
        job.status = "running"  # 续跑时把 interrupted 拉回 running
        db.commit()
        kq = db.query(models.KnowledgePoint).filter(
            models.KnowledgePoint.curriculum == job.curriculum,
            models.KnowledgePoint.subject == job.subject,
        )
        if job.grade:
            kq = kq.filter(models.KnowledgePoint.grade == job.grade)
        kps = kq.order_by(models.KnowledgePoint.id).all()

        for i, kp in enumerate(kps):
            if job_id in _cancelled:
                job.status = "cancelled"
                db.commit()
                break
            job.current_kp = kp.name
            db.commit()
            existing = db.query(models.Question).filter(
                models.Question.curriculum == job.curriculum,
                models.Question.subject == job.subject,
                models.Question.knowledge_id == kp.id,
            ).count()
            need = max(0, job.target_per_kp - existing)
            if need > 0:
                qs, src = [], "fallback"
                for _ in range(2):  # 失败自动重试一次
                    qs, src = llm.generate_questions(
                        job.subject, kp.name, need, job.difficulty_min, job.difficulty_max, job.qtypes,
                        curriculum=job.curriculum,
                    )
                    if src == "llm" and qs:
                        break
                if src == "llm":  # 只入真题，仍失败则跳过该知识点（不塞占位）
                    for q in qs:
                        if _insert_q(db, q, kp, job):
                            job.created_count += 1
            job.done_kps = i + 1  # 位置式进度，续跑可重算、不会超界
            db.commit()

        if job.status == "running":
            job.status = "done"
            db.commit()
    except Exception as e:
        try:
            job = db.get(models.GenJob, job_id)
            if job:
                job.status = "failed"
                job.error = str(e)[:500]
                db.commit()
        except Exception:
            pass
    finally:
        _cancelled.discard(job_id)
        db.close()


def resume_jobs():
    """启动时续跑被重启打断的批量任务（running/interrupted）。"""
    db = SessionLocal()
    try:
        jobs = db.query(models.GenJob).filter(
            models.GenJob.status.in_(["running", "interrupted"])
        ).all()
        for j in jobs:
            threading.Thread(target=_run_batch, args=(j.id,), daemon=True).start()
        return len(jobs)
    finally:
        db.close()


@router.get("", response_model=list[schemas.QuestionOut])
def list_questions(
    curriculum: str | None = None,
    subject: str | None = None,
    knowledge_id: int | None = None,
    qtype: str | None = None,
    difficulty: int | None = None,
    status: str | None = None,
    q: str | None = None,
    limit: int = 100,
    db: Session = Depends(get_db),
    _: models.User = Depends(auth.get_current_user),
):
    query = db.query(models.Question)
    if curriculum:
        query = query.filter(models.Question.curriculum == curriculum)
    if subject:
        query = query.filter(models.Question.subject == subject)
    if knowledge_id:
        query = query.filter(models.Question.knowledge_id == knowledge_id)
    if qtype:
        query = query.filter(models.Question.qtype == qtype)
    if difficulty:
        query = query.filter(models.Question.difficulty == difficulty)
    if status:
        query = query.filter(models.Question.status == status)
    if q:
        query = query.filter(models.Question.stem.ilike(f"%{q}%"))
    return query.order_by(models.Question.id.desc()).limit(limit).all()


@router.post("/classify", response_model=schemas.ClassifyOut)
def classify_questions(
    body: schemas.ClassifyIn,
    db: Session = Depends(get_db),
    _: models.User = Depends(auth.get_current_user),
):
    """用 AI 把题目自动归类到知识点。默认只处理无知识点的孤儿题。"""
    kps = db.query(models.KnowledgePoint).filter(
        models.KnowledgePoint.curriculum == body.curriculum,
        models.KnowledgePoint.subject == body.subject,
    ).all()
    if not kps:
        raise HTTPException(400, "该课程体系×学科还没有知识点，请先「AI 生成知识点」。")

    qq = db.query(models.Question).filter(
        models.Question.curriculum == body.curriculum,
        models.Question.subject == body.subject,
    )
    if not body.reclassify_all:
        qq = qq.filter(models.Question.knowledge_id.is_(None))
    questions = qq.all()
    if not questions:
        return schemas.ClassifyOut(updated=0, total=0, message="没有需要归类的题目。")

    mapping = llm.classify_questions(
        body.subject,
        [(x.id, x.stem) for x in questions],
        [(k.id, k.name) for k in kps],
    )
    n = 0
    for x in questions:
        if x.id in mapping:
            x.knowledge_id = mapping[x.id]
            n += 1
    db.commit()
    return schemas.ClassifyOut(
        updated=n, total=len(questions),
        message=f"已归类 {n}/{len(questions)} 道题到知识点。",
    )


@router.post("/generate", response_model=schemas.GenerateOut)
def generate_questions(
    payload: schemas.GenerateIn,
    db: Session = Depends(get_db),
    _: models.User = Depends(auth.get_current_user),
):
    """按知识点用 LLM 生成题目并入库（归属当前 体系+学科）。未选知识点则按学科整体生成。"""
    # 解析知识点：选了就用选中的，否则取该 scope 下全部
    kq = db.query(models.KnowledgePoint).filter(
        models.KnowledgePoint.curriculum == payload.curriculum,
        models.KnowledgePoint.subject == payload.subject,
    )
    if payload.knowledge_ids:
        kq = kq.filter(models.KnowledgePoint.id.in_(payload.knowledge_ids))
    kps = kq.all()
    if not kps:
        raise HTTPException(400, "没有可用知识点，请先在该学科下选择或导入知识点。")

    created = 0
    source = "fallback"
    for kp in kps:
        qs, src = llm.generate_questions(
            payload.subject, kp.name, payload.count,
            payload.difficulty_min, payload.difficulty_max, payload.qtypes,
            curriculum=payload.curriculum,
        )
        if src == "llm":
            source = "llm"
        for q in qs:
            stem = (q.get("stem") or "").strip()
            if not stem:
                continue
            qtype = q.get("qtype", "solve")
            db.add(models.Question(
                stem=stem,
                curriculum=payload.curriculum,
                subject=payload.subject,
                qtype=qtype,
                options=q.get("options"),
                answer=q.get("answer", ""),
                analysis=q.get("analysis", ""),
                difficulty=max(1, min(5, int(q.get("difficulty", 3)))),
                score=SCORE_BY_QTYPE.get(qtype, 5),
                knowledge_id=kp.id,
                ability=q.get("ability", "运算"),
                source="AI 生成",
                status="published",
            ))
            created += 1
    db.commit()

    suffix = "（演示模式：未配置 LLM，生成的是占位示例）" if source == "fallback" else ""
    return schemas.GenerateOut(
        created=created, source=source,
        message=f"已为 {len(kps)} 个知识点生成并入库 {created} 道题{suffix}",
    )


@router.post("/generate-batch", response_model=schemas.GenJobOut)
def generate_batch(
    payload: schemas.BatchGenIn,
    db: Session = Depends(get_db),
    current: models.User = Depends(auth.get_current_user),
):
    """启动后台批量出题任务：对所选体系/学科（可限定某册）的每个知识点补到目标题量。"""
    kq = db.query(models.KnowledgePoint).filter(
        models.KnowledgePoint.curriculum == payload.curriculum,
        models.KnowledgePoint.subject == payload.subject,
    )
    if payload.grade:
        kq = kq.filter(models.KnowledgePoint.grade == payload.grade)
    total = kq.count()
    if total == 0:
        raise HTTPException(400, "该范围没有知识点。")

    job = models.GenJob(
        curriculum=payload.curriculum, subject=payload.subject, grade=payload.grade or "",
        target_per_kp=payload.count, difficulty_min=payload.difficulty_min,
        difficulty_max=payload.difficulty_max, qtypes=payload.qtypes,
        total_kps=total, status="running", owner_id=current.id,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    threading.Thread(target=_run_batch, args=(job.id,), daemon=True).start()
    return job


@router.get("/gen-jobs/latest", response_model=schemas.GenJobOut | None)
def latest_job(
    curriculum: str, subject: str,
    db: Session = Depends(get_db), _: models.User = Depends(auth.get_current_user),
):
    return (
        db.query(models.GenJob)
        .filter(models.GenJob.curriculum == curriculum, models.GenJob.subject == subject)
        .order_by(models.GenJob.id.desc())
        .first()
    )


@router.get("/gen-jobs/{job_id}", response_model=schemas.GenJobOut)
def get_job(job_id: int, db: Session = Depends(get_db), _: models.User = Depends(auth.get_current_user)):
    job = db.get(models.GenJob, job_id)
    if not job:
        raise HTTPException(404, "任务不存在")
    return job


@router.post("/gen-jobs/{job_id}/cancel", response_model=schemas.GenJobOut)
def cancel_job(job_id: int, db: Session = Depends(get_db), _: models.User = Depends(auth.get_current_user)):
    job = db.get(models.GenJob, job_id)
    if not job:
        raise HTTPException(404, "任务不存在")
    if job.status == "running":
        _cancelled.add(job_id)
    return job


@router.get("/{qid}", response_model=schemas.QuestionOut)
def get_question(qid: int, db: Session = Depends(get_db), _: models.User = Depends(auth.get_current_user)):
    obj = db.get(models.Question, qid)
    if not obj:
        raise HTTPException(404, "题目不存在")
    return obj


@router.post("", response_model=schemas.QuestionOut)
def create_question(
    payload: schemas.QuestionIn,
    db: Session = Depends(get_db),
    _: models.User = Depends(auth.get_current_user),
):
    obj = models.Question(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.put("/{qid}", response_model=schemas.QuestionOut)
def update_question(
    qid: int,
    payload: schemas.QuestionIn,
    db: Session = Depends(get_db),
    _: models.User = Depends(auth.get_current_user),
):
    obj = db.get(models.Question, qid)
    if not obj:
        raise HTTPException(404, "题目不存在")
    for k, v in payload.model_dump().items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    return obj


@router.delete("/{qid}")
def delete_question(qid: int, db: Session = Depends(get_db), _: models.User = Depends(auth.get_current_user)):
    obj = db.get(models.Question, qid)
    if not obj:
        raise HTTPException(404, "题目不存在")
    db.delete(obj)
    db.commit()
    return {"ok": True}
