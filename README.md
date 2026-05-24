# Yuno AI Agent Orchestration Platform

A local-first AI agent orchestration platform for the Yuno AI Engineer challenge. It lets users configure agents, connect them into workflows, run real multi-agent executions through Ollama, monitor logs/messages, and optionally interact through Telegram.

## Architecture

```mermaid
flowchart LR
  UI[React + React Flow UI] --> API[FastAPI Backend]
  API --> DB[(SQLite Persistence)]
  API --> Runtime[Async Agent Runtime]
  Runtime --> Agents[Configurable Agents]
  Agents --> Ollama[Local Ollama LLM]
  Telegram[Telegram Bot] --> API
  Runtime --> Logs[Execution Logs + Messages]
  Logs --> DB
  DB --> UI
```

## Why this stack

- **Python + FastAPI**: simple production-style API layer, async-friendly, strong fit for AI systems.
- **Custom async runtime**: transparent orchestration, easier to explain tradeoffs, supports logs, feedback loops, and persisted messages.
- **Ollama**: free local LLM runtime; no paid API keys required.
- **SQLite**: local persistence with a single-command setup.
- **React + React Flow**: visual workflow graph, real-time monitoring, and agent control plane.
- **Telegram**: optional external conversational channel, satisfying human-agent interaction requirements.

## Features

- Agent CRUD: create, edit, delete, configure agents.
- Agent configuration: role, system prompt, model, tools, channels, schedule, skills, memory, rules, guardrails.
- 3 workflow templates: market intelligence, content governance, incident response.
- Visual workflow graph with status states.
- Conditions and feedback loop metadata; incident workflow supports reviewer-to-analyst refinement.
- Persistent executions, messages, and logs.
- Token tracking and local zero-cost execution.
- Optional Telegram polling bridge.
- Pytest coverage for health, CRUD, workflow creation.

## Run locally

### 1. Install Ollama

Download Ollama and then run:

```powershell
ollama pull phi3:mini
```

### 2. Start project

```powershell
cp .env.example .env
docker compose up --build
```

Open:

- Frontend: http://localhost:5173
- Backend docs: http://localhost:8000/docs

## Telegram setup

1. Create a Telegram bot with BotFather.
2. Put the token in `.env`:

```env
TELEGRAM_BOT_TOKEN=your_token_here
TELEGRAM_POLLING=true
```

3. Restart:

```powershell
docker compose down
docker compose up --build
```

Now send a message to the bot. The Coordinator agent will trigger the multi-agent workflow and return the final result.

## Run tests

```powershell
docker compose exec backend pytest
```

## Adding a new workflow template

Edit `backend/app/services/template_service.py` and add a new entry with:

- `key`
- `name`
- `description`
- `definition.agents`
- `definition.edges`
- optional `conditions` or `feedback_loop`

Restart the backend and the template appears in the UI.

## Adding a messaging channel

Create a new module under `backend/app/messaging/`, implement a polling/webhook client, and call `run_execution` or `run_from_telegram` style callback. Keep the channel isolated from core runtime logic.

## Demo script

1. Open the dashboard.
2. Show agent cards and create/edit one agent.
3. Select Incident Response workflow.
4. Run a payment-routing incident prompt.
5. Show graph status, progress bar, live logs, messages, and final output.
6. Open Telegram and send the same prompt to the bot if configured.
7. Explain local Ollama runtime, persistence, async execution, and feedback loop.
