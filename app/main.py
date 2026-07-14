import logging
from pathlib import Path
from typing import Optional

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.graph import compiled_graph
from app.tools.schemas import TOOL_SCHEMAS

logging.basicConfig(level=logging.INFO)

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title="Smart Fridge Agent", version="0.1.0")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    response: str
    trace: list[str]
    guardrail_passed: bool
    guardrail_notes: Optional[str] = None
    shopping_list: list[str]
    reminder: Optional[dict] = None


@app.get("/")
async def ui():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/tools")
async def list_tools():
    return {"tools": TOOL_SCHEMAS}


@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    initial_state = {"user_query": req.message, "trace": []}
    result = await compiled_graph.ainvoke(initial_state)

    return ChatResponse(
        response=result.get("final_response", ""),
        trace=result.get("trace", []),
        guardrail_passed=result.get("guardrail_passed", False),
        guardrail_notes=result.get("guardrail_notes"),
        shopping_list=result.get("shopping_list", []),
        reminder=result.get("reminder"),
    )
