import asyncio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.db.session import Base, engine, SessionLocal
from app.services.template_service import seed
from app.api.routes import router
from app.messaging.telegram import TelegramBridge
from app.db.models import Execution
from app.runtime.engine import run_execution

app = FastAPI(title="Yuno AI Agent Orchestration Platform", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[x.strip() for x in settings.cors_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)

async def run_from_telegram(text: str) -> str:
    db = SessionLocal()
    try:
        ex = Execution(template_key="market_intelligence", input_text=text, status="queued")
        db.add(ex); db.commit(); db.refresh(ex)
        await run_execution(SessionLocal, ex.id)
        db.refresh(ex)
        return ex.result[-3500:] or "Workflow completed. Open dashboard for full trace."
    finally:
        db.close()

@app.on_event("startup")
async def startup():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try: seed(db)
    finally: db.close()
    bridge = TelegramBridge(run_from_telegram)
    if settings.telegram_polling and settings.telegram_bot_token:
        asyncio.create_task(bridge.poll())
