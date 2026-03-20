from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from app.ai.agent import agent
from app.core.dependencies import get_current_user, require_officer_or_admin
from app.models.user import User

router = APIRouter(prefix="/ai", tags=["AI Agent"])


class ClassifyRequest(BaseModel):
    title: str
    description: str


class ClassifyResponse(BaseModel):
    department: str
    priority: str
    suggested_officer: str
    reason: str


class ChatMessage(BaseModel):
    role: str  # "user" or "assistant"
    content: str


class ChatRequest(BaseModel):
    messages: list[ChatMessage]


class ChatResponse(BaseModel):
    reply: str


@router.post("/classify", response_model=ClassifyResponse)
async def classify_complaint(
    payload: ClassifyRequest,
    current_user: User = Depends(get_current_user),
):
    try:
        result = await agent.classify_complaint(payload.title, payload.description)
        return ClassifyResponse(**result)
    except ValueError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI classification failed: {str(e)}")


@router.post("/chat", response_model=ChatResponse)
async def ai_chat(
    payload: ChatRequest,
    current_user: User = Depends(require_officer_or_admin),
):
    try:
        messages = [{"role": m.role, "content": m.content} for m in payload.messages]
        reply = await agent.chat(messages)
        return ChatResponse(reply=reply)
    except ValueError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI chat failed: {str(e)}")
