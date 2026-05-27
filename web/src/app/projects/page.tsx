const steps = ['Product spec', 'Markets & volumes', 'Partnership model', 'Priorities']

function SummaryCard({ title, spec, volume }: { title: string; spec: string; volume: string }) {
  return (
    <div className="rounded-xl border border-[var(--border)] bg-white p-5 shadow-sm">
      <div className="flex items-center justify-between">
        <h4 className="font-bold text-[var(--evonik-purple)]">{title}</h4>
        <span>⌄</span>
      </div>
      {[
        ['Product type', 'Active ingredient'],
        ['Specification', spec],
        ['Target countries', '🇺🇸 US, 🇪🇺 EU, 🇮🇳 India, South Africa'],
        ['Annual volume', volume],
        ['Preferred setup', 'Trading good'],
        ['Optimization goal', 'Fastest launch'],
      ].map(row => (
        <div key={row[0]} className="mt-4 flex justify-between border-b border-[var(--border)] pb-3 text-sm last:border-b-0">
          <span className="text-[var(--text-secondary)]">{row[0]}</span>
          <strong className="max-w-[160px] text-right">{row[1]}</strong>
        </div>
      ))}
    </div>
  )
}

export default function ProjectsPage() {
  return (
    <div className="grid grid-cols-[minmax(0,1fr)_350px] gap-6 p-8">
      <section className="space-y-6">
        <h2 className="text-2xl font-bold text-[var(--evonik-purple)]">Case setup</h2>
        <div className="grid grid-cols-4 border-b border-[var(--border)]">
          {steps.map((step, index) => (
            <div
              key={step}
              className={`flex items-center gap-3 pb-4 ${index === 0 ? 'border-b-4 border-[var(--evonik-purple)] text-[var(--evonik-purple)]' : ''}`}
            >
              <span className={`flex h-7 w-7 items-center justify-center rounded-full border ${index === 0 ? 'border-[var(--evonik-purple)] bg-[var(--evonik-purple)] text-white' : 'border-gray-400'}`}>
                {index + 1}
              </span>
              <span className="font-semibold">{step}</span>
            </div>
          ))}
        </div>

        <div className="rounded-xl border border-[var(--border)] bg-white p-6 shadow-sm">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-lg font-bold text-[var(--evonik-purple)]">Let's define what you need</h3>
              <p className="mt-1 text-sm text-[var(--text-secondary)]">I'll ask a few questions to structure your case.</p>
            </div>
            <button className="rounded-lg border border-[var(--evonik-purple)] px-4 py-2 font-semibold text-[var(--evonik-purple)]">Use a template ⌄</button>
          </div>

          <div className="mt-6 space-y-0 overflow-hidden rounded-xl border border-[var(--border)]">
            <div className="border-b border-[var(--border)] p-4">
              <p className="font-bold text-[var(--evonik-purple)]">Which challenge are you working on?</p>
              <div className="mt-4 grid grid-cols-2 gap-4">
                <button className="rounded-lg border-2 border-[var(--evonik-purple)] p-4 text-left font-bold text-[var(--evonik-purple)]">Case 1 — SpeoCare T60 ✓</button>
                <button className="rounded-lg border border-[var(--border)] p-4 text-left font-bold">Case 2 — Phytogenic / Eimeria</button>
              </div>
            </div>

            {[
              ['What type of product are you looking for?', 'Select the main category.', '⚗ Active ingredient'],
              ['What specification do you require?', 'Tell me the key specification or purity.', 'tributyrin ≥ 60%     ✎'],
              ['Which countries are in scope?', 'Select one or more target markets.', '🇺🇸 US   🇪🇺 EU   🇮🇳 India   🇿🇦 South Africa'],
              ['What annual volumes do you need?', 'Enter your estimated annual requirements.', '1000 t        500 t'],
            ].map((question, index) => (
              <div key={question[0]} className="grid grid-cols-[42px_1fr_1.25fr] items-center gap-4 border-b border-[var(--border)] p-4">
                <span className="flex h-7 w-7 items-center justify-center rounded-full bg-[var(--evonik-purple)] font-bold text-white">{index + 1}</span>
                <div>
                  <p className="font-bold">{question[0]}</p>
                  <p className="text-sm text-[var(--text-secondary)]">{question[1]}</p>
                </div>
                <div className="rounded-lg border border-[var(--border)] px-4 py-3 font-semibold">{question[2]}</div>
              </div>
            ))}

            <div className="grid grid-cols-[42px_1fr_1.25fr] items-center gap-4 border-b border-[var(--border)] p-4">
              <span className="flex h-7 w-7 items-center justify-center rounded-full bg-[var(--evonik-purple)] font-bold text-white">5</span>
              <div>
                <p className="font-bold">What is your preferred setup?</p>
                <p className="text-sm text-[var(--text-secondary)]">How would you like to work with a partner?</p>
              </div>
              <div className="grid grid-cols-3 gap-2">
                {['Trading good', 'Toll manufacturing', 'Joint development'].map((item, index) => (
                  <button key={item} className={`rounded-lg border p-3 text-sm font-semibold ${index === 0 ? 'border-[var(--evonik-purple)] bg-[#F8EAF8] text-[var(--evonik-purple)]' : 'border-[var(--border)]'}`}>{item}</button>
                ))}
              </div>
            </div>

            <div className="grid grid-cols-[42px_1fr_1.25fr] items-center gap-4 p-4">
              <span className="flex h-7 w-7 items-center justify-center rounded-full bg-[var(--evonik-purple)] font-bold text-white">6</span>
              <div>
                <p className="font-bold">What is your primary optimization goal?</p>
                <p className="text-sm text-[var(--text-secondary)]">Choose the outcome that matters most.</p>
              </div>
              <div className="grid grid-cols-3 gap-2">
                {['Fastest launch', 'Lowest cost', 'Lowest regulatory risk'].map((item, index) => (
                  <button key={item} className={`rounded-lg border p-3 text-sm font-semibold ${index === 0 ? 'border-[var(--evonik-purple)] bg-[#F8EAF8] text-[var(--evonik-purple)]' : 'border-[var(--border)]'}`}>{item}</button>
                ))}
              </div>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-5 rounded-xl border border-[var(--border)] bg-white p-5 shadow-sm">
          <span className="flex h-12 w-12 items-center justify-center rounded-full bg-[var(--evonik-purple)] text-white">✨</span>
          <div className="flex-1">
            <p>Great start! Anything else I should know before we continue to Markets & volumes?</p>
            <div className="mt-4 flex gap-3">
              {['Target formulation', 'Current supplier', 'Timeline', 'Quality certifications', 'Add a note'].map(item => (
                <button key={item} className="rounded-lg border border-[var(--border)] px-4 py-2 text-sm">{item}</button>
              ))}
            </div>
          </div>
          <button className="flex h-12 w-12 items-center justify-center rounded-lg bg-[var(--evonik-purple)] text-2xl text-white">›</button>
        </div>
      </section>

      <aside className="space-y-5">
        <div className="rounded-xl border border-[var(--border)] bg-white p-5 shadow-sm">
          <h3 className="text-xl font-bold text-[var(--evonik-purple)]">Live case summary</h3>
          <p className="mt-1 text-sm text-[var(--text-secondary)]">Real-time summary of your input.</p>
          <div className="mt-5 rounded-lg bg-[#F7EAF8] p-4 font-bold text-[var(--evonik-purple)]">
            ✨ AI is structuring the request into searchable attributes
          </div>
          <div className="mt-5 space-y-4">
            <SummaryCard title="Case 1 — SpeoCare T60" spec="tributyrin ≥ 60%" volume="1000 t" />
            <SummaryCard title="Case 2 — Phytogenic / Eimeria" spec="saponin-rich, no pesticide contamination" volume="500 t" />
          </div>
        </div>
        <div className="rounded-xl border border-[var(--border)] bg-[#FFF8FF] p-5 shadow-sm">
          <h3 className="font-bold text-[var(--evonik-purple)]">What's next?</h3>
          <p className="mt-2 text-sm leading-6 text-[var(--text-secondary)]">
            Next, we'll refine your target markets and volumes in more detail.
          </p>
          <button className="mt-5 h-12 w-full rounded-lg border border-[var(--evonik-purple)] font-bold text-[var(--evonik-purple)]">
            Continue to Markets & volumes ›
          </button>
        </div>
      </aside>
    </div>
  )
}
