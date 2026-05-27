import { NextResponse } from 'next/server'

const API_BASE =
  process.env.API_PROXY_TARGET ||
  process.env.NEXT_PUBLIC_API_URL ||
  'http://127.0.0.1:8000'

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

function trimGraphData(data: unknown) {
  if (
    !data ||
    typeof data !== 'object' ||
    !('graph_data' in data) ||
    !(data as { graph_data?: unknown }).graph_data
  ) {
    return data
  }

  const response = data as {
    graph_data?: {
      nodes?: Array<{ id?: string; score?: number }>
      edges?: Array<{ source?: string; target?: string }>
    }
  }
  const graphData = response.graph_data
  if (!graphData || !Array.isArray(graphData.nodes)) return data

  const nodes = graphData.nodes.filter(node => (node.score ?? 0) > 20)
  const nodeIds = new Set(nodes.map(node => node.id).filter(Boolean))
  const edges = Array.isArray(graphData.edges)
    ? graphData.edges.filter(edge => nodeIds.has(edge.source) && nodeIds.has(edge.target))
    : []

  response.graph_data = { ...graphData, nodes, edges }
  return response
}

export async function POST(request: Request) {
  const body = await request.json() as { message?: string; session_id?: string }
  try {
    const res = await fetch(`${API_BASE}/v1/chat`, {
      method: 'POST',
      headers: {
        "Content-Type": "application/json",
        "bypass-tunnel-reminder": "true",
      },
      body: JSON.stringify(body),
    })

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

    return NextResponse.json(trimGraphData(data))
  } catch {
    return NextResponse.json(mockResponse(body.message ?? ''))
  }
}
