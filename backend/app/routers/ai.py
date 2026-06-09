import json as _json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from ..database import get_db
from .. import models, schemas, auth, llm

router = APIRouter(prefix="/api/ai", tags=["ai"])


def _sse(obj: dict) -> str:
    return f"data: {_json.dumps(obj, ensure_ascii=False)}\n\n"


@router.post("/chat")
def chat(
    payload: schemas.ChatIn,
    db: Session = Depends(get_db),
    _: models.User = Depends(auth.get_current_user),
):
    """讲解对话（SSE 流式）：按题目所属体系+学科选用老师人设；
    事件帧：{type:delta,text} 逐 token；{type:done} 结束；{type:error,message} 出错。"""
    q = db.get(models.Question, payload.question_id)
    if not q:
        raise HTTPException(404, "题目不存在")
    history = [{"role": m.role, "content": m.content} for m in payload.history]

    def gen():
        try:
            for delta in llm.chat_stream(q.curriculum, q.subject, q, payload.mode, history):
                yield _sse({"type": "delta", "text": delta})
            yield _sse({"type": "done"})
        except Exception as e:
            print(f"[ai] chat error: {e}")
            yield _sse({"type": "error", "message": "讲解服务暂时不可用，请稍后重试。"})

    return StreamingResponse(
        gen(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/explain", response_model=schemas.ExplainOut)
def explain(
    payload: schemas.ExplainIn,
    db: Session = Depends(get_db),
    _: models.User = Depends(auth.get_current_user),
):
    q = db.get(models.Question, payload.question_id)
    if not q:
        raise HTTPException(404, "题目不存在")
    text, source = llm.explain(q, payload.mode, payload.student_answer)
    return schemas.ExplainOut(explanation=text, source=source)
