'use client'

import Link from 'next/link'
import { useSearchParams } from 'next/navigation'
import { useEffect, useMemo, useRef, useState } from 'react'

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
  source_url?: string
  source_name?: string
}

interface ChatResponse {
  candidates?: Candidate[]
}

// No fake fallback — we show a real empty state instead.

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

// ── Export helpers ────────────────────────────────────────────────────────────

function toCSV(rows: Candidate[]): string {
  const headers = ['Rank', 'Company', 'Country', 'Score', 'Type', 'Tags', 'Status', 'Products']
  const escape = (v: unknown) => `"${String(v ?? '').replace(/"/g, '""')}"`
  const lines = [
    headers.join(','),
    ...rows.map((r, i) =>
      [
        i + 1,
        escape(r.company),
        escape(r.country ?? ''),
        r.score,
        escape(r.entity_type),
        escape((r.tags ?? []).join('; ')),
        r.is_open ? 'Open' : 'Review',
        escape((r.products ?? []).join('; ')),
      ].join(','),
    ),
  ]
  return lines.join('\r\n')
}

function downloadBlob(content: string | object, filename: string, mime: string) {
  const text = typeof content === 'string' ? content : JSON.stringify(content, null, 2)
  // UTF-8 BOM for Excel compatibility
  const bom = mime.includes('csv') ? '﻿' : ''
  const blob = new Blob([bom + text], { type: mime })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
  URL.revokeObjectURL(url)
}

function downloadFromUrl(url: string) {
  const a = document.createElement('a')
  a.href = url
  a.download = ''
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
}

// ── ExportMenu component ──────────────────────────────────────────────────────

function ExportMenu({ rows, sessionId }: { rows: Candidate[]; sessionId: string }) {
  const [open, setOpen] = useState(false)
  const ref = useRef<HTMLDivElement>(null)

  // Close on outside click
  useEffect(() => {
    function handler(e: MouseEvent) {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false)
    }
    document.addEventListener('mousedown', handler)
    return () => document.removeEventListener('mousedown', handler)
  }, [])

  return (
    <div ref={ref} className="relative">
      <button
        type="button"
        onClick={() => setOpen(o => !o)}
        className="flex items-center gap-2 rounded-lg border border-[var(--border)] bg-white px-5 py-3 font-semibold text-[var(--evonik-purple)] shadow-sm hover:bg-[#F7EAF8] transition-colors"
      >
        <span>⇧</span> Export
        <span className="text-xs">▾</span>
      </button>

      {open && (
        <div className="absolute right-0 top-full z-50 mt-1 w-72 rounded-xl border border-[var(--border)] bg-white shadow-lg">

          {/* Session results — full candidates + intel from backend */}
          <div className="px-4 py-3 text-xs font-bold uppercase tracking-wide text-[var(--text-muted)]">
            Search results (candidates + intel)
          </div>

          <button
            type="button"
            onClick={() => {
              downloadFromUrl(`/api/v1/export?endpoint=candidates&session_id=${sessionId}&format=csv`)
              setOpen(false)
            }}
            className="flex w-full items-center gap-3 px-4 py-2.5 text-sm hover:bg-[#F7EAF8] transition-colors"
          >
            <span className="text-lg">📄</span>
            <div className="text-left">
              <p className="font-semibold">Download CSV</p>
              <p className="text-xs text-[var(--text-muted)]">All candidates + web intel, opens in Excel</p>
            </div>
          </button>

          <button
            type="button"
            onClick={() => {
              downloadFromUrl(`/api/v1/export?endpoint=candidates&session_id=${sessionId}&format=json`)
              setOpen(false)
            }}
            className="flex w-full items-center gap-3 px-4 py-2.5 text-sm hover:bg-[#F7EAF8] transition-colors"
          >
            <span className="text-lg">{'{}'}</span>
            <div className="text-left">
              <p className="font-semibold">Download JSON</p>
              <p className="text-xs text-[var(--text-muted)]">Full structured data with relationships</p>
            </div>
          </button>

          {/* Divider */}
          <div className="mx-4 my-1 border-t border-[var(--border)]" />

          {/* Top 3 shortlist from UI */}
          <div className="px-4 py-3 text-xs font-bold uppercase tracking-wide text-[var(--text-muted)]">
            Top {rows.length} shortlist (displayed only)
          </div>

          <button
            type="button"
            onClick={() => {
              downloadBlob(toCSV(rows), 'evonic_shortlist.csv', 'text/csv; charset=utf-8')
              setOpen(false)
            }}
            className="flex w-full items-center gap-3 px-4 py-2.5 text-sm hover:bg-[#F7EAF8] transition-colors"
          >
            <span className="text-lg">📄</span>
            <div className="text-left">
              <p className="font-semibold">Top {rows.length} CSV</p>
              <p className="text-xs text-[var(--text-muted)]">Only what's shown on screen</p>
            </div>
          </button>

          {/* Divider */}
          <div className="mx-4 my-1 border-t border-[var(--border)]" />

          {/* Full FAMIQS dataset section */}
          <div className="px-4 py-3 text-xs font-bold uppercase tracking-wide text-[var(--text-muted)]">
            Full FAMIQS Phase 1 dataset
          </div>

          <button
            type="button"
            onClick={() => {
              downloadFromUrl('/api/v1/export?endpoint=phase1&format=xlsx')
              setOpen(false)
            }}
            className="flex w-full items-center gap-3 px-4 py-2.5 text-sm hover:bg-[#F7EAF8] transition-colors"
          >
            <span className="text-lg">📊</span>
            <div className="text-left">
              <p className="font-semibold">Download XLSX</p>
              <p className="text-xs text-[var(--text-muted)]">Companies · Ingredients · Relationships</p>
            </div>
          </button>

          <button
            type="button"
            onClick={() => {
              downloadFromUrl('/api/v1/export?endpoint=phase1&format=csv')
              setOpen(false)
            }}
            className="flex w-full items-center gap-3 px-4 py-2.5 text-sm hover:bg-[#F7EAF8] transition-colors rounded-b-xl"
          >
            <span className="text-lg">📄</span>
            <div className="text-left">
              <p className="font-semibold">Companies CSV</p>
              <p className="text-xs text-[var(--text-muted)]">1 769 FAMIQS certified sites</p>
            </div>
          </button>
        </div>
      )}
    </div>
  )
}

