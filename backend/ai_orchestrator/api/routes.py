import asyncio
import json
import re
import time
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Optional

import yaml
from fastapi import APIRouter
from pydantic import BaseModel, Field

from ai_orchestrator.agents.base import AgentContext
from ai_orchestrator.agents.orchestrator import SupervisorOrchestrator
from ai_orchestrator.agents.partner_matching import PartnerMatchingAgent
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


def _step_result(agent_results: List[dict], agent_name: str) -> dict:
    for step in agent_results:
        if step.get("agent_name") == agent_name:
            return step.get("result", {}) or {}
    return {}


SEARCH_TRIGGERS = [
    "challenge 1",
    "challenge 2",
    "bonus",
    "tributyrin",
    "phytogenic",
    "supplier",
    "find",
    "search",
    "looking for",
    "need a",
]

GRAPH_NODE_EXTRA_FIELDS = [
    "lat",
    "lng",
    "website_url",
    "product_url",
    "product_local_name",
    "exclusivity_candidate",
    "production_capacity_tons_year",
]


def _ensure_graph_node_fields(graph_data: Optional[dict]) -> Optional[dict]:
    if not graph_data:
        return graph_data
    for node in graph_data.get("nodes", []):
        for field in GRAPH_NODE_EXTRA_FIELDS:
            node.setdefault(field, None)
    return graph_data


async def _local_partner_result(message: str, session_id: str) -> dict:
    scenario = ScenarioRequest(
        scenario_id=f"chat-{session_id}",
        title="Chat partner search",
        product_need=message,
    )
    partner_context = AgentContext({
        "product_need": message,
        "skip_live_enrichment": True,
    })
    partner_result = await PartnerMatchingAgent().run(scenario, partner_context)
    return partner_result.result


async def _run_live_enrichment(message: str, session_id: str) -> None:
    try:
        scenario = ScenarioRequest(
            scenario_id=f"chat_{int(time.time())}",
            title=f"Chat search: {message[:48]}",
            product_need=message,
            specifications=[],
            constraints=[],
        )
        orchestrator = SupervisorOrchestrator()
        orchestrator_result = await asyncio.wait_for(
            orchestrator.run(scenario, AgentContext()),
            timeout=2.0,
        )
        agent_results = orchestrator_result.result.get("agent_results", [])
        matching_result = _step_result(agent_results, "partner_matching")
        graph_data = _ensure_graph_node_fields(matching_result.get("graph_data"))
        if graph_data:
            _graph_store[session_id] = graph_data
        if matching_result.get("candidates"):
            _sessions[session_id]["candidates"] = matching_result.get("candidates", [])
            _sessions[session_id]["intel"] = matching_result.get("intel", [])
    except Exception:
        return


