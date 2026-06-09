from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from .. import models, schemas, auth

router = APIRouter(prefix="/api/submissions", tags=["submissions"])

OBJECTIVE = {"single", "multiple", "judge", "fill"}


def _norm(s: str) -> str:
    return (s or "").strip().upper().replace(" ", "").replace("　", "")


def _grade_one(q: models.Question, your: str):
    """返回 (是否客观题, 是否答对 / None)。"""
    if q.qtype in ("single", "judge"):
        return True, _norm(your) == _norm(q.answer)
    if q.qtype == "multiple":
        a = "".join(sorted(_norm(your)))
        b = "".join(sorted(_norm(q.answer)))
        return True, bool(a) and a == b
    if q.qtype == "fill":
        return True, _norm(your) == _norm(q.answer)
    return False, None  # 解答题等主观题不自动判分


@router.post("", response_model=schemas.SubmissionOut)
def submit(
    payload: schemas.SubmitIn,
    db: Session = Depends(get_db),
    current: models.User = Depends(auth.get_current_user),
):
    paper = db.get(models.Paper, payload.paper_id)
    if not paper:
        raise HTTPException(404, "试卷不存在")
    qids = paper.question_ids or []
    qs = {q.id: q for q in db.query(models.Question).filter(models.Question.id.in_(qids)).all()}

    detail, score, total, correct, obj_count = [], 0.0, 0.0, 0, 0
    for qid in qids:
        q = qs.get(qid)
        if not q:
            continue
        your = payload.answers.get(str(qid), "")
        is_obj, ok = _grade_one(q, your)
        if is_obj:
            obj_count += 1
            total += q.score
            if ok:
                score += q.score
                correct += 1
        detail.append({
            "question_id": qid, "qtype": q.qtype, "your": your,
            "correct": q.answer, "ok": ok, "max": q.score,
            "objective": is_obj,
        })

    sub = models.Submission(
        paper_id=paper.id, owner_id=current.id, answers=payload.answers,
        detail=detail, score=score, total=total, correct_count=correct, obj_count=obj_count,
    )
    db.add(sub)
    db.commit()
    db.refresh(sub)
    return sub


@router.get("", response_model=list[schemas.SubmissionOut])
def my_submissions(db: Session = Depends(get_db), current: models.User = Depends(auth.get_current_user)):
    return (
        db.query(models.Submission)
        .filter(models.Submission.owner_id == current.id)
        .order_by(models.Submission.id.desc())
        .all()
    )


@router.get("/wrong", response_model=list[schemas.WrongQuestionOut])
def wrong_book(db: Session = Depends(get_db), current: models.User = Depends(auth.get_current_user)):
    """错题本：汇总我做错的客观题，按题目去重（保留最近一次）。"""
    subs = (
        db.query(models.Submission)
        .filter(models.Submission.owner_id == current.id)
        .order_by(models.Submission.id.desc())
        .all()
    )
    seen, out = set(), []
    for sub in subs:  # 已按时间倒序，先遇到的是最近的
        for item in sub.detail or []:
            if item.get("ok") is False and item["question_id"] not in seen:
                seen.add(item["question_id"])
                q = db.get(models.Question, item["question_id"])
                if q:
                    out.append({
                        "question": q, "your_answer": item.get("your", ""),
                        "paper_id": sub.paper_id, "submission_id": sub.id,
                        "answered_at": sub.created_at,
                    })
    return out


@router.get("/{sid}", response_model=schemas.SubmissionOut)
def get_submission(sid: int, db: Session = Depends(get_db), current: models.User = Depends(auth.get_current_user)):
    sub = db.get(models.Submission, sid)
    if not sub or sub.owner_id != current.id:
        raise HTTPException(404, "记录不存在")
    return sub
