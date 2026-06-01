'use client'

import { useRouter } from 'next/navigation'
import { useState } from 'react'

const markets = [
  ['US', 'US', '1000t'],
  ['EU', 'EU', '500t'],
  ['IN', 'India', '500t'],
  ['ZA', 'South Africa', '100t'],
]

const cases = [
  {
    id: '1',
    label: 'CASE 1',
    title: 'SpeoCare T60',
    need: 'Need a new supplier',
    spec: 'tributyrin >= 60%',
    icon: 'C1',
    query: 'tributyrin minimum 60%',
  },
  {
    id: '2',
    label: 'CASE 2',
    title: 'Phytogenic / Eimeria',
    need: 'Need a phytogenic mix supplier',
    spec: 'saponin-rich, no pesticide contamination',
    icon: 'C2',
    query: 'phytogenic saponin eimeria',
  },
]

function MarketPill({ item }: { item: string[] }) {
  return (
    <div className="min-w-[76px] rounded-lg border border-[var(--border)] bg-white px-3 py-2 shadow-sm">
      <div className="flex items-center gap-2 text-xs font-medium text-[var(--text-primary)]">
        <span>{item[0]}</span>
        {item[1]}
      </div>
      <p className="mt-1 text-lg font-semibold text-[var(--text-primary)]">{item[2]}</p>
    </div>
  )
}

