import uuid

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from app.graph.workflow import run_workflow
from app.services.chat_service import (
    clear_chat_messages,
    create_conversation,
    delete_conversation,
    get_chat_messages,
    get_conversations,
    save_chat_message,
)

router = APIRouter(
    prefix="/api/chat",
    tags=["Chat"],
)


class ChatRequest(BaseModel):
    question: str
    conversation_id: str | None = None
    user_message_id: str | None = None


class ChatResponse(BaseModel):
    id: str | None = None
    conversation_id: str
    answer: str
    route: str
    sources: list[str]
    tools_used: list[str]


class MessageItem(BaseModel):
    id: str
    conversation_id: str | None = None
    role: str
    content: str
    route: str | None = None
    sources: list[str] = []
    tools_used: list[str] = []
    created_at: str | None = None


class ConversationItem(BaseModel):
    id: str
    title: str
    created_at: str | None = None
    updated_at: str | None = None


@router.get("/conversations", response_model=list[ConversationItem])
async def list_conversations(request: Request):
    try:
        env = request.scope["env"]
        return await get_conversations(env)
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to retrieve conversations: {str(error)}",
        ) from error


@router.post("/conversations/new")
async def new_conversation(request: Request):
    try:
        env = request.scope["env"]
        conv_id = await create_conversation(env, title="New Chat")
        return {"conversation_id": conv_id, "title": "New Chat"}
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to create conversation: {str(error)}",
        ) from error


@router.delete("/conversations/{conversation_id}")
async def remove_conversation(request: Request, conversation_id: str):
    try:
        env = request.scope["env"]
        await delete_conversation(env, conversation_id)
        return {"status": "ok", "message": "Conversation deleted"}
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to delete conversation: {str(error)}",
        ) from error


@router.get("/messages", response_model=list[MessageItem])
async def list_messages(request: Request, conversation_id: str | None = None):
    try:
        env = request.scope["env"]
        return await get_chat_messages(env, conversation_id=conversation_id)
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to retrieve chat messages: {str(error)}",
        ) from error


@router.post("", response_model=ChatResponse)
async def chat(request: Request, body: ChatRequest):
    try:
        env = request.scope["env"]

        # 1. Establish or create conversation thread
        conv_id = body.conversation_id
        if not conv_id:
            title = body.question.strip()[:40]
            if len(body.question.strip()) > 40:
                title += "..."
            conv_id = await create_conversation(env, title=title)

        # 2. Save user question to database
        user_msg_id = body.user_message_id or str(uuid.uuid4())
        await save_chat_message(
            env,
            role="user",
            content=body.question,
            conversation_id=conv_id,
            message_id=user_msg_id,
        )

        # 3. Invoke async AI workflow
        result = await run_workflow(env, body.question)

        # 4. Save assistant response to database
        asst_msg_id = str(uuid.uuid4())
        await save_chat_message(
            env,
            role="assistant",
            content=result["answer"],
            conversation_id=conv_id,
            route=result["route"],
            sources=result["sources"],
            tools_used=result["tools_used"],
            message_id=asst_msg_id,
        )

        return {
            "id": asst_msg_id,
            "conversation_id": conv_id,
            "answer": result["answer"],
            "route": result["route"],
            "sources": result["sources"],
            "tools_used": result["tools_used"],
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to process the request: {str(error)}",
        ) from error


@router.delete("/messages")
async def clear_messages(request: Request, conversation_id: str | None = None):
    try:
        env = request.scope["env"]
        await clear_chat_messages(env, conversation_id=conversation_id)
        return {"status": "ok", "message": "Chat history cleared successfully"}
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to clear chat history: {str(error)}",
        ) from error