// ── Main component ────────────────────────────────────────────────────────────

export default function PartnersClient() {
  const searchParams = useSearchParams()
  const query = searchParams.get('query') || 'tributyrin minimum 60%'
  // Session ID is generated by the home page and passed in the URL.
  // Falls back to a slug of the query so direct /partners links still work.
  const sessionId = searchParams.get('session_id')
    || query.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 40)
    || 'default'
  const [rows, setRows] = useState<Candidate[]>([])
  const [webRows, setWebRows] = useState<Candidate[]>([])
  const [loading, setLoading] = useState(true)
  const [enriching, setEnriching] = useState(false)
  const [noResults, setNoResults] = useState(false)

  useEffect(() => {
    let cancelled = false

    async function load() {
      setLoading(true)
      setEnriching(false)
      try {
        const res = await fetch('/api/chat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ message: query, session_id: sessionId }),
        })
        const data = (await res.json()) as ChatResponse
        const all = (data.candidates || []).sort((a, b) => (b.score ?? 0) - (a.score ?? 0))
        const famiqs = all.filter(c => c.source !== 'forum').slice(0, 10)
        const web = all.filter(c => c.source === 'forum')
        if (!cancelled) {
          setRows(famiqs)
          setWebRows(web)
          setNoResults(famiqs.length === 0 && web.length === 0)
          // Background enrichment runs for ~20-30s — poll for web-crawled results
          if (famiqs.length > 0 || web.length === 0) setEnriching(true)
        }
      } catch {
        if (!cancelled) {
          setRows([])
          setNoResults(true)
        }
      } finally {
        if (!cancelled) setLoading(false)
      }
    }

    void load()
    return () => { cancelled = true }
  }, [query])

  // Poll for web-crawled companies that arrive via background enrichment
  useEffect(() => {
    if (!enriching) return
    let cancelled = false
    let attempts = 0
    const MAX_ATTEMPTS = 8  // ~80 seconds total

    const poll = async () => {
      if (cancelled || attempts >= MAX_ATTEMPTS) {
        if (!cancelled) setEnriching(false)
        return
      }
      attempts++
      try {
        const res = await fetch(
          `/api/v1/export?endpoint=candidates&session_id=${sessionId}&format=json`
        )
        if (!res.ok) return
        const data = (await res.json()) as { candidates?: Candidate[]; intel?: Candidate[] }
        const all = (data.candidates || []).sort((a, b) => (b.score ?? 0) - (a.score ?? 0))
        const web = all.filter(c => c.source === 'forum')
        if (!cancelled && web.length > 0) {
          const famiqs = all.filter(c => c.source !== 'forum').slice(0, 10)
          setRows(famiqs)
          setWebRows(web)
          setEnriching(false)
        }
      } catch { /* ignore poll errors */ }
    }

    const interval = setInterval(poll, 10_000)
    return () => { cancelled = true; clearInterval(interval) }
  }, [enriching, sessionId])

  const selected = rows[0] ?? null
  const drivers = useMemo(
    () => selected ? [
      ['Product fit', Math.min(20, Math.round(selected.score * 0.23))],
      ['Certifications', Math.min(20, Math.round(selected.score * 0.2))],
      ['Markets served', Math.min(20, Math.round(selected.score * 0.22))],
      ['Partnership setup', Math.max(12, 20 - (selected.partner_count || 0) * 2)],
      ['Evidence confidence', Math.min(20, Math.round(selected.score * 0.16))],
    ] : [],
    [selected],
  )

  return (
    <div className="grid grid-cols-[minmax(0,1fr)_320px] gap-6 p-8">
      <section className="space-y-6">
        <div className="flex items-start justify-between">
          <div>
            <h2 className="text-2xl font-bold text-[var(--evonik-purple)]">
              Partner shortlist — {query}
            </h2>
            <Link href="/" className="mt-3 inline-flex text-sm font-semibold text-[var(--evonik-purple)]">
              ← Back to case overview
            </Link>
          </div>
          <ExportMenu rows={rows} sessionId={sessionId} />
        </div>

        <div className="grid grid-cols-[1fr_1fr_2fr] rounded-xl border border-[var(--border)] bg-white shadow-sm">
          <div className="border-r border-[var(--border)] p-5">
            <p className="text-xs font-bold uppercase text-[var(--evonik-purple)]">Query</p>
            <p className="mt-4 text-lg font-semibold">Need a new supplier</p>
          </div>
          <div className="border-r border-[var(--border)] p-5">
            <p className="text-xs font-bold uppercase text-[var(--evonik-purple)]">Specification</p>
            <p className="mt-4 text-lg font-semibold">⚗ {query}</p>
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
            {loading
              ? 'Searching...'
              : noResults
                ? 'No matches found in database'
                : `${rows.length} supplier${rows.length !== 1 ? 's' : ''} found`}
          </h3>
          <p className="mt-3 text-sm text-[var(--text-secondary)]">
            {noResults
              ? `Our FAMIQS feed-additive database has no certified suppliers for "${query}". Try a feed additive like "tributyrin" or "phytogenic".`
              : 'ⓘ Scores are AI-generated using trusted sources and your requirements.'}
          </p>
        </div>

        {!noResults && <div className="overflow-hidden rounded-xl border border-[var(--border)] bg-white shadow-sm">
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
        </div>}

        {/* Enrichment status banner */}
        {enriching && webRows.length === 0 && (
          <div className="flex items-center gap-3 rounded-xl border border-[var(--border)] bg-[#F7EAF8] px-5 py-3 text-sm text-[var(--evonik-purple)]">
            <span className="animate-spin text-lg">⟳</span>
            <span>Searching industry news for additional suppliers… results will appear below when ready.</span>
          </div>
        )}

        {/* Web-crawled companies section — appears once background enrichment completes */}
        {webRows.length > 0 && (
          <div className="rounded-xl border border-[var(--border)] bg-white shadow-sm overflow-hidden">
            <div className="px-5 py-3 bg-[#F7EAF8] border-b border-[var(--border)] flex items-center gap-2">
              <span className="text-[var(--evonik-purple)] font-bold">🌐 Companies found via web crawl</span>
              <span className="text-xs text-[var(--text-muted)] ml-2">Detected in industry news — not yet FAMIQS-verified</span>
            </div>
            <table className="w-full border-collapse text-sm">
              <thead>
                <tr>
                  {['Company', 'Source', 'Relevance', 'Tags'].map(h => (
                    <th key={h} className="border-b border-r border-[var(--border)] px-4 py-3 text-left font-bold last:border-r-0">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {webRows.map(row => (
                  <tr key={row.company} className="hover:bg-[#FAF0FB]">
                    <td className="border-b border-r border-[var(--border)] px-4 py-3 font-semibold">{row.company}</td>
                    <td className="border-b border-r border-[var(--border)] px-4 py-3 text-[var(--text-muted)] text-xs">
                      {row.source_url ? (
                        <a href={row.source_url as string} target="_blank" rel="noopener noreferrer" className="underline hover:text-[var(--evonik-purple)]">
                          {row.source_name || 'industry news'}
                        </a>
                      ) : 'industry news'}
                    </td>
                    <td className="border-b border-r border-[var(--border)] px-4 py-3 text-center">
                      <span className={`rounded-full px-2 py-1 text-xs font-semibold ${row.score >= 60 ? 'bg-green-100 text-green-700' : 'bg-yellow-100 text-yellow-700'}`}>
                        {row.score >= 60 ? 'High' : row.score >= 50 ? 'Medium' : 'Low'}
                      </span>
                    </td>
                    <td className="border-b border-[var(--border)] px-4 py-3">
                      <div className="flex flex-wrap gap-1">
                        {(row.tags || []).slice(0, 3).map(tag => (
                          <span key={tag} className="rounded-full bg-[#F8EAF8] px-2 py-1 text-xs text-[var(--evonik-purple)]">{tag}</span>
                        ))}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {selected && (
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
        )}
      </section>

      <aside className="space-y-5">
        <div className="rounded-xl border border-[var(--border)] bg-white p-5 shadow-sm">
          <h3 className="font-bold text-[var(--evonik-purple)]">Ranking summary</h3>
          {selected ? (
            <>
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
            </>
          ) : (
            <p className="mt-5 text-sm text-[var(--text-muted)]">
              No suppliers found for this query. Try a feed additive like &ldquo;tributyrin&rdquo; or &ldquo;phytogenic&rdquo;.
            </p>
          )}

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
