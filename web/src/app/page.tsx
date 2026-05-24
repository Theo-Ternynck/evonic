"use client";

import { useCallback, useEffect, useState } from "react";
import {
  agentResult,
  api,
  type AgentStep,
  type Challenge,
  type Health,
  type PartnerScore,
  type Phase1Stats,
} from "@/lib/api";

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

export default function HomePage() {
  const [health, setHealth] = useState<Health | null>(null);
  const [stats, setStats] = useState<Phase1Stats | null>(null);
  const [challenges, setChallenges] = useState<Challenge[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const [agentResults, setAgentResults] = useState<AgentStep[] | null>(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [h, s, c] = await Promise.all([
        api.health(),
        api.phase1Stats(),
        api.challenges(),
      ]);
      setHealth(h);
      setStats(s);
      setChallenges(c);
      if (!selected && c.length > 0) setSelected(c[0].id);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load API");
    } finally {
      setLoading(false);
    }
  }, [selected]);

  useEffect(() => {
    void load();
  }, [load]);

  const runWorkflow = async () => {
    const challenge = challenges.find((c) => c.id === selected);
    if (!challenge) return;
    setRunning(true);
    setError(null);
    setAgentResults(null);
    try {
      const result = await api.runScenario({
        scenario_id: challenge.id,
        title: challenge.title,
        product_need: challenge.product_need,
        specifications: challenge.specifications,
      });
      setAgentResults(result.result.agent_results);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Scenario run failed");
    } finally {
      setRunning(false);
    }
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
          Phase 1 ingestion from seed data, then orchestrated agent workflow for
          demo challenges (partner match → landed cost → regulatory briefing →
          QA).
        </p>
        {health && (
          <p className="mt-3 text-sm text-slate-500">
            API: <span className="text-emerald-400">{health.status}</span> ·{" "}
            {health.app} · {health.env}
          </p>
        )}
      </header>

      {error && (
        <div className="mb-6 rounded-lg border border-red-800 bg-red-950/50 px-4 py-3 text-red-200">
          {error}
          <button
            type="button"
            onClick={() => void load()}
            className="ml-4 underline"
          >
            Retry
          </button>
        </div>
      )}

      <section className="mb-10">
        <h2 className="mb-4 text-lg font-semibold">Step 1 — Phase 1 market index</h2>
        {loading && !stats ? (
          <p className="text-slate-500">Loading ingestion stats…</p>
        ) : stats ? (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard label="Source sites" value={stats.source_sites} />
            <StatCard label="Companies" value={stats.companies} />
            <StatCard label="Ingredients" value={stats.ingredients} />
            <StatCard
              label="Certification links"
              value={stats.relationships}
            />
          </div>
        ) : null}
      </section>

      <section className="mb-10">
        <h2 className="mb-4 text-lg font-semibold">
          Step 2 — Demo challenge & agent workflow
        </h2>
        <div className="flex flex-col gap-4 lg:flex-row">
          <div className="flex-1 space-y-2">
            {challenges.map((c) => (
              <label
                key={c.id}
                className={`flex cursor-pointer gap-3 rounded-xl border p-4 transition ${
                  selected === c.id
                    ? "border-evonik-teal bg-slate-900"
                    : "border-slate-800 bg-slate-900/40 hover:border-slate-600"
                }`}
              >
                <input
                  type="radio"
                  name="challenge"
                  checked={selected === c.id}
                  onChange={() => setSelected(c.id)}
                  className="mt-1"
                />
                <div>
                  <p className="font-medium">{c.title}</p>
                  <p className="text-sm text-slate-400">{c.product_need}</p>
                </div>
              </label>
            ))}
          </div>
          <div className="lg:w-72">
            <button
              type="button"
              disabled={running || !selected}
              onClick={() => void runWorkflow()}
              className="w-full rounded-lg bg-evonik-purple px-4 py-3 font-medium text-white transition hover:bg-violet-700 disabled:opacity-50"
            >
              {running ? "Running agents…" : "Run full agent workflow"}
            </button>
          </div>
        </div>
      </section>

      {agentResults && (
        <>
          {(() => {
            const shortlist =
              (agentResult<{ shortlist: PartnerScore[] }>(
                agentResults,
                "partner_matching",
              )?.shortlist ?? []) as PartnerScore[];
            return shortlist.length > 0 ? (
              <section className="mb-10">
                <h2 className="mb-4 text-lg font-semibold">
                  Step 3 — Partner shortlist (top {shortlist.length})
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
                        <tr
                          key={row.company_name}
                          className="border-t border-slate-800"
                        >
                          <td className="px-4 py-2">{idx + 1}</td>
                          <td className="px-4 py-2 font-medium">
                            {row.company_name}
                          </td>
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
            ) : null;
          })()}

          {(() => {
            const options =
              agentResult<{ scenario_options: { name: string; setup_type: string; landed_cost_assumptions: string[] }[] }>(
                agentResults,
                "scenario_landed_cost",
              )?.scenario_options ?? [];
            return options.length > 0 ? (
              <section className="mb-10">
                <h2 className="mb-4 text-lg font-semibold">
                  Step 4 — Landed-cost scenarios
                </h2>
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
            ) : null;
          })()}

          {(() => {
            const briefing = agentResult<{
              summary: string;
              required_documents: string[];
              open_questions: string[];
            }>(agentResults, "regulatory_briefing");
            return briefing ? (
              <section className="mb-10">
                <h2 className="mb-4 text-lg font-semibold">
                  Step 5 — Regulatory briefing pack
                </h2>
                <p className="mb-3 text-slate-300">{briefing.summary}</p>
                <div className="grid gap-4 md:grid-cols-2">
                  <div>
                    <p className="text-xs uppercase text-slate-500">
                      Required documents
                    </p>
                    <ul className="mt-1 list-disc pl-4 text-sm text-slate-400">
                      {briefing.required_documents.map((d) => (
                        <li key={d}>{d}</li>
                      ))}
                    </ul>
                  </div>
                  <div>
                    <p className="text-xs uppercase text-slate-500">
                      Open questions
                    </p>
                    <ul className="mt-1 list-disc pl-4 text-sm text-slate-400">
                      {briefing.open_questions.map((q) => (
                        <li key={q}>{q}</li>
                      ))}
                    </ul>
                  </div>
                </div>
              </section>
            ) : null;
          })()}

          <section>
            <h2 className="mb-4 text-lg font-semibold">
              Agent pipeline detail
            </h2>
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
                    <div className="flex-1">
                      <p className="font-medium">{step.agent_name}</p>
                      <p className="text-sm text-slate-400">
                        {step.status} · confidence{" "}
                        {(step.confidence * 100).toFixed(0)}%
                      </p>
                    </div>
                  </div>
                  {step.next_actions.length > 0 && (
                    <ul className="mt-2 ml-11 list-disc text-sm text-slate-500">
                      {step.next_actions.map((a) => (
                        <li key={a}>{a}</li>
                      ))}
                    </ul>
                  )}
                </li>
              ))}
            </ol>
          </section>
        </>
      )}
    </main>
  );
}
