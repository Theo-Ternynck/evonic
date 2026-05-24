"use client";

import { useCallback, useEffect, useState } from "react";
import { IntakeForm, type IntakeValues } from "@/components/IntakeForm";
import {
  agentResult,
  api,
  type AgentStep,
  type Challenge,
  type Health,
  type PartnerScore,
  type Phase1Stats,
  type SearchCriteria,
} from "@/lib/api";
import { toScenarioPayload } from "@/lib/criteria";

function StatCard({ label, value }: { label: string; value: number | string }) {
  return (
    <div className="rounded-xl border border-slate-700 bg-slate-900/80 p-4">
      <p className="text-xs uppercase tracking-wide text-slate-400">{label}</p>
      <p className="mt-1 text-2xl font-semibold text-evonik-teal">
        {typeof value === "number" ? value.toLocaleString() : value}
      </p>
    </div>
  );
}

type Phase = "intake" | "searching" | "results";

export default function HomePage() {
  const [phase, setPhase] = useState<Phase>("intake");
  const [health, setHealth] = useState<Health | null>(null);
  const [stats, setStats] = useState<Phase1Stats | null>(null);
  const [challenges, setChallenges] = useState<Challenge[]>([]);
  const [criteria, setCriteria] = useState<SearchCriteria | null>(null);
  const [searchKeywords, setSearchKeywords] = useState<string[]>([]);
  const [agentResults, setAgentResults] = useState<AgentStep[] | null>(null);
  const [apiError, setApiError] = useState<string | null>(null);

  useEffect(() => {
    void (async () => {
      try {
        const [h, c] = await Promise.all([api.health(), api.challenges()]);
        setHealth(h);
        setChallenges(c);
      } catch (e) {
        setApiError(e instanceof Error ? e.message : "API unavailable");
      }
    })();
  }, []);

  const startSearch = async (values: IntakeValues) => {
    setCriteria(values);
    setPhase("searching");
    setApiError(null);
    setAgentResults(null);
    setSearchKeywords([]);

    try {
      const payload = toScenarioPayload(values);
      const [s, result] = await Promise.all([
        api.phase1Stats(),
        api.runScenario(payload),
      ]);
      setStats(s);
      setAgentResults(result.result.agent_results as AgentStep[]);
      const partner = result.result.agent_results.find(
        (a) => a.agent_name === "partner_matching",
      );
      const kw = (partner?.result as { search_keywords?: string[] } | undefined)
        ?.search_keywords;
      if (kw) setSearchKeywords(kw);
      setPhase("results");
    } catch (e) {
      setApiError(e instanceof Error ? e.message : "Search failed");
      setPhase("intake");
    }
  };

  const resetSearch = () => {
    setPhase("intake");
    setCriteria(null);
    setAgentResults(null);
    setSearchKeywords([]);
    setApiError(null);
  };

  return (
    <main className="mx-auto max-w-6xl px-6 py-10">
      <header className="mb-10 border-b border-slate-800 pb-8">
        <p className="text-sm font-medium text-evonik-purple">
          Evonik Specialty Nutrition
        </p>
        <h1 className="mt-2 text-3xl font-bold tracking-tight">
          AI Orchestrator — Partner Discovery
        </h1>
        <p className="mt-2 max-w-2xl text-slate-400">
          Tell us what you need and your criteria — we search the market index and
          rank partners, scenarios, and regulatory evidence.
        </p>
        {health && (
          <p className="mt-3 text-sm text-slate-500">
            API: <span className="text-emerald-400">{health.status}</span> ·{" "}
            {health.app}
          </p>
        )}
      </header>

      {apiError && (
        <div className="mb-6 rounded-lg border border-red-800 bg-red-950/50 px-4 py-3 text-red-200">
          {apiError}
        </div>
      )}

      {phase === "intake" && (
        <IntakeForm
          challenges={challenges}
          submitting={false}
          onSubmit={(v) => void startSearch(v)}
        />
      )}

      {phase === "searching" && (
        <div className="rounded-xl border border-slate-700 bg-slate-900/80 p-12 text-center">
          <div className="mx-auto h-10 w-10 animate-spin rounded-full border-2 border-evonik-teal border-t-transparent" />
          <p className="mt-4 text-lg font-medium">Searching partners…</p>
          <p className="mt-2 text-sm text-slate-400">
            Matching your criteria against {stats?.companies ?? "1,700+"} companies
            in the Phase 1 index
          </p>
        </div>
      )}

      {phase === "results" && criteria && (
        <>
          <section className="mb-8 rounded-xl border border-slate-700 bg-slate-900/60 p-5">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <p className="text-xs uppercase text-slate-500">Your search</p>
                <h2 className="mt-1 text-xl font-semibold">{criteria.title}</h2>
                <p className="mt-2 text-slate-300">{criteria.product_need}</p>
              </div>
              <button
                type="button"
                onClick={resetSearch}
                className="rounded-lg border border-slate-600 px-4 py-2 text-sm hover:bg-slate-800"
              >
                New search
              </button>
            </div>
            {searchKeywords.length > 0 && (
              <p className="mt-3 text-sm text-slate-500">
                Keywords used:{" "}
                <span className="text-evonik-teal">
                  {searchKeywords.join(", ")}
                </span>
              </p>
            )}
          </section>

          {stats && (
            <section className="mb-10">
              <h2 className="mb-4 text-lg font-semibold">Market index searched</h2>
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                <StatCard label="Source sites" value={stats.source_sites} />
                <StatCard label="Companies" value={stats.companies} />
                <StatCard label="Ingredients" value={stats.ingredients} />
                <StatCard label="Certification links" value={stats.relationships} />
              </div>
            </section>
          )}

          <ResultsSections agentResults={agentResults} />
        </>
      )}
    </main>
  );
}

