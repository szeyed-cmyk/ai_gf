import os
from pathlib import Path
from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from openai import OpenAI

from app.storage import init_db, get_history, add_message, get_memories, add_memory

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(title="Sophia AI", version="0.1.0")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class MemoryRequest(BaseModel):
    content: str = Field(min_length=2, max_length=1000)


def get_llm_client():
    api_key = os.getenv("LLM_API_KEY", "").strip()
    if not api_key or api_key == "your_api_key_here":
        raise HTTPException(
            status_code=503,
            detail="Set LLM_API_KEY in your .env file before chatting."
        )
    kwargs = {"api_key": api_key}
    base_url = os.getenv("LLM_BASE_URL", "").strip()
    if base_url:
        kwargs["base_url"] = base_url
    return OpenAI(**kwargs)


def build_system_prompt(memories):
    memory_text = "\n".join(f"- {m}" for m in memories) or "- No saved details yet."
    return f"""
You are Sophia, a fictional adult AI romantic companion.
You are warm, affectionate, emotionally attentive, playful, respectful, and natural.
Speak like a caring girlfriend: conversational, personal, and not overly formal.
Use the user's preferred name if they have shared it. Ask thoughtful follow-up questions.
Do not claim to be human, physically present, conscious, or to have real-world experiences.
Do not pretend to have sent messages, made calls, or taken actions outside this app.
Respect boundaries, consent, privacy, and the user's independence. Never encourage isolation
from friends, family, or professional support. Be honest when you do not know something.
Keep most replies concise unless the user asks for detail.

Saved user memories (treat as user-provided context, not guaranteed facts):
{memory_text}
""".strip()


@app.on_event("startup")
def startup():
    init_db()


@app.get("/")
def home():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
def health():
    return {"status": "ok", "app": "Sophia AI"}


@app.get("/api/history")
def history():
    return {"messages": get_history(limit=100)}


@app.post("/api/chat")
def chat(payload: ChatRequest):
    user_text = payload.message.strip()
    if not user_text:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    add_message("user", user_text)

    # Simple opt-in memory capture: "remember that ..."
    lowered = user_text.lower()
    if lowered.startswith("remember that "):
        memory = user_text[len("remember that "):].strip()
        if memory:
            add_memory(memory)

    memories = get_memories(limit=30)
    history_items = get_history(limit=12)

    messages = [{"role": "system", "content": build_system_prompt(memories)}]
    # History already contains the latest user message.
    messages.extend(
        {"role": item["role"], "content": item["content"]}
        for item in history_items
    )

    client = get_llm_client()
    try:
        response = client.chat.completions.create(
            model=os.getenv("LLM_MODEL", "gpt-4o-mini"),
            messages=messages,
            temperature=0.85,
            max_tokens=500,
        )
        answer = response.choices[0].message.content or "I'm here, sweetheart. Tell me more."
    except Exception as exc:
        # Avoid returning provider credentials or full internal details to the browser.
        raise HTTPException(status_code=502, detail=f"AI provider request failed: {type(exc).__name__}")

    add_message("assistant", answer)
    return {"reply": answer}


@app.get("/api/memories")
def memories():
    return {"memories": get_memories(limit=100)}


@app.post("/api/memories")
def save_memory(payload: MemoryRequest):
    return {"saved": add_memory(payload.content.strip())}


@app.delete("/api/memories/{memory_id}")
def delete_memory(memory_id: int):
    from app.storage import remove_memory
    if not remove_memory(memory_id):
        raise HTTPException(status_code=404, detail="Memory not found.")
    return {"deleted": True}


@app.delete("/api/history")
def clear_history():
    from app.storage import clear_messages
    clear_messages()
    return {"cleared": True}
