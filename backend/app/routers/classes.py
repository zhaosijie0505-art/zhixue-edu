from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from .. import models, schemas, auth

router = APIRouter(prefix="/api/classes", tags=["classes"])


@router.get("", response_model=list[schemas.ClassOut])
def list_classes(db: Session = Depends(get_db), current: models.User = Depends(auth.get_current_user)):
    rows = db.query(models.SchoolClass).order_by(models.SchoolClass.id).all()
    out = []
    for c in rows:
        item = schemas.ClassOut.model_validate(c)
        item.student_count = db.query(models.Student).filter(models.Student.class_id == c.id).count()
        out.append(item)
    return out


@router.get("/{cid}/students", response_model=list[schemas.StudentOut])
def list_students(cid: int, db: Session = Depends(get_db), _: models.User = Depends(auth.get_current_user)):
    if not db.get(models.SchoolClass, cid):
        raise HTTPException(404, "班级不存在")
    return db.query(models.Student).filter(models.Student.class_id == cid).order_by(models.Student.id).all()
