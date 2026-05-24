import asyncio
import threading
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.session import get_db, SessionLocal
from app.db.models import Agent, WorkflowTemplate, Execution, Message, ExecutionLog
from app.schemas.schemas import AgentCreate, AgentUpdate, AgentOut, WorkflowRun, ExecutionOut, MessageOut, LogOut, TemplateOut
from app.runtime.engine import run_execution

router = APIRouter()

@router.get("/health")
def health(): return {"status":"ok", "runtime":"ollama/local"}

@router.get("/api/agents", response_model=list[AgentOut])
def list_agents(db: Session = Depends(get_db)):
    return db.query(Agent).order_by(Agent.id).all()

@router.post("/api/agents", response_model=AgentOut)
def create_agent(payload: AgentCreate, db: Session = Depends(get_db)):
    if db.query(Agent).filter_by(name=payload.name).first():
        raise HTTPException(400, "Agent name already exists")
    obj = Agent(name=payload.name, role=payload.role, system_prompt=payload.system_prompt, model=payload.model, memory_enabled=payload.memory_enabled, schedule=payload.schedule)
    obj.tools=payload.tools; obj.channels=payload.channels; obj.skills=payload.skills; obj.interaction_rules=payload.interaction_rules; obj.guardrails=payload.guardrails
    db.add(obj); db.commit(); db.refresh(obj); return obj

@router.put("/api/agents/{agent_id}", response_model=AgentOut)
def update_agent(agent_id: int, payload: AgentUpdate, db: Session = Depends(get_db)):
    obj = db.get(Agent, agent_id)
    if not obj: raise HTTPException(404, "Agent not found")
    data = payload.model_dump(exclude_unset=True)
    for k,v in data.items():
        if k in {"tools","channels","skills","interaction_rules","guardrails"}:
            setattr(obj,k,v)
        else:
            setattr(obj,k,v)
    db.commit(); db.refresh(obj); return obj

@router.delete("/api/agents/{agent_id}")
def delete_agent(agent_id: int, db: Session = Depends(get_db)):
    obj = db.get(Agent, agent_id)
    if not obj: raise HTTPException(404, "Agent not found")
    db.delete(obj); db.commit(); return {"deleted": True}

@router.get("/api/templates", response_model=list[TemplateOut])
def templates(db: Session = Depends(get_db)):
    return db.query(WorkflowTemplate).order_by(WorkflowTemplate.id).all()

@router.post("/api/workflows/run")
def run_workflow(payload: dict):
    db = SessionLocal()

    ex = Execution(
        template_key=payload.get("template_key"),
        input_text=payload.get("input_text"),
        status="queued"
    )

    db.add(ex)
    db.commit()
    db.refresh(ex)
    execution_id = ex.id
    db.close()
    threading.Thread(
        target=lambda: asyncio.run(run_execution(SessionLocal, execution_id)),
        daemon=True
    ).start()

    return ex
@router.get("/api/executions", response_model=list[ExecutionOut])
def executions(db: Session = Depends(get_db)):
    return db.query(Execution).order_by(Execution.id.desc()).limit(30).all()

@router.get("/api/executions/{execution_id}/messages", response_model=list[MessageOut])
def messages(execution_id: int, db: Session = Depends(get_db)):
    return db.query(Message).filter_by(execution_id=execution_id).order_by(Message.id).all()

@router.get("/api/executions/{execution_id}/logs", response_model=list[LogOut])
def logs(execution_id: int, db: Session = Depends(get_db)):
    return db.query(ExecutionLog).filter_by(execution_id=execution_id).order_by(ExecutionLog.id).all()
