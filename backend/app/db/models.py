from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Float, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import json
from app.db.session import Base

class JSONText:
    @staticmethod
    def dumps(value):
        return json.dumps(value or {})
    @staticmethod
    def loads(value):
        if not value:
            return {}
        return json.loads(value)

class Agent(Base):
    __tablename__ = "agents"
    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, index=True)
    role = Column(String)
    system_prompt = Column(Text)
    model = Column(String, default="llama3.2:3b")
    tools_json = Column(Text, default="[]")
    channels_json = Column(Text, default="[]")
    memory_enabled = Column(Boolean, default=True)
    schedule = Column(String, default="manual")
    skills_json = Column(Text, default="[]")
    interaction_rules_json = Column(Text, default="{}")
    guardrails_json = Column(Text, default="{}")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    @property
    def tools(self): return json.loads(self.tools_json or "[]")
    @tools.setter
    def tools(self, v): self.tools_json = json.dumps(v or [])
    @property
    def channels(self): return json.loads(self.channels_json or "[]")
    @channels.setter
    def channels(self, v): self.channels_json = json.dumps(v or [])
    @property
    def skills(self): return json.loads(self.skills_json or "[]")
    @skills.setter
    def skills(self, v): self.skills_json = json.dumps(v or [])
    @property
    def interaction_rules(self): return json.loads(self.interaction_rules_json or "{}")
    @interaction_rules.setter
    def interaction_rules(self, v): self.interaction_rules_json = json.dumps(v or {})
    @property
    def guardrails(self): return json.loads(self.guardrails_json or "{}")
    @guardrails.setter
    def guardrails(self, v): self.guardrails_json = json.dumps(v or {})

class WorkflowTemplate(Base):
    __tablename__ = "workflow_templates"
    id = Column(Integer, primary_key=True)
    key = Column(String, unique=True, index=True)
    name = Column(String)
    description = Column(Text)
    definition_json = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    @property
    def definition(self): return json.loads(self.definition_json or "{}")
    @definition.setter
    def definition(self, v): self.definition_json = json.dumps(v or {})

class Execution(Base):
    __tablename__ = "executions"
    id = Column(Integer, primary_key=True)
    template_key = Column(String)
    input_text = Column(Text)
    status = Column(String, default="queued")
    result = Column(Text, default="")
    token_count = Column(Integer, default=0)
    cost_estimate = Column(Float, default=0.0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)
    messages = relationship("Message", cascade="all, delete-orphan")
    logs = relationship("ExecutionLog", cascade="all, delete-orphan")

class Message(Base):
    __tablename__ = "messages"
    id = Column(Integer, primary_key=True)
    execution_id = Column(Integer, ForeignKey("executions.id"))
    sender = Column(String)
    receiver = Column(String)
    content = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class ExecutionLog(Base):
    __tablename__ = "execution_logs"
    id = Column(Integer, primary_key=True)
    execution_id = Column(Integer, ForeignKey("executions.id"))
    event = Column(String)
    detail = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
