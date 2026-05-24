import httpx
from app.core.config import settings


async def generate(agent_name: str, role: str, system_prompt: str, task: str, context: str = "") -> tuple[str, int]:
    if settings.mock_llm:
        text = f"[{agent_name}] Mock response for task: {task[:240]}\nContext used: {context[:240]}"
        return text, len(text.split())

    prompt = f"""
You are {agent_name}, acting as {role}.

System instructions:
{system_prompt}

Context from previous agents:
{context}

Task:
{task}

Return a concise, structured, enterprise-grade response.
Do not mention Ollama, local models, or implementation details.
"""

    base_url = settings.ollama_base_url.rstrip("/")
    model = settings.ollama_model.strip()

    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.2,
            "num_predict": 350
        }
    }

    try:
        async with httpx.AsyncClient(timeout=180) as client:
            res = await client.post(f"{base_url}/api/generate", json=payload)

            if res.status_code != 200:
                raise RuntimeError(f"Ollama returned {res.status_code}: {res.text}")

            data = res.json()
            output = data.get("response", "").strip()
            tokens = int(data.get("eval_count", 0) or len(output.split()))

            return output or "No response generated.", tokens

    except Exception as e:
        raise RuntimeError(
            f"Ollama runtime error using model='{model}' and base_url='{base_url}': {e}"
        )