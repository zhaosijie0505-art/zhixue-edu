import uuid
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from .. import models, schemas, auth, storage, llm

router = APIRouter(prefix="/api/docs", tags=["docs"])


@router.get("", response_model=list[schemas.DocOut])
def list_docs(
    doc_type: str | None = None,
    curriculum: str | None = None,
    subject: str | None = None,
    db: Session = Depends(get_db),
    _: models.User = Depends(auth.get_current_user),
):
    q = db.query(models.KnowledgeDoc)
    if doc_type:
        q = q.filter(models.KnowledgeDoc.doc_type == doc_type)
    if curriculum:
        q = q.filter(models.KnowledgeDoc.curriculum == curriculum)
    if subject:
        q = q.filter(models.KnowledgeDoc.subject == subject)
    rows = q.order_by(models.KnowledgeDoc.id.desc()).all()
    out = []
    for d in rows:
        item = schemas.DocOut.model_validate(d)
        item.url = storage.public_url(d.object_key)
        out.append(item)
    return out


@router.post("/upload", response_model=schemas.DocOut)
def upload(
    file: UploadFile = File(...),
    doc_type: str = Form("teaching"),
    curriculum: str = Form("domestic"),
    subject: str = Form("math"),
    db: Session = Depends(get_db),
    current: models.User = Depends(auth.get_current_user),
):
    data = file.file.read()
    if not data:
        raise HTTPException(400, "文件为空")
    key = f"{current.id}/{uuid.uuid4().hex}_{file.filename}"
    storage.ensure_bucket()
    storage.put_object(key, data, file.content_type or "application/octet-stream")
    doc = models.KnowledgeDoc(
        filename=file.filename,
        object_key=key,
        size=len(data),
        content_type=file.content_type or "",
        doc_type=doc_type if doc_type in ("teaching", "questions") else "teaching",
        curriculum=curriculum,
        subject=subject,
        owner_id=current.id,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    item = schemas.DocOut.model_validate(doc)
    item.url = storage.public_url(key)
    return item


@router.post("/{doc_id}/parse", response_model=schemas.ParseOut)
def parse_doc(
    doc_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(auth.get_current_user),
):
    doc = db.get(models.KnowledgeDoc, doc_id)
    if not doc:
        raise HTTPException(404, "文档不存在")

    try:
        file_bytes = storage.get_object_bytes(doc.object_key)
    except Exception as e:
        raise HTTPException(500, f"读取文件失败：{e}")

    try:
        questions, source = llm.parse_questions(file_bytes, doc.content_type, doc.filename)
    except ValueError as e:
        raise HTTPException(400, str(e))

    added = []
    for q in questions:
        if not q.get("stem"):
            continue
        obj = models.Question(
            stem=q.get("stem", ""),
            curriculum=doc.curriculum,
            subject=doc.subject,
            qtype=q.get("qtype", "solve"),
            options=q.get("options"),
            answer=q.get("answer", ""),
            analysis=q.get("analysis", ""),
            difficulty=max(1, min(5, int(q.get("difficulty", 3)))),
            score=5.0,
            ability=q.get("ability", "运算"),
            source=doc.filename,
            status="published",
        )
        db.add(obj)
        added.append(obj)
    db.commit()
    count = len(added)

    # 自动归类到知识点（若该课程体系×学科已有知识点）——真题直接进对应知识点桶
    classified = 0
    try:
        kps = db.query(models.KnowledgePoint).filter(
            models.KnowledgePoint.curriculum == doc.curriculum,
            models.KnowledgePoint.subject == doc.subject,
        ).all()
        if kps and added:
            mapping = llm.classify_questions(
                doc.subject,
                [(o.id, o.stem) for o in added],
                [(k.id, k.name) for k in kps],
            )
            for o in added:
                if o.id in mapping:
                    o.knowledge_id = mapping[o.id]
                    classified += 1
            db.commit()
    except Exception as e:
        print(f"[parse] auto-classify skipped: {e}")

    suffix = "（演示模式）" if source == "fallback" else ""
    extra = f"，自动归类 {classified} 道到知识点" if classified else ""
    return schemas.ParseOut(count=count, message=f"已导入 {count} 道题目{extra}{suffix}")
