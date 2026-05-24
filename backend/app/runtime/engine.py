import asyncio
from datetime import datetime
from sqlalchemy.orm import Session
from app.db.models import Agent, WorkflowTemplate, Execution, Message, ExecutionLog
from app.services.llm_service import generate

def log(db: Session, execution_id: int, event: str, detail: str):
    db.add(ExecutionLog(execution_id=execution_id, event=event, detail=detail))
    db.commit()

def msg(db: Session, execution_id: int, sender: str, receiver: str, content: str):
    db.add(Message(execution_id=execution_id, sender=sender, receiver=receiver, content=content))
    db.commit()

async def run_execution(db_factory, execution_id: int):
    db: Session = db_factory()
    try:
        ex = db.get(Execution, execution_id)
        template = db.query(WorkflowTemplate).filter_by(key=ex.template_key).first()
        if not template:
            ex.status = "failed"; ex.result = "Template not found"; db.commit(); return
        definition = template.definition
        agent_names = definition.get("agents", [])
        context = f"User request: {ex.input_text}"
        total_tokens = 0
        log(db, execution_id, "workflow_started", f"{template.name} started")
        ex.status = "running"; db.commit()

        retry_used = False
        for name in agent_names:
            agent = db.query(Agent).filter_by(name=name).first()
            if not agent:
                continue
            log(db, execution_id, "agent_started", f"{name} started processing")
            task = f"Process this workflow stage for the user request. Stage agent: {name}. Original request: {ex.input_text}"
            try:
                output, tokens = await generate(agent.name, agent.role, agent.system_prompt, task, context)
            except Exception as e:
                output = f"Runtime connection issue: {str(e)}. Check Ollama model and OLLAMA_BASE_URL."
                log(db, execution_id, "agent_error", f"{name}: {str(e)}")
            total_tokens += tokens if 'tokens' in locals() else 0
            msg(db, execution_id, name, "runtime", output)
            context += f"\n\n{name} output:\n{output}"
            log(db, execution_id, "agent_completed", f"{name} completed processing")

            # simple feedback loop: if Reviewer sees very short context/result, ask Analyst to refine once
            if name == "Reviewer" and definition.get("feedback_loop") and not retry_used and len(output) < 250:
                retry_used = True
                analyst = db.query(Agent).filter_by(name="Analyst").first()
                if analyst:
                    log(db, execution_id, "feedback_loop", "Reviewer requested Analyst refinement")
                    refinement, tk = await generate("Analyst", analyst.role, analyst.system_prompt, "Refine the analysis based on reviewer concerns. Make it more complete and actionable.", context)
                    total_tokens += tk
                    msg(db, execution_id, "Reviewer", "Analyst", "Revision requested due to quality gate.")
                    msg(db, execution_id, "Analyst", "Reviewer", refinement)
                    context += f"\n\nAnalyst refinement:\n{refinement}"

            await asyncio.sleep(0.1)

        ex.status = "completed"
        ex.result = context[-7000:]
        ex.token_count = total_tokens
        ex.cost_estimate = 0.0
        ex.completed_at = datetime.utcnow()
        db.commit()
        log(db, execution_id, "workflow_completed", "Workflow completed successfully")
    except Exception as e:
        ex = db.get(Execution, execution_id)
        if ex:
            ex.status = "failed"; ex.result = str(e); db.commit()
        log(db, execution_id, "workflow_failed", str(e))
    finally:
        db.close()
