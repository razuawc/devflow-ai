from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps.auth_deps import RoleChecker, get_current_active_user
from app.core.constants import AIRequestType, AuditAction, Permissions
from app.core.config import settings
from app.domain.models.sqlalchemy_models import (
    AIConversation,
    AIMessage,
    AIWorkflow,
    AuditLog,
    PromptTemplate,
    UsageRecord,
    User,
)
from app.infrastructure.ai.openai_client import ai_client
from app.infrastructure.database.session import get_db
from app.schemas.ai import (
    ChatRequest,
    ChatResponse,
    ConversationCreate,
    ConversationList,
    ConversationResponse,
    ConversationUpdate,
    EmbeddingRequest,
    EmbeddingResponse,
    GenerateRequest,
    GenerateResponse,
    MessageResponse,
    PromptTemplateCreate,
    PromptTemplateResponse,
    PromptTemplateUpdate,
    SummarizeRequest,
    SummarizeResponse,
    WorkflowCreate,
    WorkflowList,
    WorkflowResponse,
    WorkflowUpdate,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ai", tags=["ai"])


async def _log_ai_usage(
    db: AsyncSession,
    user_id: UUID,
    org_id: Optional[UUID],
    request_type: str,
    model: str,
    tokens_used: int,
    cost: float,
):
    record = UsageRecord(
        organization_id=org_id,
        metric=f"ai.{request_type}.tokens",
        value=tokens_used,
    )
    db.add(record)

    cost_record = UsageRecord(
        organization_id=org_id,
        metric=f"ai.{request_type}.cost",
        value=cost,
    )
    db.add(cost_record)

    log = AuditLog(
        organization_id=org_id,
        user_id=user_id,
        action=AuditAction.AI_REQUEST,
        details={"type": request_type, "model": model, "tokens": tokens_used, "cost": cost},
        severity="info",
    )
    db.add(log)


@router.post("/chat", response_model=ChatResponse)
async def chat(
    body: ChatRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(RoleChecker(Permissions.AI_CHAT.value)),
):
    conversation_id: Optional[UUID] = None
    if body.conversation_id:
        conversation_id = UUID(body.conversation_id)
        result = await db.execute(
            select(AIConversation).where(
                AIConversation.id == conversation_id,
                AIConversation.is_deleted == False,
            )
        )
        conversation = result.scalar_one_or_none()
        if not conversation:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
    else:
        conversation = AIConversation(
            user_id=current_user.id,
            organization_id=current_user.organization_id,
            title=body.message[:100],
            model=body.model or settings.OPENAI_DEFAULT_MODEL,
        )
        db.add(conversation)
        await db.flush()

    user_msg = AIMessage(
        conversation_id=conversation.id,
        role="user",
        content=body.message,
        model=body.model or settings.OPENAI_DEFAULT_MODEL,
    )
    db.add(user_msg)
    await db.flush()

    messages_result = await db.execute(
        select(AIMessage).where(AIMessage.conversation_id == conversation.id).order_by(AIMessage.created_at)
    )
    history = messages_result.scalars().all()

    openai_messages = []
    if body.system_prompt:
        openai_messages.append({"role": "system", "content": body.system_prompt})
    for msg in history:
        openai_messages.append({"role": msg.role, "content": msg.content})

    response = await ai_client.chat_completion(
        messages=openai_messages,
        model=body.model,
        temperature=body.temperature,
    )

    content = response.choices[0].message.content or ""
    usage = response.usage
    tokens_used = usage.total_tokens if usage else 0
    cost = ai_client.calculate_cost(
        model=response.model,
        input_tokens=usage.prompt_tokens if usage else 0,
        output_tokens=usage.completion_tokens if usage else 0,
    )

    assistant_msg = AIMessage(
        conversation_id=conversation.id,
        role="assistant",
        content=content,
        tokens=tokens_used,
        cost=cost,
        model=response.model,
    )
    db.add(assistant_msg)

    conversation.total_tokens += tokens_used
    conversation.total_cost += cost

    await _log_ai_usage(
        db, current_user.id, current_user.organization_id,
        AIRequestType.CHAT.value, response.model, tokens_used, cost,
    )
    await db.commit()

    return ChatResponse(
        message=content,
        conversation_id=str(conversation.id),
        tokens_used=tokens_used,
        cost=cost,
        model=response.model,
    )


@router.post("/chat/stream")
async def chat_stream(
    body: ChatRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(RoleChecker(Permissions.AI_CHAT.value)),
):
    conversation_id: Optional[UUID] = None
    if body.conversation_id:
        conversation_id = UUID(body.conversation_id)
        result = await db.execute(
            select(AIConversation).where(
                AIConversation.id == conversation_id,
                AIConversation.is_deleted == False,
            )
        )
        conversation = result.scalar_one_or_none()
        if not conversation:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
    else:
        conversation = AIConversation(
            user_id=current_user.id,
            organization_id=current_user.organization_id,
            title=body.message[:100],
            model=body.model or settings.OPENAI_DEFAULT_MODEL,
        )
        db.add(conversation)
        await db.flush()

    user_msg = AIMessage(
        conversation_id=conversation.id,
        role="user",
        content=body.message,
        model=body.model or settings.OPENAI_DEFAULT_MODEL,
    )
    db.add(user_msg)
    await db.flush()

    messages_result = await db.execute(
        select(AIMessage).where(AIMessage.conversation_id == conversation.id).order_by(AIMessage.created_at)
    )
    history = messages_result.scalars().all()

    openai_messages = []
    if body.system_prompt:
        openai_messages.append({"role": "system", "content": body.system_prompt})
    for msg in history:
        openai_messages.append({"role": msg.role, "content": msg.content})

    async def event_stream():
        full_content = ""
        async for chunk in ai_client.stream_chat(
            messages=openai_messages,
            model=body.model,
            temperature=body.temperature,
        ):
            full_content += chunk
            yield f"data: {json.dumps({'content': chunk, 'conversation_id': str(conversation.id)})}\n\n"

        assistant_msg = AIMessage(
            conversation_id=conversation.id,
            role="assistant",
            content=full_content,
            model=body.model or settings.OPENAI_DEFAULT_MODEL,
        )
        db.add(assistant_msg)
        conversation.total_tokens += ai_client.count_tokens(full_content)
        await db.commit()

        yield f"data: {json.dumps({'done': True, 'conversation_id': str(conversation.id)})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.post("/summarize", response_model=SummarizeResponse)
async def summarize(
    body: SummarizeRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(RoleChecker(Permissions.AI_SUMMARIZE.value)),
):
    text = body.text
    if body.document_id:
        from app.domain.models.sqlalchemy_models import Document

        result = await db.execute(select(Document).where(Document.id == UUID(body.document_id)))
        doc = result.scalar_one_or_none()
        if not doc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
        text = doc.content_text or ""

    if not text:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No text provided to summarize")

    summary = await ai_client.summarize(text=text, max_length=body.max_length, model=body.model)

    response = await ai_client.chat_completion(
        messages=[
            {"role": "user", "content": f"Summarize this:\n\n{text[:2000]}"}
        ],
        model=body.model,
        max_tokens=body.max_length,
    )
    usage = response.usage
    tokens_used = usage.total_tokens if usage else 0
    cost = ai_client.calculate_cost(
        model=response.model,
        input_tokens=usage.prompt_tokens if usage else 0,
        output_tokens=usage.completion_tokens if usage else 0,
    )

    await _log_ai_usage(
        db, current_user.id, current_user.organization_id,
        AIRequestType.SUMMARIZE.value, response.model, tokens_used, cost,
    )
    await db.commit()

    return SummarizeResponse(
        summary=summary,
        original_length=len(text),
        summary_length=len(summary),
        model=response.model,
        tokens_used=tokens_used,
        cost=cost,
    )


@router.post("/generate", response_model=GenerateResponse)
async def generate(
    body: GenerateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(RoleChecker(Permissions.AI_GENERATE.value)),
):
    prompt_text = body.prompt_text
    system_prompt = body.system_prompt

    if body.prompt_template_id:
        result = await db.execute(
            select(PromptTemplate).where(
                PromptTemplate.id == UUID(body.prompt_template_id),
                PromptTemplate.is_deleted == False,
            )
        )
        template = result.scalar_one_or_none()
        if not template:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prompt template not found")

        system_prompt = template.system_prompt
        prompt_text = template.user_prompt_template

        if body.variables:
            for key, value in body.variables.items():
                prompt_text = prompt_text.replace(f"{{{{ {key} }}}}", value).replace(f"{{{{{key}}}}}", value)

        template.usage_count += 1

    if not prompt_text:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No prompt text provided")

    content = await ai_client.generate(
        prompt=prompt_text,
        system_prompt=system_prompt,
        model=body.model,
        temperature=body.temperature,
        max_tokens=body.max_tokens,
    )

    tokens_used = ai_client.count_tokens(system_prompt or "" + prompt_text) + ai_client.count_tokens(content)
    cost = ai_client.calculate_cost(
        model=body.model or settings.OPENAI_DEFAULT_MODEL,
        input_tokens=ai_client.count_tokens(system_prompt or "" + prompt_text),
        output_tokens=ai_client.count_tokens(content),
    )

    await _log_ai_usage(
        db, current_user.id, current_user.organization_id,
        AIRequestType.GENERATE.value, body.model or settings.OPENAI_DEFAULT_MODEL, tokens_used, cost,
    )
    await db.commit()

    return GenerateResponse(
        content=content,
        model=body.model or settings.OPENAI_DEFAULT_MODEL,
        tokens_used=tokens_used,
        cost=cost,
        prompt_template_id=body.prompt_template_id,
    )


@router.get("/conversations", response_model=ConversationList)
async def list_conversations(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    query = select(AIConversation).where(
        AIConversation.user_id == current_user.id,
        AIConversation.is_deleted == False,
    )
    count_query = select(func.count(AIConversation.id)).where(
        AIConversation.user_id == current_user.id,
        AIConversation.is_deleted == False,
    )

    if search:
        pattern = f"%{search}%"
        query = query.where(AIConversation.title.ilike(pattern))
        count_query = count_query.where(AIConversation.title.ilike(pattern))

    query = query.order_by(AIConversation.updated_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    result = await db.execute(query.options(selectinload(AIConversation.messages).limit(1)))
    conversations = result.scalars().all()

    items = []
    for conv in conversations:
        msg_count_result = await db.execute(
            select(func.count(AIMessage.id)).where(AIMessage.conversation_id == conv.id)
        )
        msg_count = msg_count_result.scalar() or 0

        last_msg_result = await db.execute(
            select(AIMessage)
            .where(AIMessage.conversation_id == conv.id, AIMessage.role == "user")
            .order_by(AIMessage.created_at.desc())
            .limit(1)
        )
        last_msg = last_msg_result.scalar_one_or_none()

        resp = ConversationResponse.model_validate(conv)
        resp.message_count = msg_count
        resp.last_message_preview = last_msg.content[:150] if last_msg else None
        items.append(resp)

    return ConversationList(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size if total > 0 else 1,
    )


@router.get("/conversations/{conversation_id}", response_model=ConversationResponse)
async def get_conversation(
    conversation_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    result = await db.execute(
        select(AIConversation).where(
            AIConversation.id == UUID(conversation_id),
            AIConversation.is_deleted == False,
        )
    )
    conversation = result.scalar_one_or_none()
    if not conversation:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    msg_count_result = await db.execute(
        select(func.count(AIMessage.id)).where(AIMessage.conversation_id == conversation.id)
    )

    resp = ConversationResponse.model_validate(conversation)
    resp.message_count = msg_count_result.scalar() or 0
    return resp


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    result = await db.execute(
        select(AIConversation).where(
            AIConversation.id == UUID(conversation_id),
            AIConversation.is_deleted == False,
        )
    )
    conversation = result.scalar_one_or_none()
    if not conversation:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    conversation.is_deleted = True
    conversation.deleted_at = datetime.now(timezone.utc)
    await db.commit()
    return {"message": "Conversation deleted successfully"}


@router.get("/conversations/{conversation_id}/messages")
async def get_conversation_messages(
    conversation_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    result = await db.execute(
        select(AIConversation).where(
            AIConversation.id == UUID(conversation_id),
            AIConversation.is_deleted == False,
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    query = (
        select(AIMessage)
        .where(AIMessage.conversation_id == UUID(conversation_id))
        .order_by(AIMessage.created_at)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    result = await db.execute(query)
    messages = result.scalars().all()

    return [MessageResponse.model_validate(m) for m in messages]


@router.post("/embeddings", response_model=EmbeddingResponse)
async def create_embeddings(
    body: EmbeddingRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    embeddings = await ai_client.create_embeddings(texts=body.texts, model=body.model)

    model = body.model or settings.OPENAI_EMBEDDING_MODEL
    tokens_used = sum(ai_client.count_tokens(t) for t in body.texts)
    cost = ai_client.calculate_cost(model=model, input_tokens=tokens_used, output_tokens=0)

    await _log_ai_usage(
        db, current_user.id, current_user.organization_id,
        AIRequestType.EMBED.value, model, tokens_used, cost,
    )
    await db.commit()

    return EmbeddingResponse(
        embeddings=embeddings,
        model=model,
        tokens_used=tokens_used,
        cost=cost,
        dimensions=len(embeddings[0]) if embeddings else 0,
    )


@router.get("/prompt-templates")
async def list_prompt_templates(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    category: str = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    query = select(PromptTemplate).where(
        PromptTemplate.is_deleted == False,
        (PromptTemplate.is_public == True) | (PromptTemplate.organization_id == current_user.organization_id),
    )
    count_query = select(func.count(PromptTemplate.id)).where(
        PromptTemplate.is_deleted == False,
        (PromptTemplate.is_public == True) | (PromptTemplate.organization_id == current_user.organization_id),
    )

    if category:
        query = query.where(PromptTemplate.category == category)
        count_query = count_query.where(PromptTemplate.category == category)

    query = query.order_by(PromptTemplate.usage_count.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    result = await db.execute(query)
    templates = result.scalars().all()

    return {
        "items": [PromptTemplateResponse.model_validate(t) for t in templates],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size if total > 0 else 1,
    }


@router.post("/prompt-templates", response_model=PromptTemplateResponse, status_code=status.HTTP_201_CREATED)
async def create_prompt_template(
    body: PromptTemplateCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    template = PromptTemplate(
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        name=body.name,
        description=body.description,
        category=body.category,
        system_prompt=body.system_prompt,
        user_prompt_template=body.user_prompt_template,
        variables=body.variables,
        model=body.model,
        temperature=body.temperature,
        max_tokens=body.max_tokens,
        is_public=body.is_public,
    )
    db.add(template)
    await db.commit()
    await db.refresh(template)
    return PromptTemplateResponse.model_validate(template)


@router.get("/prompt-templates/{template_id}", response_model=PromptTemplateResponse)
async def get_prompt_template(
    template_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    result = await db.execute(
        select(PromptTemplate).where(
            PromptTemplate.id == UUID(template_id),
            PromptTemplate.is_deleted == False,
        )
    )
    template = result.scalar_one_or_none()
    if not template:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prompt template not found")
    return PromptTemplateResponse.model_validate(template)


@router.get("/workflows", response_model=WorkflowList)
async def list_workflows(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    query = select(AIWorkflow).where(
        AIWorkflow.organization_id == current_user.organization_id,
        AIWorkflow.is_deleted == False,
    )
    count_query = select(func.count(AIWorkflow.id)).where(
        AIWorkflow.organization_id == current_user.organization_id,
        AIWorkflow.is_deleted == False,
    )

    query = query.order_by(AIWorkflow.updated_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    result = await db.execute(query)
    workflows = result.scalars().all()

    return WorkflowList(
        items=[WorkflowResponse.model_validate(w) for w in workflows],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size if total > 0 else 1,
    )


@router.post("/workflows", response_model=WorkflowResponse, status_code=status.HTTP_201_CREATED)
async def create_workflow(
    body: WorkflowCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    workflow = AIWorkflow(
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        name=body.name,
        description=body.description,
        trigger_type=body.trigger_type,
        trigger_config=body.trigger_config,
        steps=body.steps,
        is_active=body.is_active,
    )
    db.add(workflow)
    await db.commit()
    await db.refresh(workflow)
    return WorkflowResponse.model_validate(workflow)


@router.get("/workflows/{workflow_id}", response_model=WorkflowResponse)
async def get_workflow(
    workflow_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    result = await db.execute(
        select(AIWorkflow).where(
            AIWorkflow.id == UUID(workflow_id),
            AIWorkflow.is_deleted == False,
        )
    )
    workflow = result.scalar_one_or_none()
    if not workflow:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workflow not found")
    return WorkflowResponse.model_validate(workflow)


@router.patch("/workflows/{workflow_id}", response_model=WorkflowResponse)
async def update_workflow(
    workflow_id: str,
    body: WorkflowUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    result = await db.execute(
        select(AIWorkflow).where(
            AIWorkflow.id == UUID(workflow_id),
            AIWorkflow.is_deleted == False,
        )
    )
    workflow = result.scalar_one_or_none()
    if not workflow:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workflow not found")

    update_data = body.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(workflow, field, value)
    workflow.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(workflow)
    return WorkflowResponse.model_validate(workflow)


@router.delete("/workflows/{workflow_id}")
async def delete_workflow(
    workflow_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    result = await db.execute(
        select(AIWorkflow).where(
            AIWorkflow.id == UUID(workflow_id),
            AIWorkflow.is_deleted == False,
        )
    )
    workflow = result.scalar_one_or_none()
    if not workflow:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workflow not found")

    workflow.is_deleted = True
    workflow.deleted_at = datetime.now(timezone.utc)
    await db.commit()
    return {"message": "Workflow deleted successfully"}



