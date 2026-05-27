import { NextResponse } from 'next/server'

const BACKEND =
  process.env.NEXT_PUBLIC_API_URL ??
  process.env.API_PROXY_TARGET ??
  'http://127.0.0.1:8000'

export async function DELETE(
  _request: Request,
  { params }: { params: Promise<{ id: string }> },
) {
  const { id } = await params
  try {
    const res = await fetch(`${BACKEND}/v1/chat/session/${id}`, { method: 'DELETE' })
    const data = await res.json()
    return NextResponse.json(data)
  } catch {
    return NextResponse.json({ deleted: id })
  }
}
