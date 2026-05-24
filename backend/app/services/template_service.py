from sqlalchemy.orm import Session
from app.db.models import Agent, WorkflowTemplate
from app.core.config import settings

def seed(db: Session):
    agents = [
        dict(name="Coordinator", role="Workflow Orchestrator", system_prompt="Break enterprise tasks into clear agent steps, route work, and maintain execution context.", tools=["workflow_router","execution_manager"], channels=["telegram","web"], skills=["planning","routing"], guardrails={"max_iterations":4,"external_channel":"telegram"}),
        dict(name="Researcher", role="Intelligence Agent", system_prompt="Gather facts, identify technical considerations, and produce evidence-oriented findings.", tools=["web_search","retrieval_engine"], channels=["internal"], skills=["research","summarisation"], guardrails={"no_sensitive_data":True}),
        dict(name="Analyst", role="Risk Analyst", system_prompt="Convert findings into risk, impact, operational tradeoffs, and architecture recommendations.", tools=["risk_scoring","anomaly_detection"], channels=["internal"], skills=["risk_analysis","systems_thinking"], guardrails={"structured_output":True}),
        dict(name="Reviewer", role="Governance Reviewer", system_prompt="Review for accuracy, governance, compliance, missing risks, and clarity. If gaps exist, request refinement.", tools=["compliance_validator","quality_gate"], channels=["internal"], skills=["review","governance"], guardrails={"quality_gate":True}),
        dict(name="Writer", role="Report Generator", system_prompt="Prepare final executive-ready output with clear headings and action items.", tools=["report_generation"], channels=["internal"], skills=["writing","synthesis"], guardrails={"concise":True}),
    ]
    for a in agents:
        if not db.query(Agent).filter_by(name=a["name"]).first():
            obj = Agent(name=a["name"], role=a["role"], system_prompt=a["system_prompt"], model=settings.ollama_model, memory_enabled=True, schedule="manual")
            obj.tools=a["tools"]; obj.channels=a["channels"]; obj.skills=a["skills"]; obj.interaction_rules={"handoff":"async message persisted before next step"}; obj.guardrails=a["guardrails"]
            db.add(obj)

    templates = [
        dict(key="market_intelligence", name="Market Intelligence Review", description="Research, risk analysis, governance review, and final report.", definition={"agents":["Coordinator","Researcher","Analyst","Reviewer","Writer"], "edges":[["Coordinator","Researcher"],["Researcher","Analyst"],["Analyst","Reviewer"],["Reviewer","Writer"]], "conditions":{"Reviewer":"send_back_to_Analyst_if_quality_gap"}}),
        dict(key="content_governance", name="Content Governance Review", description="Checks technical accuracy, compliance, sensitive disclosure, and clarity.", definition={"agents":["Coordinator","Analyst","Reviewer","Writer"], "edges":[["Coordinator","Analyst"],["Analyst","Reviewer"],["Reviewer","Writer"]], "conditions":{"Reviewer":"approve_or_request_revision"}}),
        dict(key="incident_response", name="AI Incident Response", description="Multi-agent investigation of production incidents and recovery plans.", definition={"agents":["Coordinator","Researcher","Analyst","Reviewer","Writer"], "edges":[["Coordinator","Researcher"],["Researcher","Analyst"],["Analyst","Reviewer"],["Reviewer","Analyst"],["Reviewer","Writer"]], "feedback_loop":{"from":"Reviewer","to":"Analyst","max_retries":1}}),
    ]
    for t in templates:
        if not db.query(WorkflowTemplate).filter_by(key=t["key"]).first():
            obj = WorkflowTemplate(key=t["key"], name=t["name"], description=t["description"]); obj.definition=t["definition"]; db.add(obj)
    db.commit()
