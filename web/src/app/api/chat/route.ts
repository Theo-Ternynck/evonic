import { NextResponse } from 'next/server'

const API_BASE =
  process.env.API_PROXY_TARGET ||
  process.env.NEXT_PUBLIC_API_URL ||
  'http://127.0.0.1:8000'
const N8N_WEBHOOK_URL =
  process.env.N8N_WEBHOOK_URL ||
  'http://127.0.0.1:5678/webhook/evonic-agent-orchestration'
const USE_N8N_ORCHESTRATION = process.env.USE_N8N_ORCHESTRATION !== 'false'
const CHAT_RESULT_LIMIT = parsePositiveInteger(process.env.CHAT_RESULT_LIMIT, 50)
const CHAT_GRAPH_NODE_LIMIT = parsePositiveInteger(
  process.env.CHAT_GRAPH_NODE_LIMIT,
  CHAT_RESULT_LIMIT,
)

type ChatRequestBody = {
  message?: string
  session_id?: string
  mode?: string
  scenario?: unknown
}

function parsePositiveInteger(value: string | undefined, fallback: number) {
  const parsed = Number.parseInt(value ?? '', 10)
  return Number.isFinite(parsed) && parsed > 0 ? parsed : fallback
}

function mockResponse(message: string) {
  return {
    response:
      "Hello! I'm your Partner Discovery Co-Pilot.\n\n" +
      "The backend is not reachable right now. Please start it with:\n\n" +
      "  cd backend && source .venv/bin/activate\n" +
      "  uvicorn ai_orchestrator.main:app --reload --port 8000\n\n" +
      "Then add your OPENAI_API_KEY to backend/.env and try again.",
    session_id: 'offline',
    graph_data: null,
    candidates: [],
    intel: [],
    scenarios: null,
    phase: 'intake',
  }
}

function backendErrorResponse(detail: string) {
  return {
    response:
      "The backend is running, but the chat request failed.\n\n" +
      `Details: ${detail}\n\n` +
      "Please verify your OpenAI API key configuration in backend/.env.",
    session_id: 'error',
    graph_data: null,
    candidates: [],
    intel: [],
    scenarios: null,
    phase: 'intake',
  }
}

function limitResponseData(data: unknown) {
  if (!data || typeof data !== 'object') return data

  const response = data as {
    candidates?: unknown[]
    intel?: unknown[]
    graph_data?: {
      nodes?: Array<{ id?: string; score?: number }>
      edges?: Array<{ source?: string; target?: string }>
    } | null
  }

  if (Array.isArray(response.candidates)) {
    response.candidates = response.candidates.slice(0, CHAT_RESULT_LIMIT)
  }
  if (Array.isArray(response.intel)) {
    response.intel = response.intel.slice(0, CHAT_RESULT_LIMIT)
  }

  const graphData = response.graph_data
  if (!graphData || !Array.isArray(graphData.nodes)) return response

  const nodes = graphData.nodes
    .filter(node => (node.score ?? 0) > 20)
    .slice(0, CHAT_GRAPH_NODE_LIMIT)
  const nodeIds = new Set(nodes.map(node => node.id).filter(Boolean))
  const edges = Array.isArray(graphData.edges)
    ? graphData.edges.filter(edge => nodeIds.has(edge.source) && nodeIds.has(edge.target))
    : []

  response.graph_data = { ...graphData, nodes, edges }
  return response
}

function normalizeN8nResponse(data: unknown, fallbackSessionId?: string) {
  const payload = Array.isArray(data) ? data[0] : data
  if (!payload || typeof payload !== 'object') {
    throw new Error('n8n returned an empty response')
  }

  const response = payload as Record<string, unknown>
  if (typeof response.response !== 'string') {
    throw new Error('n8n response did not include a response string')
  }

  return limitResponseData({
    response: response.response,
    session_id:
      typeof response.session_id === 'string'
        ? response.session_id
        : fallbackSessionId || 'default',
    graph_data: response.graph_data ?? null,
    candidates: Array.isArray(response.candidates) ? response.candidates : [],
    intel: Array.isArray(response.intel) ? response.intel : [],
    scenarios: response.scenarios ?? null,
    phase: typeof response.phase === 'string' ? response.phase : 'search',
    execution_report: response.execution_report ?? null,
    n8n: response.n8n ?? null,
  })
}

async function postJsonWithTimeout(url: string, body: unknown, timeoutMs: number) {
  const controller = new AbortController()
  const timeout = setTimeout(() => controller.abort(), timeoutMs)
  try {
    return await fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'bypass-tunnel-reminder': 'true',
      },
      body: JSON.stringify(body),
      signal: controller.signal,
    })
  } finally {
    clearTimeout(timeout)
  }
}

export async function POST(request: Request) {
  const body = await request.json() as ChatRequestBody
  if (USE_N8N_ORCHESTRATION) {
    try {
      const res = await postJsonWithTimeout(N8N_WEBHOOK_URL, body, 360_000)
      const raw = await res.text()
      const data = raw ? JSON.parse(raw) as unknown : null

      if (res.ok) {
        return NextResponse.json(normalizeN8nResponse(data, body.session_id))
      }
    } catch {
      // Keep the UI usable if local n8n is not running or the webhook is inactive.
    }
  }

  try {
    const fallbackBody = { message: body.message, session_id: body.session_id }
    const res = await postJsonWithTimeout(`${API_BASE}/v1/chat`, fallbackBody, 360_000)

    const raw = await res.text()
    let data: unknown = null
    try {
      data = raw ? JSON.parse(raw) : null
    } catch {
      data = null
    }

    if (!res.ok) {
      const detail =
        (typeof data === 'object' &&
          data !== null &&
          'detail' in data &&
          typeof (data as { detail?: unknown }).detail === 'string' &&
          (data as { detail: string }).detail) ||
        `${res.status} ${res.statusText}`
      return NextResponse.json(backendErrorResponse(detail))
    }

    return NextResponse.json(limitResponseData(data))
  } catch {
    return NextResponse.json(mockResponse(body.message ?? ''))
  }
}
