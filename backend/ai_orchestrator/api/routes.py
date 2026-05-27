import json
import re
import time
from collections import defaultdict
from pathlib import Path

import yaml
from fastapi import APIRouter
from pydantic import BaseModel, Field

from ai_orchestrator.agents.base import AgentContext
from ai_orchestrator.agents.orchestrator import SupervisorOrchestrator
from ai_orchestrator.classify import chat_with_agent
from ai_orchestrator.config import get_settings
from ai_orchestrator.domain import AgentResult, Phase1IngestionSummary, ScenarioRequest
from ai_orchestrator.pipelines.ingestion import IngestionPipeline

_DEFAULT_EXCEL_PATH = (
    Path(__file__).resolve().parents[2] / "Data_Sources.xlsx"
)

router = APIRouter(prefix="/v1")
_CONFIG_DIR = Path(__file__).resolve().parents[2] / "config"

# In-memory session store (Redis in production)
_sessions: dict = defaultdict(lambda: {
    "messages": [],
    "graph_data": None,
    "candidates": [],
    "intel": [],
    "created_at": time.time(),
})
_graph_store: dict = {}


# ── Existing endpoints ────────────────────────────────────────────────────────

@router.get("/challenges")
async def list_challenges() -> dict:
    path = _CONFIG_DIR / "demo_challenges.yaml"
    with path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


@router.get("/phase1/stats", response_model=Phase1IngestionSummary)
async def phase1_stats() -> Phase1IngestionSummary:
    pipeline = IngestionPipeline()
    dataset = pipeline.build_dataset_from_excel(excel_path=_DEFAULT_EXCEL_PATH)
    return pipeline.run_phase1(dataset, get_settings(), dry_run=True)


@router.post("/scenarios/run", response_model=AgentResult)
async def run_scenario(request: ScenarioRequest) -> AgentResult:
    orchestrator = SupervisorOrchestrator()
    return await orchestrator.run(request, AgentContext())


class Phase1IngestionRequest(BaseModel):
    excel_path: str = Field(default=str(_DEFAULT_EXCEL_PATH))
    news_sites_sheet: str = "News sites"
    famiqs_sheet: str = "FAMIQS-Export"
    dry_run: bool = False
    write_postgres: bool = True
    write_neo4j: bool = True
    write_qdrant: bool = True


@router.post("/ingestion/phase1", response_model=Phase1IngestionSummary)
async def ingest_phase1(request: Phase1IngestionRequest) -> Phase1IngestionSummary:
    pipeline = IngestionPipeline()
    dataset = pipeline.build_dataset_from_excel(
        excel_path=Path(request.excel_path),
        news_sites_sheet=request.news_sites_sheet,
        famiqs_sheet=request.famiqs_sheet,
    )
    return pipeline.run_phase1(
        dataset,
        get_settings(),
        dry_run=request.dry_run,
        write_postgres=request.write_postgres,
        write_neo4j=request.write_neo4j,
        write_qdrant=request.write_qdrant,
    )


# ── Chat endpoint ─────────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    message: str
    session_id: str = "default"


@router.post("/chat")
async def chat(request: ChatRequest) -> dict:
    session_id = request.session_id
    message = request.message

    system_prompt_path = Path(__file__).resolve().parents[1] / "prompts" / "partner_discovery_agent.txt"
    system_prompt = system_prompt_path.read_text(encoding="utf-8") if system_prompt_path.exists() else ""

    history: list = _sessions[session_id]["messages"]

    # chat_with_agent is synchronous; fine for MVP (short sessions)
    response_text = chat_with_agent(
        message=message,
        history=history,
        system_prompt=system_prompt,
    )

    # Persist the exchange
    history.append({"role": "user", "content": message})
    history.append({"role": "assistant", "content": response_text})

    # Extract <GRAPH_DATA> block if present
    graph_data = None
    match = re.search(r"<GRAPH_DATA>(.*?)</GRAPH_DATA>", response_text, re.DOTALL)
    if match:
        try:
            graph_data = json.loads(match.group(1).strip())
            _graph_store[session_id] = graph_data
            response_text = response_text.replace(match.group(0), "").strip()
        except json.JSONDecodeError:
            pass

    # Detect conversation phase
    lower = response_text.lower()
    phase = "intake"
    if any(w in lower for w in ["searching", "checking forums", "found"]):
        phase = "search"
    if "partnership candidates" in lower:
        phase = "results"
    if "scenario" in lower and "landed cost" in lower:
        phase = "scenarios"
    if "regulatory" in lower and "hs code" in lower:
        phase = "briefing"

    return {
        "response": response_text,
        "session_id": session_id,
        "graph_data": graph_data,
        "candidates": _sessions[session_id].get("candidates", []),
        "intel": _sessions[session_id].get("intel", []),
        "scenarios": None,
        "phase": phase,
    }


# ── Graph endpoint ────────────────────────────────────────────────────────────

@router.get("/graph")
async def get_graph(session_id: str = "default") -> dict:
    return _graph_store.get(session_id, {"nodes": [], "edges": []})


# ── Session management ────────────────────────────────────────────────────────

@router.delete("/chat/session/{session_id}")
async def delete_session(session_id: str) -> dict:
    _sessions.pop(session_id, None)
    _graph_store.pop(session_id, None)
    return {"deleted": session_id}
