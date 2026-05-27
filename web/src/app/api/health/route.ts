import { proxyOrMock } from "../_proxy";

export async function GET(request: Request) {
  return proxyOrMock(request, "/health", () => ({
    status: "ok",
    app: "ai-orchestrator",
    env: "vercel",
  }));
}
