from __future__ import annotations

import json
import logging
from collections.abc import AsyncGenerator
from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select, or_, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.constants import AIRequestType
from app.domain.models.sqlalchemy_models import (
    AIConversation,
    AIMessage,
    AIWorkflow,
    PromptTemplate,
    UsageRecord,
)
from app.infrastructure.ai import ai_client
from app.infrastructure.cache.redis import redis_manager
from app.schemas.ai import (
    ChatRequest,
    ChatResponse,
    ConversationList,
    ConversationResponse,
    GenerateRequest,
    PromptTemplateCreate,
    PromptTemplateResponse,
    SummarizeRequest,
    WorkflowCreate,
    WorkflowResponse,
)
from app.schemas.common import PaginatedResponse

logger = logging.getLogger(__name__)


class AIService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def chat(
        self, request: ChatRequest, user_id: UUID, org_id: UUID
    ) -> ChatResponse:
        await self._check_rate_limit(user_id, org_id, "chat")

        messages = await self._build_messages(request, user_id)
        model = request.model or settings.OPENAI_DEFAULT_MODEL

        response = await ai_client.chat_completion(
            messages=messages,
            model=model,
            temperature=request.temperature,
        )

        content = response.choices[0].message.content or ""
        usage = response.usage
        prompt_tokens = usage.prompt_tokens if usage else 0
        completion_tokens = usage.completion_tokens if usage else 0
        total_tokens = usage.total_tokens if usage else 0
        cost = ai_client.calculate_cost(model, prompt_tokens, completion_tokens)

        conv_id = await self._save_conversation(
            user_id=user_id,
            org_id=org_id,
            request=request,
            response_content=content,
            model=model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            cost=cost,
        )

        await self._track_usage(
            org_id=org_id,
            metric="ai_tokens",
            value=total_tokens,
        )
        await self._track_usage(
            org_id=org_id,
            metric="ai_requests",
            value=1,
        )

        logger.info(
            "AI chat completed: user=%s model=%s tokens=%d cost=%.6f",
            user_id, model, total_tokens, cost,
        )

        return ChatResponse(
            message=content,
            conversation_id=str(conv_id),
            tokens_used=total_tokens,
            cost=cost,
            model=model,
        )

    async def stream_chat(
        self, request: ChatRequest, user_id: UUID, org_id: UUID
    ) -> AsyncGenerator[bytes, None]:
        await self._check_rate_limit(user_id, org_id, "chat")

        messages = await self._build_messages(request, user_id)
        model = request.model or settings.OPENAI_DEFAULT_MODEL

        full_content: list[str] = []
        conv_id: Optional[UUID] = None
        total_tokens = 0

        async for chunk in ai_client.stream_chat(
            messages=messages,
            model=model,
            temperature=request.temperature,
        ):
            full_content.append(chunk)
            yield json.dumps({"token": chunk}).encode() + b"\n"

        content = "".join(full_content)
        total_tokens = ai_client.count_tokens(content, model)
        cost = ai_client.calculate_cost(model, total_tokens, 0)

        conv_id = await self._save_conversation(
            user_id=user_id,
            org_id=org_id,
            request=request,
            response_content=content,
            model=model,
            prompt_tokens=ai_client.count_tokens(
                json.dumps([m["content"] for m in messages])
            ),
            completion_tokens=total_tokens,
            total_tokens=total_tokens,
            cost=cost,
        )

        await self._track_usage(org_id, "ai_tokens", total_tokens)
        await self._track_usage(org_id, "ai_requests", 1)

        yield json.dumps({
            "done": True,
            "conversation_id": str(conv_id),
            "tokens_used": total_tokens,
            "cost": cost,
            "model": model,
        }).encode() + b"\n"

        logger.info(
            "AI stream chat completed: user=%s conv=%s tokens=%d cost=%.6f",
            user_id, conv_id, total_tokens, cost,
        )

    async def summarize(self, request: SummarizeRequest) -> str:
        if request.text:
            text = request.text
        elif request.document_id:
            from app.domain.models.sqlalchemy_models import Document

            result = await self.db.execute(
                select(Document).where(Document.id == UUID(request.document_id))
            )
            doc = result.scalars().first()
            if not doc or not doc.content_text:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Document not found or has no extractable text",
                )
            text = doc.content_text
        else:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Either text or document_id must be provided",
            )

        summary = await ai_client.summarize(
            text=text,
            max_length=request.max_length,
            model=request.model,
        )
        return summary

    async def generate(self, request: GenerateRequest) -> str:
        prompt_text = request.prompt_text or ""

        if request.prompt_template_id:
            result = await self.db.execute(
                select(PromptTemplate).where(
                    PromptTemplate.id == UUID(request.prompt_template_id)
                )
            )
            template = result.scalars().first()
            if template:
                prompt_text = template.user_prompt_template
                if request.variables:
                    for key, val in request.variables.items():
                        prompt_text = prompt_text.replace(f"{{{{{key}}}}}", val)

                template.usage_count += 1
                await self.db.flush()

        content = await ai_client.generate(
            prompt=prompt_text,
            system_prompt=request.system_prompt,
            model=request.model,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
        )
        return content

    async def create_embeddings(self, text: str) -> list[float]:
        result = await ai_client.create_embeddings([text])
        return result[0]

    async def get_conversations(
        self, user_id: UUID, page: int = 1, size: int = 20
    ) -> PaginatedResponse:
        query = select(AIConversation).where(
            AIConversation.user_id == user_id,
            AIConversation.is_deleted == False,
        ).order_by(AIConversation.updated_at.desc())

        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.db.execute(count_query)
        total = total_result.scalar() or 0

        query = query.offset((page - 1) * size).limit(size)
        result = await self.db.execute(query)
        conversations = result.scalars().all()

        items = []
        for conv in conversations:
            last_msg = None
            if conv.messages:
                last_msg = conv.messages[-1].content[:200] if conv.messages else None

            items.append(ConversationResponse(
                id=str(conv.id),
                title=conv.title,
                model=conv.model,
                system_prompt=conv.system_prompt,
                total_tokens=conv.total_tokens,
                total_cost=conv.total_cost,
                metadata=conv.extra_metadata,
                created_at=conv.created_at,
                updated_at=conv.updated_at,
                message_count=len(conv.messages),
                last_message_preview=last_msg,
            ))

        total_pages = max(1, (total + size - 1) // size)
        return PaginatedResponse(
            items=items,
            total=total,
            page=page,
            page_size=size,
            total_pages=total_pages,
            has_next=(page < total_pages),
            has_prev=(page > 1),
        )

    async def delete_conversation(self, conversation_id: UUID, user_id: UUID) -> None:
        result = await self.db.execute(
            select(AIConversation).where(
                AIConversation.id == conversation_id,
                AIConversation.user_id == user_id,
                AIConversation.is_deleted == False,
            )
        )
        conv = result.scalars().first()
        if not conv:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found",
            )

        conv.is_deleted = True
        conv.deleted_at = datetime.now(timezone.utc)
        await self.db.flush()

        logger.info("Conversation deleted: id=%s user=%s", conversation_id, user_id)

    async def create_prompt_template(
        self, data: PromptTemplateCreate, user_id: UUID
    ) -> PromptTemplateResponse:
        template = PromptTemplate(
            user_id=user_id,
            name=data.name,
            description=data.description,
            category=data.category,
            system_prompt=data.system_prompt,
            user_prompt_template=data.user_prompt_template,
            variables=data.variables,
            model=data.model,
            temperature=data.temperature,
            max_tokens=data.max_tokens,
            is_public=data.is_public,
        )
        self.db.add(template)
        await self.db.flush()

        logger.info("Prompt template created: id=%s name=%s user=%s", template.id, data.name, user_id)
        return PromptTemplateResponse(
            id=str(template.id),
            name=template.name,
            description=template.description,
            category=template.category,
            system_prompt=template.system_prompt,
            user_prompt_template=template.user_prompt_template,
            variables=template.variables,
            model=template.model,
            temperature=template.temperature,
            max_tokens=template.max_tokens,
            is_public=template.is_public,
            usage_count=template.usage_count,
            created_at=template.created_at,
            updated_at=template.updated_at,
        )

    async def execute_workflow(self, workflow_id: UUID) -> dict:
        result = await self.db.execute(
            select(AIWorkflow).where(
                AIWorkflow.id == workflow_id,
                AIWorkflow.is_deleted == False,
                AIWorkflow.is_active == True,
            )
        )
        workflow = result.scalars().first()
        if not workflow:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Workflow not found or inactive",
            )

        outputs: list[dict] = []
        context: dict[str, Any] = {}

        for step_idx, step in enumerate(workflow.steps):
            step_type = step.get("type", "prompt")
            step_config = step.get("config", {})

            if step_type == "prompt":
                prompt_text = step_config.get("prompt", "")
                for key, val in context.items():
                    prompt_text = prompt_text.replace(f"{{{{{key}}}}}", str(val))

                result_text = await ai_client.generate(
                    prompt=prompt_text,
                    system_prompt=step_config.get("system_prompt"),
                    model=step_config.get("model"),
                    temperature=step_config.get("temperature"),
                    max_tokens=step_config.get("max_tokens"),
                )

                output_var = step_config.get("output_variable")
                if output_var:
                    context[output_var] = result_text

                outputs.append({
                    "step": step_idx,
                    "type": "prompt",
                    "output": result_text[:500],
                })

            elif step_type == "condition":
                condition = step_config.get("condition", "")
                value = context.get(step_config.get("variable"))
                if value and str(condition) in str(value):
                    context[step_config.get("output_variable", "condition_result")] = True
                else:
                    context[step_config.get("output_variable", "condition_result")] = False

                outputs.append({
                    "step": step_idx,
                    "type": "condition",
                    "result": bool(value),
                })

            elif step_type == "transform":
                import json as _json

                source = context.get(step_config.get("source_variable", ""), "")
                transform_type = step_config.get("transform", "json_parse")

                if transform_type == "json_parse" and isinstance(source, str):
                    try:
                        context[step_config.get("output_variable", "transformed")] = _json.loads(source)
                    except _json.JSONDecodeError:
                        pass

                outputs.append({"step": step_idx, "type": "transform"})

        workflow.total_runs += 1
        workflow.last_run_at = datetime.now(timezone.utc)
        await self.db.flush()

        logger.info("Workflow executed: id=%s steps=%d", workflow_id, len(workflow.steps))

        return {
            "workflow_id": str(workflow_id),
            "status": "completed",
            "steps_completed": len(outputs),
            "outputs": outputs,
            "context_keys": list(context.keys()),
        }

    async def _build_messages(
        self, request: ChatRequest, user_id: UUID
    ) -> list[dict[str, str]]:
        messages: list[dict[str, str]] = []

        if request.system_prompt:
            messages.append({"role": "system", "content": request.system_prompt})

        if request.conversation_id:
            result = await self.db.execute(
                select(AIConversation).where(
                    AIConversation.id == UUID(request.conversation_id),
                    AIConversation.user_id == user_id,
                    AIConversation.is_deleted == False,
                )
            )
            conv = result.scalars().first()
            if conv:
                if conv.system_prompt and not request.system_prompt:
                    messages.insert(0, {"role": "system", "content": conv.system_prompt})
                for msg in conv.messages:
                    messages.append({"role": msg.role, "content": msg.content})

        messages.append({"role": "user", "content": request.message})
        return messages

    async def _save_conversation(
        self,
        user_id: UUID,
        org_id: UUID,
        request: ChatRequest,
        response_content: str,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        total_tokens: int,
        cost: float,
    ) -> UUID:
        conv_id: Optional[UUID] = None

        if request.conversation_id:
            conv_result = await self.db.execute(
                select(AIConversation).where(
                    AIConversation.id == UUID(request.conversation_id),
                    AIConversation.user_id == user_id,
                )
            )
            conv = conv_result.scalars().first()
            if conv:
                conv_id = conv.id
                conv.total_tokens += total_tokens
                conv.total_cost += cost
            else:
                conv_id = None

        if not conv_id:
            title = request.message[:100]
            if len(request.message) > 100:
                title += "..."
            conv = AIConversation(
                user_id=user_id,
                organization_id=org_id,
                title=title,
                model=model,
                system_prompt=request.system_prompt,
                total_tokens=total_tokens,
                total_cost=cost,
            )
            self.db.add(conv)
            await self.db.flush()
            conv_id = conv.id

        user_msg = AIMessage(
            conversation_id=conv_id,
            role="user",
            content=request.message,
            tokens=prompt_tokens,
            cost=0.0,
            model=model,
        )
        self.db.add(user_msg)

        assistant_msg = AIMessage(
            conversation_id=conv_id,
            role="assistant",
            content=response_content,
            tokens=completion_tokens,
            cost=cost,
            model=model,
        )
        self.db.add(assistant_msg)
        await self.db.flush()

        return conv_id

    async def _check_rate_limit(
        self, user_id: UUID, org_id: UUID, request_type: str
    ) -> None:
        if not settings.RATE_LIMIT_ENABLED:
            return

        user_key = f"rate_limit:ai:{user_id}:{request_type}"
        org_key = f"rate_limit:ai:org:{org_id}:{request_type}"

        user_count = await redis_manager.incr(user_key)
        if user_count == 1:
            await redis_manager.expire(user_key, 60)

        org_count = await redis_manager.incr(org_key)
        if org_count == 1:
            await redis_manager.expire(org_key, 60)

        user_limit = 30
        org_limit = 300

        if user_count > user_limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded for AI requests. Please slow down.",
            )
        if org_count > org_limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Organization rate limit exceeded for AI requests.",
            )

    async def _track_usage(
        self, org_id: UUID, metric: str, value: float
    ) -> None:
        record = UsageRecord(
            organization_id=org_id,
            metric=metric,
            value=value,
        )
        self.db.add(record)
        await self.db.flush()
