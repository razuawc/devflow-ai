from pydantic import BaseModel, Field
from typing import Optional, Any
from datetime import datetime
from uuid import UUID


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    conversation_id: Optional[str] = None
    model: Optional[str] = None
    temperature: Optional[float] = Field(None, ge=0.0, le=2.0)
    stream: bool = False
    system_prompt: Optional[str] = None


class ChatResponse(BaseModel):
    message: str
    conversation_id: str
    tokens_used: int
    cost: float
    model: str


class SummarizeRequest(BaseModel):
    document_id: Optional[str] = None
    text: Optional[str] = None
    max_length: Optional[int] = Field(None, ge=50, le=10000)
    model: Optional[str] = None


class SummarizeResponse(BaseModel):
    summary: str
    original_length: int
    summary_length: int
    model: str
    tokens_used: int
    cost: float


class GenerateRequest(BaseModel):
    prompt_template_id: Optional[str] = None
    prompt_text: Optional[str] = None
    system_prompt: Optional[str] = None
    variables: Optional[dict[str, str]] = None
    model: Optional[str] = None
    temperature: Optional[float] = Field(None, ge=0.0, le=2.0)
    max_tokens: Optional[int] = None


class GenerateResponse(BaseModel):
    content: str
    model: str
    tokens_used: int
    cost: float
    prompt_template_id: Optional[str] = None


class ConversationCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    model: Optional[str] = None
    system_prompt: Optional[str] = None
    metadata: Optional[dict[str, Any]] = None


class ConversationUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    metadata: Optional[dict[str, Any]] = None


class ConversationResponse(BaseModel):
    id: str
    title: str
    model: str
    system_prompt: Optional[str] = None
    total_tokens: int
    total_cost: float
    metadata: Optional[dict[str, Any]] = None
    created_at: datetime
    updated_at: datetime
    message_count: int = 0
    last_message_preview: Optional[str] = None

    model_config = {"from_attributes": True}


class ConversationList(BaseModel):
    items: list[ConversationResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class MessageResponse(BaseModel):
    id: str
    conversation_id: str
    role: str
    content: str
    tokens: int
    cost: float
    model: Optional[str] = None
    metadata: Optional[dict[str, Any]] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class EmbeddingRequest(BaseModel):
    texts: list[str] = Field(..., min_length=1, max_length=100)
    model: Optional[str] = None


class EmbeddingResponse(BaseModel):
    embeddings: list[list[float]]
    model: str
    tokens_used: int
    cost: float
    dimensions: int


class PromptTemplateCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    category: str = "custom"
    system_prompt: str = Field(..., min_length=1)
    user_prompt_template: str = Field(..., min_length=1)
    variables: Optional[list[str]] = None
    model: str = "gpt-4o"
    temperature: float = 0.7
    max_tokens: int = 2048
    is_public: bool = False


class PromptTemplateUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    category: Optional[str] = None
    system_prompt: Optional[str] = None
    user_prompt_template: Optional[str] = None
    variables: Optional[list[str]] = None
    model: Optional[str] = None
    temperature: Optional[float] = Field(None, ge=0.0, le=2.0)
    max_tokens: Optional[int] = None
    is_public: Optional[bool] = None


class PromptTemplateResponse(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    category: str
    system_prompt: str
    user_prompt_template: str
    variables: Optional[list[str]] = None
    model: str
    temperature: float
    max_tokens: int
    is_public: bool
    usage_count: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class WorkflowCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    trigger_type: str = Field(..., pattern=r"^(manual|scheduled|webhook|event)$")
    trigger_config: Optional[dict[str, Any]] = None
    steps: list[dict[str, Any]] = Field(..., min_length=1)
    is_active: bool = True


class WorkflowUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    trigger_type: Optional[str] = None
    trigger_config: Optional[dict[str, Any]] = None
    steps: Optional[list[dict[str, Any]]] = None
    is_active: Optional[bool] = None


class WorkflowResponse(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    trigger_type: str
    trigger_config: Optional[dict[str, Any]] = None
    steps: list[dict[str, Any]]
    is_active: bool
    last_run_at: Optional[datetime] = None
    total_runs: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class WorkflowList(BaseModel):
    items: list[WorkflowResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class AIUsageResponse(BaseModel):
    total_tokens: int
    total_cost: float
    request_count: int
    model_breakdown: dict[str, Any]
