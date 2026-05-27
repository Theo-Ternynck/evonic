import { NextResponse } from 'next/server'

const BACKEND =
  process.env.NEXT_PUBLIC_API_URL ??
  process.env.API_PROXY_TARGET ??
  'http://127.0.0.1:8002'

function mockResponse(message: string) {
  return {
    response:
      "Hello! I'm your Partner Discovery Co-Pilot.\n\n" +
      "The backend is not reachable right now. Please start it with:\n\n" +
      "  cd backend && source .venv/bin/activate\n" +
      "  uvicorn ai_orchestrator.main:app --reload --port 8002\n\n" +
      "Then add your OPENAI_API_KEY to backend/.env and try again.",
    session_id: 'offline',
    graph_data: null,
    candidates: [],
    intel: [],
    scenarios: null,
    phase: 'intake',
  }
}

export async function POST(request: Request) {
  const body = await request.json() as { message?: string; session_id?: string }
  try {
    const res = await fetch(`${BACKEND}/v1/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    })
    const data = await res.json()
    return NextResponse.json(data, { status: res.status })
  } catch {
    return NextResponse.json(mockResponse(body.message ?? ''))
  }
}
