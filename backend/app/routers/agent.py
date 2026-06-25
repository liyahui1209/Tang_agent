"""Agent 路由:提供 SSE 流式问答接口 + 同步 fallback"""
from __future__ import annotations
import json
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.agent_engine import stream_agent_answer
from app.services.llm_client import is_llm_configured


router = APIRouter(prefix="/api/agent", tags=["agent"])


class AskRequest(BaseModel):
    session_id: int = 1
    question: str
    org_id: str | None = None


@router.get("/status")
def status():
    """检查 LLM 是否配置"""
    return {
        "llm_configured": is_llm_configured(),
        "providers": {
            "deepseek": bool(__import__("os").getenv("DEEPSEEK_API_KEY", "")),
            "qwen": bool(__import__("os").getenv("QWEN_API_KEY", "")),
        },
    }


@router.post("/ask")
async def ask(req: AskRequest, db: Session = Depends(get_db)):
    """SSE 流式问答"""
    async def event_source():
        try:
            async for ev in stream_agent_answer(req.question, req.session_id, db):
                payload = json.dumps(ev, ensure_ascii=False)
                yield f"data: {payload}\n\n"
        except Exception as e:
            err = json.dumps({"event": "error", "data": str(e)}, ensure_ascii=False)
            yield f"data: {err}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_source(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )


@router.post("/ask_sync")
def ask_sync(req: AskRequest, db: Session = Depends(get_db)):
    """非流式版本(便于测试和调试)"""
    import asyncio
    chunks: list[dict] = []
    text = ""

    async def _collect():
        nonlocal text
        async for ev in stream_agent_answer(req.question, req.session_id, db):
            chunks.append(ev)
            if ev.get("event") == "token":
                text += ev.get("data", "")

    asyncio.run(_collect())
    return {
        "question": req.question,
        "answer": text,
        "events": chunks,
    }
