import { proxyOrMock } from "../../../_proxy";

export async function GET(request: Request) {
  return proxyOrMock(request, "/v1/phase1/stats", () => ({
    source_sites: 79,
    companies: 1769,
    ingredients: 7341,
    relationships: 33012,
  }));
}