@router.post("/chat")
async def chat(request: ChatRequest) -> dict:
    session_id = request.session_id
    message = request.message

    system_prompt_path = (
        Path(__file__).resolve().parents[1] / "prompts" / "partner_discovery_agent.txt"
    )
    system_prompt = (
        system_prompt_path.read_text(encoding="utf-8")
        if system_prompt_path.exists()
        else ""
    )

    history: list = _sessions[session_id]["messages"]

    # chat_with_agent is synchronous; keep it bounded so the demo response
    # always returns local search results even if OpenAI is slow.
    try:
        response_text = await asyncio.wait_for(
            asyncio.to_thread(
                chat_with_agent,
                message=message,
                history=history,
                system_prompt=system_prompt,
            ),
            timeout=2.0,
        )
    except asyncio.TimeoutError:
        response_text = (
            "I found local FAMIQS partner candidates. Live enrichment is running "
            "separately and will not block this response."
        )
    except Exception as exc:
        err_msg = str(exc)
        if "429" in err_msg or "quota" in err_msg.lower() or "rate" in err_msg.lower():
            user_msg = (
                "OpenAI quota exceeded. The API key has run out of credits. "
                "Please update OPENAI_API_KEY in backend/.env and restart the server."
            )
        elif "401" in err_msg or "invalid_api_key" in err_msg.lower():
            user_msg = (
                "Invalid OpenAI API key. Please update OPENAI_API_KEY in "
                "backend/.env and restart."
            )
        else:
            user_msg = f"LLM error: {err_msg[:200]}"
        return {
            "response": user_msg,
            "session_id": session_id,
            "graph_data": None,
            "candidates": [],
            "intel": [],
            "scenarios": None,
            "phase": "intake",
        }

    # Persist the exchange
    history.append({"role": "user", "content": message})
    history.append({"role": "assistant", "content": response_text})

    # Run real backend search pipeline and return execution evidence.
    # Never crash /v1/chat if orchestration fails.
    matching_result: dict = {}
    execution_report = {
        "real_search_executed": False,
        "seed_source_count": 0,
        "sources_crawled": 0,
        "forum_companies_found": 0,
        "search_sources_used": [],
        "total_found": 0,
        "open_for_partnership": 0,
        "candidate_count": 0,
        "intel_count": 0,
        "error": None,
    }
    try:
        matching_result = await asyncio.wait_for(
            _local_partner_result(message, session_id),
            timeout=6.0,
        )
        asyncio.create_task(_run_live_enrichment(message, session_id))
        execution_report = {
            "real_search_executed": True,
            "seed_source_count": 0,
            "sources_crawled": 0,
            "forum_companies_found": 0,
            "search_sources_used": matching_result.get("search_sources_used", []),
            "total_found": matching_result.get("total_found", 0),
            "open_for_partnership": matching_result.get("open_for_partnership", 0),
            "candidate_count": len(matching_result.get("candidates", [])),
            "intel_count": len(matching_result.get("intel", [])),
            "error": "Live enrichment running in background.",
        }
    except asyncio.TimeoutError:
        execution_report["error"] = "Live enrichment timed out; returned local FAMIQS data."
        try:
            matching_result = await asyncio.wait_for(
                _local_partner_result(message, session_id),
                timeout=6.0,
            )
            execution_report.update({
                "real_search_executed": True,
                "search_sources_used": matching_result.get("search_sources_used", []),
                "total_found": matching_result.get("total_found", 0),
                "open_for_partnership": matching_result.get("open_for_partnership", 0),
                "candidate_count": len(matching_result.get("candidates", [])),
                "intel_count": len(matching_result.get("intel", [])),
            })
        except Exception as exc:
            execution_report["error"] = str(exc)
    except Exception as exc:
        execution_report["error"] = str(exc)

    # Attach objective execution status so the UI/chat cannot imply work that
    # did not actually happen.
    if execution_report["real_search_executed"]:
        response_text = (
            f"{response_text}\n\n"
            f"[Execution summary] "
            f"sources_crawled={execution_report['sources_crawled']}, "
            f"forum_companies_found={execution_report['forum_companies_found']}, "
            f"candidates={execution_report['candidate_count']}, "
            f"intel={execution_report['intel_count']}, "
            f"open_for_partnership={execution_report['open_for_partnership']}."
        )
    else:
        response_text = (
            f"{response_text}\n\n"
            f"[Execution summary] search pipeline failed: {execution_report['error']}"
        )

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

    candidates = _sessions[session_id].get("candidates", [])
    intel = _sessions[session_id].get("intel", [])
    is_search = (
        any(trigger in message.lower() for trigger in SEARCH_TRIGGERS)
        and not matching_result.get("candidates")
    )
    if is_search:
        partner_data = await asyncio.wait_for(
            _local_partner_result(message, session_id),
            timeout=6.0,
        )
        candidates = partner_data.get("candidates", [])
        intel = partner_data.get("intel", [])
        graph_data = partner_data.get("graph_data", graph_data)

        _sessions[session_id]["candidates"] = candidates
        _sessions[session_id]["intel"] = intel
        if graph_data:
            _graph_store[session_id] = graph_data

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

    resolved_graph_data = _ensure_graph_node_fields(
        graph_data or matching_result.get("graph_data")
    )
    if resolved_graph_data:
        _graph_store[session_id] = resolved_graph_data

    return {
        "response": response_text,
        "session_id": session_id,
        "graph_data": resolved_graph_data,
        "candidates": matching_result.get("candidates", []) or candidates,
        "intel": matching_result.get("intel", []) or intel,
        "scenarios": None,
        "phase": phase,
        "execution_report": execution_report,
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
