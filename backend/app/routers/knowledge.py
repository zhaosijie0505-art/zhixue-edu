from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from .. import models, schemas, auth, llm

router = APIRouter(prefix="/api/knowledge", tags=["knowledge"])


@router.get("/points", response_model=list[schemas.KnowledgePointOut])
def list_points(
    curriculum: str | None = None,
    subject: str | None = None,
    db: Session = Depends(get_db),
    _: models.User = Depends(auth.get_current_user),
):
    q = db.query(models.KnowledgePoint)
    if curriculum:
        q = q.filter(models.KnowledgePoint.curriculum == curriculum)
    if subject:
        q = q.filter(models.KnowledgePoint.subject == subject)
    return q.order_by(models.KnowledgePoint.id).all()


@router.post("/points/generate", response_model=schemas.KnowledgeGenOut)
def generate_points(
    body: schemas.KnowledgeGenIn,
    db: Session = Depends(get_db),
    _: models.User = Depends(auth.get_current_user),
):
    """按官方考纲用 AI 生成该课程体系×学科的知识点体系并入库。"""
    base = db.query(models.KnowledgePoint).filter(
        models.KnowledgePoint.curriculum == body.curriculum,
        models.KnowledgePoint.subject == body.subject,
    )
    existing = base.count()
    if existing and not body.replace:
        return schemas.KnowledgeGenOut(
            created=0, existing=existing, source="skip",
            message=f"已有 {existing} 个知识点，未重复生成（如需重建请用 replace）。",
        )

    points, source = llm.generate_knowledge_points(body.curriculum, body.subject)
    if not points:
        raise HTTPException(400, "未能生成知识点，请检查 LLM 配置或稍后重试。")

    if existing and body.replace:
        base.delete(synchronize_session=False)

    for p in points:
        db.add(models.KnowledgePoint(
            name=p["name"], curriculum=body.curriculum, subject=body.subject,
            grade=p.get("group", ""),
        ))
    db.commit()
    return schemas.KnowledgeGenOut(
        created=len(points), existing=existing, source=source,
        message=f"已生成 {len(points)} 个知识点。",
    )
