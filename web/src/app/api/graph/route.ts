import { NextRequest, NextResponse } from 'next/server'

const API_BASE =
  process.env.API_PROXY_TARGET ||
  process.env.NEXT_PUBLIC_API_URL ||
  'http://127.0.0.1:8000'

export async function GET(request: NextRequest) {
  const sessionId = request.nextUrl.searchParams.get('session_id') ?? 'default'
  try {
    const res = await fetch(`${API_BASE}/v1/graph?session_id=${sessionId}`, {
      headers: {
        "Content-Type": "application/json",
        "bypass-tunnel-reminder": "true",
      },
    })
    const data = await res.json()
    return NextResponse.json(data)
  } catch {
    return NextResponse.json({ nodes: [], edges: [] })
  }
}
