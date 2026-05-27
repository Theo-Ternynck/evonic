const scenarios = [
  ['Scenario A', 'Supplier Alpha + EU Setup', 'EU-based production', '3 / 4 markets', '$1,820 /t', false],
  ['Scenario B', 'Supplier Beta + India Setup', 'India-based production', '4 / 4 markets', '$1,640 /t', true],
  ['Scenario C', 'Supplier Gamma + SA Setup', 'South Africa-based production', '2 / 4 markets', '$1,910 /t', false],
]

function Slider({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <div className="mb-2 flex justify-between text-sm">
        <span>{label}</span>
        <span>{value}</span>
      </div>
      <div className="h-2 rounded-full bg-gray-200">
        <div className="h-full rounded-full bg-[var(--evonik-purple)]" style={{ width: value }} />
      </div>
    </div>
  )
}

export default function ComparisonsPage() {
  return (
    <div className="grid grid-cols-[minmax(0,1fr)_320px] gap-6 p-8">
      <section className="space-y-6">
        <div className="flex items-start justify-between">
          <div>
            <p className="text-2xl text-[var(--text-secondary)]">←</p>
            <h2 className="text-2xl font-bold text-[var(--evonik-purple)]">
              Case 2 — Scenario builder
            </h2>
            <p className="mt-1 text-[var(--text-secondary)]">
              Compare partner and setup combinations to find the best fit for your goals.
            </p>
          </div>
          <div className="flex gap-4">
            <button className="rounded-lg border border-[var(--border)] bg-white px-5 py-3 font-semibold text-[var(--evonik-purple)]">ⓘ How it works</button>
            <button className="rounded-lg border border-[var(--border)] bg-white px-5 py-3 font-semibold text-[var(--evonik-purple)]">⌘ Share</button>
          </div>
        </div>

        <div className="rounded-xl border border-[var(--border)] bg-white p-5 shadow-sm">
          <div className="flex items-center gap-5">
            <span className="rounded bg-[var(--evonik-purple)] px-3 py-1 text-sm font-bold text-white">CASE 2</span>
            <h3 className="text-xl font-bold text-[var(--evonik-purple)]">Phytogenic / Eimeria</h3>
          </div>
          <div className="mt-4 flex gap-5 text-sm">
            <span>🌿 saponin-rich</span>
            <span>🌿 no pesticide contamination</span>
          </div>
          <p className="mt-5 text-xs font-bold uppercase text-[var(--evonik-purple)]">Target markets & volumes</p>
          <div className="mt-3 flex gap-3">
            {['🇺🇸 US 1000t', '🇪🇺 EU 500t', '🇮🇳 India 500t', '🇿🇦 South Africa 100t'].map(m => (
              <span key={m} className="rounded-lg border border-[var(--border)] bg-[var(--surface-muted)] px-4 py-3">{m}</span>
            ))}
          </div>
        </div>

        <div>
          <h3 className="text-lg font-bold text-[var(--evonik-purple)]">Scenario comparison</h3>
          <p className="text-sm text-[var(--text-secondary)]">Adjust optimization weights to see how rankings change.</p>
        </div>

        <div className="rounded-xl border border-[var(--border)] bg-white p-5 shadow-sm">
          <p className="font-bold">Optimization weights ⓘ</p>
          <div className="mt-4 grid grid-cols-4 gap-8">
            <Slider label="Cost" value="35%" />
            <Slider label="Speed" value="20%" />
            <Slider label="Risk" value="25%" />
            <Slider label="Compliance" value="20%" />
          </div>
        </div>

        <div className="grid grid-cols-3 gap-5">
          {scenarios.map(scenario => (
            <article
              key={scenario[0] as string}
              className={`rounded-xl border bg-white p-5 shadow-sm ${
                scenario[5] ? 'border-[var(--evonik-purple)] ring-1 ring-[var(--evonik-purple)]' : 'border-[var(--border)]'
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="rounded bg-[var(--evonik-purple)] px-2 py-1 text-xs font-bold uppercase text-white">{scenario[0]}</span>
                {scenario[5] && <span className="rounded bg-green-100 px-2 py-1 text-xs font-bold text-green-700">Recommended</span>}
              </div>
              <h4 className="mt-4 font-bold">{scenario[1]}</h4>
              <span className="mt-3 inline-block rounded-full bg-[#F8EAF8] px-3 py-1 text-sm text-[var(--evonik-purple)]">{scenario[2]}</span>
              <div className="mt-5 space-y-4 text-sm">
                <Slider label="Quality confidence" value={scenario[5] ? '90%' : '70%'} />
                <Slider label="Regulatory feasibility" value={scenario[5] ? '92%' : '74%'} />
                <div className="flex justify-between">
                  <span>Landed cost proxy</span>
                  <strong>{scenario[4]}</strong>
                </div>
                <div className="flex justify-between">
                  <span>Market coverage</span>
                  <strong>{scenario[3]}</strong>
                </div>
              </div>
              <button className={`mt-6 h-12 w-full rounded-lg font-bold ${scenario[5] ? 'bg-[var(--evonik-purple)] text-white' : 'border border-[var(--evonik-purple)] text-[var(--evonik-purple)]'}`}>
                View details ›
              </button>
            </article>
          ))}
        </div>
      </section>

      <aside className="space-y-5">
        <div className="rounded-xl border border-[var(--border)] bg-white p-6 shadow-sm">
          <h3 className="text-xl font-bold text-[var(--evonik-purple)]">✦ AI insight</h3>
          <div className="mt-6 rounded-lg border border-[#EACBEB] bg-[#FFF8FF] p-5 text-lg font-bold leading-8 text-[var(--evonik-purple)]">
            Scenario B offers the best balance of quality confidence and market coverage.
          </div>
          <p className="mt-6 leading-7 text-[var(--text-secondary)]">
            It delivers full market coverage with high regulatory feasibility and the lowest
            landed cost proxy.
          </p>
          <h4 className="mt-8 font-bold text-[var(--evonik-purple)]">Key drivers</h4>
          <div className="mt-4 space-y-5 text-sm text-[var(--text-secondary)]">
            <p>⚙ India setup reduces transport costs to key markets.</p>
            <p>▱ Strong regulatory alignment across all target markets.</p>
            <p>▤ Diverse supplier mix balances quality and supply security.</p>
          </div>
          <button className="mt-8 h-12 rounded-lg border border-[var(--evonik-purple)] px-6 font-bold text-[var(--evonik-purple)]">
            Run sensitivity analysis
          </button>
        </div>
      </aside>
    </div>
  )
}
