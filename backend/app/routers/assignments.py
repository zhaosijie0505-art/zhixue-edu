from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from .. import models, schemas, auth

router = APIRouter(prefix="/api/assignments", tags=["assignments"])


@router.get("", response_model=list[schemas.AssignmentOut])
def list_assignments(db: Session = Depends(get_db), _: models.User = Depends(auth.get_current_user)):
    rows = db.query(models.Assignment).order_by(models.Assignment.id.desc()).all()
    out = []
    for a in rows:
        item = schemas.AssignmentOut.model_validate(a)
        cls = db.get(models.SchoolClass, a.class_id)
        item.class_name = cls.name if cls else ""
        out.append(item)
    return out


@router.post("", response_model=schemas.AssignmentOut)
def create_assignment(
    payload: schemas.AssignmentIn,
    db: Session = Depends(get_db),
    _: models.User = Depends(auth.get_current_user),
):
    if not db.get(models.Paper, payload.paper_id):
        raise HTTPException(400, "试卷不存在")
    if not db.get(models.SchoolClass, payload.class_id):
        raise HTTPException(400, "班级不存在")
    obj = models.Assignment(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    item = schemas.AssignmentOut.model_validate(obj)
    cls = db.get(models.SchoolClass, obj.class_id)
    item.class_name = cls.name if cls else ""
    return item
