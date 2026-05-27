import { NextResponse } from 'next/server'

const API_BASE =
  process.env.API_PROXY_TARGET ||
  process.env.NEXT_PUBLIC_API_URL ||
  'http://127.0.0.1:8000'

export async function DELETE(
  _request: Request,
  { params }: { params: Promise<{ id: string }> },
) {
  const { id } = await params
  try {
    const res = await fetch(`${API_BASE}/v1/chat/session/${id}`, {
      method: 'DELETE',
      headers: {
        "Content-Type": "application/json",
        "bypass-tunnel-reminder": "true",
      },
    })
    const data = await res.json()
    return NextResponse.json(data)
  } catch {
    return NextResponse.json({ deleted: id })
  }
}