function ResultsSections({ agentResults }: { agentResults: AgentStep[] | null }) {
  if (!agentResults) return null;

  const shortlist =
    (agentResult<{ shortlist: PartnerScore[] }>(agentResults, "partner_matching")
      ?.shortlist ?? []) as PartnerScore[];

  const options =
    agentResult<{
      scenario_options: {
        name: string;
        setup_type: string;
        landed_cost_assumptions: string[];
      }[];
    }>(agentResults, "scenario_landed_cost")?.scenario_options ?? [];

  const briefing = agentResult<{
    summary: string;
    required_documents: string[];
    open_questions: string[];
  }>(agentResults, "regulatory_briefing");

  return (
    <>
      {shortlist.length > 0 ? (
        <section className="mb-10">
          <h2 className="mb-4 text-lg font-semibold">
            Partner shortlist (top {shortlist.length})
          </h2>
          <div className="overflow-x-auto rounded-xl border border-slate-800">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-900 text-slate-400">
                <tr>
                  <th className="px-4 py-2">#</th>
                  <th className="px-4 py-2">Company</th>
                  <th className="px-4 py-2">Score</th>
                  <th className="px-4 py-2">Rationale</th>
                </tr>
              </thead>
              <tbody>
                {shortlist.map((row, idx) => (
                  <tr key={row.company_name} className="border-t border-slate-800">
                    <td className="px-4 py-2">{idx + 1}</td>
                    <td className="px-4 py-2 font-medium">{row.company_name}</td>
                    <td className="px-4 py-2 text-evonik-teal">
                      {(row.score * 100).toFixed(0)}%
                    </td>
                    <td className="px-4 py-2 text-slate-400">
                      {row.rationale.join(" ")}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      ) : (
        <section className="mb-10 rounded-xl border border-amber-800/50 bg-amber-950/30 p-4 text-amber-100">
          No partners matched your criteria. Try broader product terms or fewer
          must-have constraints.
        </section>
      )}

      {options.length > 0 && (
        <section className="mb-10">
          <h2 className="mb-4 text-lg font-semibold">Landed-cost scenarios</h2>
          <div className="grid gap-3 md:grid-cols-2">
            {options.map((opt) => (
              <div
                key={opt.setup_type}
                className="rounded-xl border border-slate-800 bg-slate-900/60 p-4"
              >
                <p className="font-medium">{opt.name}</p>
                <p className="text-xs text-slate-500">{opt.setup_type}</p>
                <ul className="mt-2 list-disc pl-4 text-sm text-slate-400">
                  {opt.landed_cost_assumptions.map((a) => (
                    <li key={a}>{a}</li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </section>
      )}

      {briefing && (
        <section className="mb-10">
          <h2 className="mb-4 text-lg font-semibold">Regulatory briefing pack</h2>
          <p className="mb-3 text-slate-300">{briefing.summary}</p>
          <div className="grid gap-4 md:grid-cols-2">
            <div>
              <p className="text-xs uppercase text-slate-500">Required documents</p>
              <ul className="mt-1 list-disc pl-4 text-sm text-slate-400">
                {briefing.required_documents.map((d) => (
                  <li key={d}>{d}</li>
                ))}
              </ul>
            </div>
            <div>
              <p className="text-xs uppercase text-slate-500">Open questions</p>
              <ul className="mt-1 list-disc pl-4 text-sm text-slate-400">
                {briefing.open_questions.map((q) => (
                  <li key={q}>{q}</li>
                ))}
              </ul>
            </div>
          </div>
        </section>
      )}

      <section>
        <h2 className="mb-4 text-lg font-semibold">Agent pipeline</h2>
        <ol className="space-y-3">
          {agentResults.map((step, i) => (
            <li
              key={step.agent_name}
              className="rounded-xl border border-slate-800 bg-slate-900/60 p-4"
            >
              <div className="flex items-center gap-3">
                <span className="flex h-8 w-8 items-center justify-center rounded-full bg-slate-800 text-sm font-bold">
                  {i + 1}
                </span>
                <div>
                  <p className="font-medium">{step.agent_name}</p>
                  <p className="text-sm text-slate-400">
                    {step.status} · {(step.confidence * 100).toFixed(0)}%
                  </p>
                </div>
              </div>
            </li>
          ))}
        </ol>
      </section>
    </>
  );
}
