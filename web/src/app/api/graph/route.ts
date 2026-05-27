import { NextRequest, NextResponse } from 'next/server'

const BACKEND =
  process.env.NEXT_PUBLIC_API_URL ??
  process.env.API_PROXY_TARGET ??
  'http://127.0.0.1:8000'

export async function GET(request: NextRequest) {
  const sessionId = request.nextUrl.searchParams.get('session_id') ?? 'default'
  try {
    const res = await fetch(`${BACKEND}/v1/graph?session_id=${sessionId}`)
    const data = await res.json()
    return NextResponse.json(data)
  } catch {
    return NextResponse.json({ nodes: [], edges: [] })
  }
}
