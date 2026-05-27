import { NextResponse } from "next/server";

const BACKEND = process.env.API_PROXY_TARGET;

export async function proxyOrMock(
  request: Request,
  backendPath: string,
  mock: () => unknown | Promise<unknown>,
): Promise<NextResponse> {
  if (BACKEND) {
    try {
      const init: RequestInit = { method: request.method };
      if (request.method !== "GET" && request.method !== "HEAD") {
        init.body = await request.text();
        init.headers = { "Content-Type": "application/json" };
      }
      const res = await fetch(`${BACKEND}${backendPath}`, init);
      const data = await res.json();
      return NextResponse.json(data, { status: res.status });
    } catch {
      // fall through to mock if backend unreachable
    }
  }
  return NextResponse.json(await mock());
}
