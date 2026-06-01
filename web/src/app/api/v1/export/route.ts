/**
 * Streaming proxy for the backend export endpoints.
 * The existing _proxy.ts helper only handles JSON; this one pipes raw bytes
 * so CSV / XLSX files download correctly.
 *
 * Routes:
 *   GET /api/v1/export/candidates?session_id=xxx&format=csv|json
 *   GET /api/v1/export/phase1?format=xlsx|csv|json
 *
 * The query param `endpoint` selects the backend path:
 *   /api/v1/export?endpoint=candidates&session_id=xxx&format=csv
 *   /api/v1/export?endpoint=phase1&format=xlsx
 */

const BACKEND =
  process.env.API_PROXY_TARGET ||
  process.env.NEXT_PUBLIC_API_URL ||
  'http://127.0.0.1:8000'

export async function GET(request: Request): Promise<Response> {
  const incoming = new URL(request.url)
  const endpoint = incoming.searchParams.get('endpoint') || 'phase1'

  // Build the backend URL, forwarding all params except 'endpoint'
  const backendUrl = new URL(`${BACKEND}/v1/export/${endpoint}`)
  incoming.searchParams.forEach((value, key) => {
    if (key !== 'endpoint') backendUrl.searchParams.set(key, value)
  })

  try {
    const res = await fetch(backendUrl.toString())
    if (!res.ok) {
      return new Response(`Backend error: ${res.status} ${res.statusText}`, {
        status: res.status,
      })
    }

    // Pipe the body and forward the relevant headers so the browser
    // triggers a native file-save dialog.
    return new Response(res.body, {
      status: 200,
      headers: {
        'Content-Type': res.headers.get('Content-Type') ?? 'application/octet-stream',
        'Content-Disposition':
          res.headers.get('Content-Disposition') ?? 'attachment; filename="export"',
        // Prevent Next.js from buffering the stream
        'Transfer-Encoding': 'chunked',
      },
    })
  } catch {
    return new Response('Export failed — backend is not reachable.', { status: 502 })
  }
}
