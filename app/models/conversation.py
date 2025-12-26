"""
Conversation model for ZivAgent chat history.
"""

from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum
from pydantic import BaseModel, Field
import uuid


class MessageRole(str, Enum):
    """Role of the message sender."""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
    TOOL = "tool"


class ToolCall(BaseModel):
    """Tool call information."""
    id: str
    name: str
    arguments: Dict[str, Any]


class ToolResult(BaseModel):
    """Tool execution result."""
    tool_call_id: str
    result: Any
    error: Optional[str] = None


class Message(BaseModel):
    """Chat message model."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    role: MessageRole
    content: str
    timestamp: datetime = Field(default_factory=datetime.now)

    # Tool use
    tool_calls: Optional[List[ToolCall]] = None
    tool_results: Optional[List[ToolResult]] = None

    # Metadata
    tokens_used: Optional[int] = None
    model: Optional[str] = None


class Conversation(BaseModel):
    """Conversation model containing messages."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str

    # Messages
    messages: List[Message] = Field(default_factory=list)

    # Timing
    started_at: datetime = Field(default_factory=datetime.now)
    last_message_at: datetime = Field(default_factory=datetime.now)

    # Context
    title: Optional[str] = None  # Auto-generated from first message
    summary: Optional[str] = None  # Compressed summary for long conversations
    active_context: Dict[str, Any] = Field(default_factory=dict)

    # Status
    is_active: bool = True
    message_count: int = 0


class ConversationCreate(BaseModel):
    """Schema for creating a conversation."""
    title: Optional[str] = None


class MessageCreate(BaseModel):
    """Schema for adding a message."""
    content: str


class RAGDocument(BaseModel):
    """Document stored in RAG for retrieval."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str

    # Content
    content: str
    document_type: str  # user_fact, preference, context, goal_context, finance_insight

    # Source tracking
    source_conversation_id: Optional[str] = None
    source_message_id: Optional[str] = None
    extracted_at: datetime = Field(default_factory=datetime.now)

    # Metadata for retrieval
    entities: List[str] = Field(default_factory=list)
    topics: List[str] = Field(default_factory=list)
    importance_score: float = 0.5

    # Lifecycle
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    is_active: bool = True
    superseded_by: Optional[str] = None


class RAGDocumentCreate(BaseModel):
    """Schema for creating a RAG document."""
    content: str
    document_type: str
    entities: List[str] = Field(default_factory=list)
    topics: List[str] = Field(default_factory=list)
    importance_score: float = 0.5
    source_conversation_id: Optional[str] = None
