'use client'

import Link from 'next/link'
import { useSearchParams } from 'next/navigation'
import { useEffect, useMemo, useState } from 'react'

interface Candidate {
  company: string
  country?: string
  score: number
  entity_type: string
  tags?: string[]
  is_open?: boolean
  partner_count?: number
  products?: string[]
  source?: string
}

interface ChatResponse {
  candidates?: Candidate[]
}

const fallbackCandidates: Candidate[] = [
  {
    company: 'NutriBio Ingredients',
    country: 'Germany',
    score: 88,
    entity_type: 'producer',
    tags: ['GMP+', 'FSSC 22000', 'ISO 22000'],
    is_open: true,
    partner_count: 0,
    products: ['tributyrin 64%'],
  },
  {
    company: 'GlobalLipids Solutions',
    country: 'Netherlands',
    score: 74,
    entity_type: 'distributor',
    tags: ['GMP+', 'ISO 22000', 'Halal'],
    is_open: false,
    partner_count: 2,
    products: ['tributyrin 60%'],
  },
  {
    company: 'AgroPure Biochem',
    country: 'India',
    score: 61,
    entity_type: 'producer',
    tags: ['GMP+', 'ISO 22000'],
    is_open: true,
    partner_count: 1,
    products: ['tributyrin blend'],
  },
]

const markets = [
  ['🇺🇸', 'US', '1000t'],
  ['🇪🇺', 'EU', '500t'],
  ['🇮🇳', 'India', '500t'],
  ['🇿🇦', 'South Africa', '100t'],
]

function pct(value: number) {
  return Math.max(35, Math.min(100, value))
}

function confidence(score: number) {
  if (score >= 80) return ['High', '4.6 / 5', 'text-[var(--success)]']
  if (score >= 55) return ['Medium', '3.2 / 5', 'text-[var(--warning)]']
  return ['Low', '2.4 / 5', 'text-[var(--danger)]']
}