export default function HomePage() {
  const router = useRouter()
  const [input, setInput] = useState('')

  const launchSearch = (query: string, caseId = 'custom') => {
    // Generate a unique session ID for each search so the backend
    // keeps sessions separate and exports stay query-specific.
    const sessionId = `${caseId}-${crypto.randomUUID().slice(0, 8)}`
    const params = new URLSearchParams({ query, case: caseId, session_id: sessionId })
    router.push(`/partners?${params.toString()}`)
  }

  return (
    <div className="grid min-h-[calc(100vh-76px)] grid-cols-[minmax(0,1fr)_400px] gap-6 p-8">
      <section className="space-y-6">
        <div>
          <h2 className="text-2xl font-bold text-[var(--evonik-purple)]">
            Welcome! How can I help you find the right partner?
          </h2>
          <p className="mt-2 text-[var(--text-secondary)]">
            Describe your need in your own words, or launch a challenge to get started.
          </p>
        </div>

        <div className="rounded-xl border border-[var(--border)] bg-white p-6 shadow-sm">
          <h3 className="text-lg font-bold text-[var(--evonik-purple)]">Describe your need</h3>
          <div className="mt-5 flex gap-5">
            <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-full bg-[var(--evonik-purple)] text-sm font-bold text-white">
              AI
            </div>
            <div className="rounded-lg bg-[#F7F0F8] px-6 py-4 text-[var(--text-primary)]">
              <p className="font-semibold">Hi! I'm your Partner Discovery Co-Pilot.</p>
              <p className="mt-2 text-sm leading-6 text-[var(--text-secondary)]">
                I help you find the right companies, products and partners across our global
                network.
              </p>
              <p className="mt-2 text-sm">
                Tell me what you're looking for, and I'll take it from there.
              </p>
            </div>
          </div>

          <div className="mt-5 rounded-lg border border-[var(--border)] bg-white p-4">
            <textarea
              value={input}
              onChange={event => setInput(event.target.value)}
              className="min-h-20 w-full resize-none text-base outline-none placeholder:text-[var(--text-muted)]"
              placeholder="Example: I need a supplier for tributyrin >= 60% for 1000t in US, 500t in EU..."
            />
            <div className="mt-3 flex items-center justify-between">
              <div className="flex gap-4 text-sm font-semibold text-[var(--text-muted)]">
                <button type="button" aria-label="Attach file">Attach</button>
                <button type="button" aria-label="Magic prompt">Refine</button>
              </div>
              <button
                type="button"
                onClick={() => launchSearch(input || cases[0].query)}
                className="flex h-11 w-11 items-center justify-center rounded-lg bg-[var(--evonik-purple)] text-2xl text-white shadow-sm"
                aria-label="Send"
              >
                ›
              </button>
            </div>
          </div>
        </div>

        <section>
          <h3 className="text-xl font-bold text-[var(--evonik-purple)]">Or launch a challenge</h3>
          <div className="mt-3 grid grid-cols-2 gap-6">
            {cases.map(item => (
              <button
                key={item.id}
                type="button"
                onClick={() => launchSearch(item.query, item.id)}
                className="rounded-xl border border-[var(--border)] bg-white p-4 text-left shadow-sm transition hover:border-[var(--evonik-purple)] hover:shadow-md"
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-4">
                    <span className="rounded bg-[var(--evonik-purple)] px-3 py-1 text-xs font-bold text-white">
                      {item.label}
                    </span>
                    <h4 className="text-lg font-bold text-[var(--evonik-purple)]">{item.title}</h4>
                  </div>
                  <span className="text-3xl text-[var(--evonik-purple)]">›</span>
                </div>
                <p className="mt-3 text-[var(--text-primary)]">{item.need}</p>

                <p className="mt-5 text-xs font-bold uppercase text-[var(--evonik-purple)]">
                  Specification
                </p>
                <div className="mt-3 flex items-center gap-3">
                  <span className="flex h-12 w-12 items-center justify-center rounded-full bg-[#F7EAF8] text-sm font-bold text-[var(--evonik-purple)]">
                    {item.icon}
                  </span>
                  <span className="font-semibold">{item.spec}</span>
                </div>

                <p className="mt-5 text-xs font-bold uppercase text-[var(--evonik-purple)]">
                  Markets & volumes
                </p>
                <div className="mt-3 grid grid-cols-4 gap-2">
                  {markets.map(market => <MarketPill key={market[1]} item={market} />)}
                </div>
              </button>
            ))}
          </div>
        </section>

        <div className="rounded-xl border border-[var(--border)] bg-white p-5 shadow-sm">
          <h3 className="font-bold text-[var(--evonik-purple)]">Powered by trusted sources</h3>
          <div className="mt-4 grid grid-cols-5 divide-x divide-[var(--border)] text-center text-sm font-medium text-[var(--text-primary)]">
            {[
              'Company websites',
              'Certification databases',
              'Trade news',
              'Regulatory portals',
              'Forums & communities',
            ].map((source, index) => (
              <div key={source} className="px-3">
                <div className="mx-auto mb-2 flex h-10 w-10 items-center justify-center rounded-full bg-[#F7EAF8] text-xs font-bold text-[var(--evonik-purple)]">
                  S{index + 1}
                </div>
                {source}
              </div>
            ))}
          </div>
        </div>
      </section>

      <aside className="space-y-6">
        <div className="rounded-xl border border-[var(--border)] bg-white p-6 shadow-sm">
          <div className="flex items-center justify-between">
            <h3 className="text-xl font-bold text-[var(--evonik-purple)]">Partner Network</h3>
            <span className="text-xl text-[var(--text-muted)]">i</span>
          </div>
          <div className="my-8 flex h-64 items-center justify-center rounded-xl bg-gradient-to-br from-white to-[#F7EEF8]">
            <div className="relative h-48 w-64 opacity-80">
              {[20, 65, 112, 178, 226, 138, 52].map((x, i) => (
                <span
                  key={x}
                  className="absolute rounded-full border border-[#D8C4DD] bg-white"
                  style={{
                    left: x,
                    top: [20, 84, 34, 130, 54, 96, 150][i],
                    width: [32, 18, 26, 22, 18, 86, 20][i],
                    height: [32, 18, 26, 22, 18, 86, 20][i],
                  }}
                />
              ))}
              <div className="absolute left-[98px] top-[76px] flex h-24 w-24 items-center justify-center rounded-full border-2 border-[#C898D0] bg-white text-sm font-bold text-[var(--evonik-purple)]">
                Network
              </div>
            </div>
          </div>
          <p className="text-center text-lg font-bold">
            Search to explore companies, products, distributors and certifications.
          </p>
          <button
            type="button"
            onClick={() => router.push('/discover')}
            className="mx-auto mt-6 flex h-11 items-center justify-center rounded-lg border border-[var(--evonik-purple)] px-8 font-semibold text-[var(--evonik-purple)]"
          >
            Start exploring
          </button>
        </div>

        <div className="rounded-xl border border-[var(--border)] bg-white p-6 shadow-sm">
          <h3 className="text-xl font-bold text-[var(--evonik-purple)]">
            What the copilot delivers
          </h3>
          <div className="mt-6 space-y-6">
            {[
              ['Discover hidden partners', 'Surface high-potential partners you may not find on your own.'],
              ['Compare business-case scenarios', 'Evaluate options across cost, risk, compliance and fit.'],
              ['Generate expert briefing packages', 'Get executive-ready summaries with insights and recommendations.'],
            ].map((item, index) => (
              <div key={item[0]} className="flex gap-4">
                <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-[#F4E4F6] text-sm font-bold text-[var(--evonik-purple)]">
                  {index + 1}
                </span>
                <div>
                  <p className="font-bold">{item[0]}</p>
                  <p className="mt-1 text-sm leading-6 text-[var(--text-secondary)]">{item[1]}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </aside>
    </div>
  )
}
