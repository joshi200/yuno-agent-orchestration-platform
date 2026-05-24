from pydantic import BaseModel, Field
from typing import Any
from datetime import datetime

class AgentBase(BaseModel):
    name: str
    role: str
    system_prompt: str = ""
    model: str = "llama3.2:3b"
    tools: list[str] = []
    channels: list[str] = []
    memory_enabled: bool = True
    schedule: str = "manual"
    skills: list[str] = []
    interaction_rules: dict[str, Any] = {}
    guardrails: dict[str, Any] = {"max_iterations": 4, "requires_human_approval": False}

class AgentCreate(AgentBase): pass
class AgentUpdate(BaseModel):
    role: str | None = None
    system_prompt: str | None = None
    model: str | None = None
    tools: list[str] | None = None
    channels: list[str] | None = None
    memory_enabled: bool | None = None
    schedule: str | None = None
    skills: list[str] | None = None
    interaction_rules: dict[str, Any] | None = None
    guardrails: dict[str, Any] | None = None

class AgentOut(AgentBase):
    id: int
    created_at: datetime | None = None
    class Config: from_attributes = True

class WorkflowRun(BaseModel):
    template_key: str
    input_text: str

class ExecutionOut(BaseModel):
    id: int
    template_key: str
    input_text: str
    status: str
    result: str | None = ""
    token_count: int = 0
    cost_estimate: float = 0
    created_at: datetime | None = None
    completed_at: datetime | None = None
    class Config: from_attributes = True

class MessageOut(BaseModel):
    id: int
    execution_id: int
    sender: str
    receiver: str
    content: str
    created_at: datetime | None = None
    class Config: from_attributes = True

class LogOut(BaseModel):
    id: int
    execution_id: int
    event: str
    detail: str
    created_at: datetime | None = None
    class Config: from_attributes = True

class TemplateOut(BaseModel):
    id: int
    key: str
    name: str
    description: str
    definition: dict[str, Any]
    class Config: from_attributes = True