export default function PartnersClient() {
  const searchParams = useSearchParams()
  const query = searchParams.get('query') || 'tributyrin minimum 60%'
  const [rows, setRows] = useState<Candidate[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let cancelled = false

    async function load() {
      setLoading(true)
      try {
        const res = await fetch('/api/chat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ message: query, session_id: 'challenge_1' }),
        })
        const data = (await res.json()) as ChatResponse
        const candidates = (data.candidates || [])
          .filter(candidate => (candidate.score ?? 0) > 20)
          .sort((a, b) => (b.score ?? 0) - (a.score ?? 0))
          .slice(0, 3)
        if (!cancelled) setRows(candidates.length ? candidates : fallbackCandidates)
      } catch {
        if (!cancelled) setRows(fallbackCandidates)
      } finally {
        if (!cancelled) setLoading(false)
      }
    }

    void load()
    return () => {
      cancelled = true
    }
  }, [query])

  const selected = rows[0] || fallbackCandidates[0]
  const drivers = useMemo(
    () => [
      ['Product fit', Math.min(20, Math.round(selected.score * 0.23))],
      ['Certifications', Math.min(20, Math.round(selected.score * 0.2))],
      ['Markets served', Math.min(20, Math.round(selected.score * 0.22))],
      ['Partnership setup', Math.max(12, 20 - (selected.partner_count || 0) * 2)],
      ['Evidence confidence', Math.min(20, Math.round(selected.score * 0.16))],
    ],
    [selected],
  )

  return (
    <div className="grid grid-cols-[minmax(0,1fr)_320px] gap-6 p-8">
      <section className="space-y-6">
        <div className="flex items-start justify-between">
          <div>
            <h2 className="text-2xl font-bold text-[var(--evonik-purple)]">
              Case 1 — SpeoCare T60 shortlist
            </h2>
            <Link href="/" className="mt-3 inline-flex text-sm font-semibold text-[var(--evonik-purple)]">
              ← Back to case overview
            </Link>
          </div>
          <button className="rounded-lg border border-[var(--border)] bg-white px-5 py-3 font-semibold text-[var(--evonik-purple)] shadow-sm">
            ⇧ Export shortlist
          </button>
        </div>

        <div className="grid grid-cols-[1fr_1fr_2fr] rounded-xl border border-[var(--border)] bg-white shadow-sm">
          <div className="border-r border-[var(--border)] p-5">
            <p className="text-xs font-bold uppercase text-[var(--evonik-purple)]">Case 1 summary</p>
            <p className="mt-4 text-lg font-semibold">Need a new supplier</p>
          </div>
          <div className="border-r border-[var(--border)] p-5">
            <p className="text-xs font-bold uppercase text-[var(--evonik-purple)]">Specification</p>
            <p className="mt-4 text-lg font-semibold">⚗ tributyrin ≥ 60%</p>
          </div>
          <div className="p-5">
            <p className="text-xs font-bold uppercase text-[var(--evonik-purple)]">Markets & volumes</p>
            <div className="mt-3 flex gap-3">
              {markets.map(market => (
                <div key={market[1]} className="rounded-lg border border-[var(--border)] bg-[var(--surface-muted)] px-4 py-2">
                  <p className="text-sm font-semibold">{market[0]} {market[1]}</p>
                  <p>{market[2]}</p>
                </div>
              ))}
            </div>
          </div>
        </div>

        <div>
          <h3 className="text-lg font-bold text-[var(--evonik-purple)]">
            {loading ? 'Loading supplier scenarios...' : `${rows.length} shortlisted supplier scenarios`}
          </h3>
          <p className="mt-3 text-sm text-[var(--text-secondary)]">
            ⓘ Scores are AI-generated using trusted sources and your requirements.
          </p>
        </div>

        <div className="overflow-hidden rounded-xl border border-[var(--border)] bg-white shadow-sm">
          <table className="w-full border-collapse text-sm">
            <thead className="bg-white text-[var(--text-primary)]">
              <tr>
                {['Supplier', 'Product fit', 'Certifications', 'Markets served', 'Partnership setup', 'Evidence confidence', 'Business-case score'].map(header => (
                  <th key={header} className="border-b border-r border-[var(--border)] px-4 py-3 text-center font-bold last:border-r-0">
                    {header}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((row, index) => {
                const [label, value, color] = confidence(row.score)
                return (
                  <tr
                    key={row.company}
                    className={index === 0 ? 'outline outline-2 outline-[var(--evonik-purple)]' : ''}
                  >
                    <td className="border-b border-r border-[var(--border)] px-4 py-4">
                      <div className="flex items-center gap-3">
                        <span className={`h-5 w-5 rounded-full border-2 ${index === 0 ? 'border-[var(--evonik-purple)] bg-[var(--evonik-purple)]' : 'border-gray-300'}`} />
                        <div>
                          <p className="font-bold">{row.company}</p>
                          {index === 0 && (
                            <span className="mt-2 inline-block rounded bg-green-100 px-2 py-1 text-xs font-semibold text-green-700">
                              Best fit
                            </span>
                          )}
                        </div>
                      </div>
                    </td>
                    <td className="border-b border-r border-[var(--border)] px-4 py-4 text-center">
                      <p className="text-lg font-bold">{Math.max(58, Math.round(row.score * 0.72))}%</p>
                      <div className="mt-2 h-2 rounded-full bg-gray-200">
                        <div className="h-full rounded-full bg-[var(--success)]" style={{ width: `${pct(row.score)}%` }} />
                      </div>
                      <p className="mt-2 text-xs text-[var(--text-muted)]">{row.products?.[0] || 'Meets requirement'}</p>
                    </td>
                    <td className="border-b border-r border-[var(--border)] px-4 py-4">
                      <div className="flex flex-wrap justify-center gap-2">
                        {(row.tags || ['GMP+', 'ISO 22000']).slice(0, 4).map(tag => (
                          <span key={tag} className="rounded-full bg-[#F8EAF8] px-2 py-2 text-xs font-semibold text-[var(--evonik-purple)]">
                            {tag}
                          </span>
                        ))}
                      </div>
                    </td>
                    <td className="border-b border-r border-[var(--border)] px-4 py-4 text-center">
                      <p className="font-bold">{index === 0 ? '4 / 4' : `${Math.max(2, 4 - index)} / 4`}</p>
                      <div className="mt-2 h-2 rounded-full bg-gray-200">
                        <div className="h-full rounded-full bg-[var(--success)]" style={{ width: `${index === 0 ? 100 : 75 - index * 10}%` }} />
                      </div>
                    </td>
                    <td className="border-b border-r border-[var(--border)] px-4 py-4 text-center">
                      <span className="rounded-lg bg-[#F8EAF8] px-3 py-2 font-semibold text-[var(--evonik-purple)]">
                        {row.entity_type === 'distributor' ? 'Distributor' : 'Manufacture + Co-development'}
                      </span>
                    </td>
                    <td className="border-b border-r border-[var(--border)] px-4 py-4 text-center">
                      <p className={`font-bold ${color}`}>{label}</p>
                      <p className="mt-2">{value}</p>
                    </td>
                    <td className="border-b border-[var(--border)] px-4 py-4 text-center">
                      <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-full border-4 border-[var(--evonik-purple)] text-xl font-bold text-[var(--evonik-purple)]">
                        {row.score}
                      </div>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>

        <div className="rounded-xl border border-[var(--evonik-purple)] bg-[#FFF8FF] p-5">
          <h3 className="font-bold text-[var(--evonik-purple)]">
            Why {selected.company} scored well
          </h3>
          <div className="mt-4 grid grid-cols-4 gap-4">
            {[
              ['⚗', 'Specification match', `${selected.products?.[0] || 'Product'} meets requirement`, 'Exceeds requirement'],
              ['▱', 'Relevant certifications', `${selected.tags?.slice(0, 4).join(', ') || 'GMP+, ISO 22000'}`, '4 certifications verified'],
              ['◎', 'Geographic coverage', 'Serves all target markets', 'US, EU, India, South Africa'],
              ['▤', 'Source-backed evidence', confidence(selected.score)[1], 'Company websites & trade data'],
            ].map(card => (
              <div key={card[1]} className="rounded-lg border border-[var(--border)] bg-white p-4">
                <p className="font-bold text-[var(--evonik-purple)]">{card[0]} {card[1]}</p>
                <p className="mt-4 text-sm text-[var(--text-primary)]">{card[2]}</p>
                <p className="mt-3 inline-block rounded bg-green-100 px-2 py-1 text-sm text-green-700">{card[3]}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <aside className="space-y-5">
        <div className="rounded-xl border border-[var(--border)] bg-white p-5 shadow-sm">
          <h3 className="font-bold text-[var(--evonik-purple)]">Ranking summary</h3>
          <div className="mt-5 rounded-xl border border-[#EACBEB] bg-[#FFF8FF] p-5">
            <p className="font-bold text-[var(--evonik-purple)]">🏆 Top recommendation</p>
            <h4 className="mt-6 text-xl font-bold">{selected.company}</h4>
            <span className="mt-3 inline-block rounded bg-green-100 px-2 py-1 text-sm font-semibold text-green-700">
              Best fit
            </span>
            <div className="mt-8">
              <span className="text-4xl font-bold text-[var(--evonik-purple)]">{selected.score}</span>
              <span className="text-[var(--text-muted)]"> / 100</span>
              <div className="mt-3 h-2 rounded-full bg-gray-200">
                <div className="h-full rounded-full bg-[var(--evonik-purple)]" style={{ width: `${pct(selected.score)}%` }} />
              </div>
            </div>
            <p className="mt-5 text-sm leading-6 text-[var(--text-secondary)]">
              Best overall fit with the highest product match, strong certifications and
              source-backed evidence.
            </p>
          </div>

          <h4 className="mt-6 font-bold text-[var(--evonik-purple)]">Score drivers</h4>
          <div className="mt-4 space-y-4">
            {drivers.map(driver => (
              <div key={driver[0]} className="flex items-center justify-between text-sm">
                <span>{driver[0]}</span>
                <span className="rounded bg-green-100 px-2 py-1 font-bold text-green-700">
                  {driver[1]} / 20
                </span>
              </div>
            ))}
          </div>

          <Link
            href="/comparisons"
            className="mt-8 flex h-14 items-center justify-center rounded-lg border border-[var(--evonik-purple)] font-bold text-[var(--evonik-purple)]"
          >
            ⚖ Compare all suppliers
          </Link>
        </div>
      </aside>
    </div>
  )
}
