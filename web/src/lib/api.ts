const API_BASE =
  typeof window !== "undefined"
    ? "/api"
    : process.env.API_PROXY_TARGET ?? "http://127.0.0.1:8000";

export type Health = { status: string; app: string; env: string };

export type Phase1Stats = {
  source_sites: number;
  companies: number;
  ingredients: number;
  relationships: number;
};

export type Challenge = {
  id: string;
  title: string;
  product_need: string;
  specifications?: string[];
  distribution?: Record<string, number>;
};

/** Raw form values from the intake step */
export type SearchCriteria = {
  title: string;
  product_need: string;
  specifications: string;
  target_species: string;
  target_markets: string;
  constraints: string;
};

export type ScenarioPayload = {
  scenario_id: string;
  title: string;
  product_need: string;
  specifications?: string[];
  target_species?: string;
  target_markets?: { country_or_region: string; tons_per_year: number }[];
  constraints?: string[];
};

export type PartnerScore = {
  company_name: string;
  score: number;
  rationale: string[];
  risks: string[];
  missing_data: string[];
};

export type AgentStep = {
  agent_name: string;
  status: string;
  confidence: number;
  next_actions: string[];
  result?: Record<string, unknown>;
};

export type ScenarioRun = {
  status: string;
  result: {
    scenario_id: string;
    agent_results: AgentStep[];
  };
};

async function fetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
  });
  if (!res.ok) {
    throw new Error(`${res.status} ${res.statusText}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => fetchJson<Health>("/health"),
  phase1Stats: () => fetchJson<Phase1Stats>("/v1/phase1/stats"),
  challenges: () =>
    fetchJson<{ challenges: Challenge[] }>("/v1/challenges").then(
      (d) => d.challenges,
    ),
  runScenario: (body: ScenarioPayload) =>
    fetchJson<ScenarioRun>("/v1/scenarios/run", {
      method: "POST",
      body: JSON.stringify(body),
    }),
};

export function agentResult<T extends Record<string, unknown>>(
  steps: AgentStep[] | null,
  name: string,
): T | null {
  const step = steps?.find((s) => s.agent_name === name);
  return (step?.result as T) ?? null;
}
