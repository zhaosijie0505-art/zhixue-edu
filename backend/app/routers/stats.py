from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from ..database import get_db
from .. import models, auth

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("/overview")
def overview(db: Session = Depends(get_db), current: models.User = Depends(auth.get_current_user)):
    classes = db.query(models.SchoolClass).count()
    students = db.query(models.Student).count()
    questions = db.query(models.Question).count()
    papers = db.query(models.Paper).filter(models.Paper.owner_id == current.id).count()
    assignments = db.query(models.Assignment).count()
    docs = db.query(models.KnowledgeDoc).count()

    # questions by difficulty
    diff_rows = (
        db.query(models.Question.difficulty, func.count(models.Question.id))
        .group_by(models.Question.difficulty)
        .all()
    )
    by_difficulty = {str(d): c for d, c in diff_rows}

    # questions by knowledge point (top)
    kp_rows = (
        db.query(models.KnowledgePoint.name, func.count(models.Question.id))
        .join(models.Question, models.Question.knowledge_id == models.KnowledgePoint.id)
        .group_by(models.KnowledgePoint.name)
        .order_by(func.count(models.Question.id).desc())
        .limit(8)
        .all()
    )
    by_knowledge = [{"name": n, "count": c} for n, c in kp_rows]

    return {
        "classes": classes,
        "students": students,
        "questions": questions,
        "papers": papers,
        "assignments": assignments,
        "docs": docs,
        "by_difficulty": by_difficulty,
        "by_knowledge": by_knowledge,
    }
