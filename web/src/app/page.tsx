'use client'

import { useEffect, useRef, useState } from 'react'
import CompanyCard from '@/components/CompanyCard'
import PartnerGraph from '@/components/PartnerGraph'

// ── Types ─────────────────────────────────────────────────────────────────────

interface Message {
  role: 'user' | 'assistant'
  content: string
  timestamp: number
}

interface GraphData {
  nodes: {
    id: string
    label: string
    country: string
    type: string
    partner_count: number
    available: boolean
    score: number
    tags: string[]
  }[]
  edges: {
    source: string
    target: string
    type: string
    evidence?: string
  }[]
}

interface CompanyResult {
  company: string
  country?: string
  score: number
  entity_type: string
  tags: string[]
  is_open?: boolean
  partner_count?: number
  rationale?: string
  intel_value?: string
  source?: string
  source_url?: string
  products?: string[]
  relationships?: { related_company?: string; relationship_type?: string }[]
  production_location?: string
}

interface ChatResponse {
  response: string
  session_id: string
  graph_data: GraphData | null
  candidates: CompanyResult[]
  intel: CompanyResult[]
  scenarios: null
  phase: string
  execution_report?: {
    real_search_executed: boolean
    seed_source_count: number
    sources_crawled: number
    forum_companies_found: number
    search_sources_used: string[]
    total_found: number
    open_for_partnership: number
    candidate_count: number
    intel_count: number
  }
}

// ── Constants ─────────────────────────────────────────────────────────────────

const DEMO_PROMPTS = [
  {
    label: 'Challenge 1 — SpeoCare T60 (tributyrin ≥60%)',
    value: 'Challenge 1',
    description: 'US 1000t · EU 500t · India 500t · SA 100t',
  },
  {
    label: 'Challenge 2 — Phytogenic / Eimeria',
    value: 'Challenge 2',
    description: 'Saponin-rich, no pesticides · same markets',
  },
  {
    label: 'Bonus — Post-weaning piglet diarrhea',
    value: 'Bonus challenge',
    description: 'Formic acid 50% + chili 3% · toll manufacturing',
  },
]

const GREETING: Message = {
  role: 'assistant',
  content:
    "Hello! I'm your Partner Discovery Co-Pilot.\n\n" +
    "Tell me what you're looking for — just describe it naturally, like you would to a colleague. " +
    "I'll search industry forums and trade databases to find the right manufacturing partners.\n\n" +
    "You can also click one of the demo challenges below to get started.",
  timestamp: Date.now(),
}

const SEARCH_STEPS = [
  {
    title: 'Parsing request',
    detail: 'Extracting product specs, quality constraints, and target markets.',
  },
  {
    title: 'Scanning forums',
    detail: 'Checking industry discussions for supplier mentions and relationship clues.',
  },
  {
    title: 'Matching producers',
    detail: 'Cross-checking potential suppliers against certification evidence.',
  },
  {
    title: 'Classifying entities',
    detail: 'Separating producers from distributors, traders, and competitors.',
  },
  {
    title: 'Ranking shortlist',
    detail: 'Scoring fit, risk, and preparing graph-ready candidate output.',
  },
]

// ── Helpers ───────────────────────────────────────────────────────────────────

function MessageBubble({ msg }: { msg: Message }) {
  const isUser = msg.role === 'user'
  return (
    <div className={`flex ${isUser ? 'justify-end' : 'justify-start'}`}>
      {!isUser && (
        <div className="mr-2 mt-1 flex h-7 w-7 flex-shrink-0 items-center justify-center rounded-full bg-evonik-teal/20 text-xs font-bold text-evonik-teal">
          AI
        </div>
      )}
      <div
        className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-relaxed ${
          isUser
            ? 'rounded-tr-sm bg-evonik-purple/80 text-white'
            : 'rounded-tl-sm bg-slate-800/80 text-slate-100'
        }`}
        style={{ whiteSpace: 'pre-wrap', wordBreak: 'break-word' }}
      >
        {msg.content}
      </div>
    </div>
  )
}

function TypingIndicator() {
  return (
    <div className="flex justify-start">
      <div className="mr-2 mt-1 flex h-7 w-7 flex-shrink-0 items-center justify-center rounded-full bg-evonik-teal/20 text-xs font-bold text-evonik-teal">
        AI
      </div>
      <div className="flex items-center gap-1 rounded-2xl rounded-tl-sm bg-slate-800/80 px-4 py-3">
        <span className="h-2 w-2 animate-bounce rounded-full bg-slate-400 [animation-delay:0ms]" />
        <span className="h-2 w-2 animate-bounce rounded-full bg-slate-400 [animation-delay:150ms]" />
        <span className="h-2 w-2 animate-bounce rounded-full bg-slate-400 [animation-delay:300ms]" />
      </div>
    </div>
  )
}

// ── Main Page ─────────────────────────────────────────────────────────────────

export default function HomePage() {
  const [messages, setMessages] = useState<Message[]>([GREETING])
  const [input, setInput] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [graphData, setGraphData] = useState<GraphData | null>(null)
  const [candidates, setCandidates] = useState<CompanyResult[]>([])
  const [intel, setIntel] = useState<CompanyResult[]>([])
  const [graphFilter, setGraphFilter] = useState<'all' | 'producers' | 'available'>('all')
  const [intelOpen, setIntelOpen] = useState(false)
  const [progressStep, setProgressStep] = useState(0)
  const [elapsedSeconds, setElapsedSeconds] = useState(0)
  const [activeQuery, setActiveQuery] = useState('')
  const [showProgressPanel, setShowProgressPanel] = useState(false)
  const [progressStatus, setProgressStatus] = useState<'idle' | 'running' | 'done' | 'error'>(
    'idle',
  )
  const [lastPhase, setLastPhase] = useState('intake')
  const [executionReport, setExecutionReport] = useState<ChatResponse['execution_report'] | null>(
    null,
  )
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLInputElement>(null)

  const [sessionId] = useState<string>(() => {
    if (typeof window === 'undefined') return 'default'
    const stored = localStorage.getItem('evonic_session')
    if (stored) return stored
    const id = crypto.randomUUID()
    localStorage.setItem('evonic_session', id)
    return id
  })

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, isLoading])

  useEffect(() => {
    if (!isLoading) return

    const startedAt = Date.now()
    setElapsedSeconds(0)

    const elapsedTimer = window.setInterval(() => {
      setElapsedSeconds(Math.floor((Date.now() - startedAt) / 1000))
    }, 1000)

    const stepTimer = window.setInterval(() => {
      setProgressStep(prev => Math.min(prev + 1, SEARCH_STEPS.length - 1))
    }, 1700)

    return () => {
      window.clearInterval(elapsedTimer)
      window.clearInterval(stepTimer)
    }
  }, [isLoading])

  const sendMessage = async (text: string) => {
    if (!text.trim() || isLoading) return

    const trimmed = text.trim()
    const userMsg: Message = { role: 'user', content: text, timestamp: Date.now() }
    setMessages(prev => [...prev, userMsg])
    setInput('')
    setIsLoading(true)
    setProgressStep(0)
    setActiveQuery(trimmed)
    setShowProgressPanel(true)
    setProgressStatus('running')

    try {
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: trimmed, session_id: sessionId }),
      })
      const data: ChatResponse = await res.json()

      setMessages(prev => [
        ...prev,
        { role: 'assistant', content: data.response, timestamp: Date.now() },
      ])
      if (data.phase) setLastPhase(data.phase)

      if (data.graph_data && data.graph_data.nodes.length > 0) {
        setGraphData(data.graph_data)
      }
      if (data.candidates?.length) setCandidates(data.candidates)
      if (data.intel?.length) setIntel(data.intel)
      setExecutionReport(data.execution_report ?? null)
      setProgressStep(SEARCH_STEPS.length - 1)
      setProgressStatus('done')
    } catch {
      setLastPhase('error')
      setProgressStatus('error')
      setMessages(prev => [
        ...prev,
        {
          role: 'assistant',
          content: 'Connection error — check the backend is running on port 8000.',
          timestamp: Date.now(),
        },
      ])
    } finally {
      setIsLoading(false)
      inputRef.current?.focus()
    }
  }

  const handleNodeClick = (nodeId: string, label: string) => {
    void sendMessage(
      `Tell me more about ${label} — what do we know about their production capacity, existing partnerships, and availability?`,
    )
  }

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      void sendMessage(input)
    }
  }

  const hasResults = candidates.length > 0 || intel.length > 0
  const rankedCompanies = [...candidates, ...intel]
    .sort((a, b) => (b.score ?? 0) - (a.score ?? 0))
    .map((company, idx) => ({ ...company, rank: idx + 1 }))

  return (
    <div className="flex h-screen overflow-hidden bg-slate-950 text-slate-100">
      {/* ── LEFT: Chat Panel ─────────────────────────────────────────────── */}
      <div className="flex w-1/2 flex-col border-r border-slate-800">
        {/* Header */}
        <div className="flex-shrink-0 border-b border-slate-800 px-6 py-4">
          <p className="text-xs font-medium uppercase tracking-widest text-evonik-purple">
            Evonik Specialty Nutrition
          </p>
          <h1 className="mt-0.5 text-lg font-bold">Partner Discovery Co-Pilot</h1>
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto px-5 py-4">
          <div className="space-y-4">
            {messages.map((msg, i) => (
              <MessageBubble key={i} msg={msg} />
            ))}
            {isLoading && <TypingIndicator />}
            <div ref={messagesEndRef} />
          </div>

          {/* Demo buttons — show when only the greeting is visible */}
          {messages.length === 1 && !isLoading && (
            <div className="mt-6 space-y-2">
              <p className="text-xs uppercase tracking-wide text-slate-500">Demo challenges</p>
              {DEMO_PROMPTS.map(p => (
                <button
                  key={p.value}
                  type="button"
                  onClick={() => void sendMessage(p.value)}
                  className="w-full rounded-xl border border-slate-700 bg-slate-900/60 px-4 py-3 text-left hover:border-evonik-teal/50 hover:bg-slate-800/60 transition-colors"
                >
                  <p className="text-sm font-medium text-slate-200">{p.label}</p>
                  <p className="mt-0.5 text-xs text-slate-500">{p.description}</p>
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Input */}
        <div className="flex-shrink-0 border-t border-slate-800 px-5 py-4">
          <div className="flex gap-2">
            <input
              ref={inputRef}
              type="text"
              value={input}
              onChange={e => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Describe what you need…"
              disabled={isLoading}
              className="min-w-0 flex-1 rounded-xl border border-slate-700 bg-slate-900 px-4 py-2.5 text-sm text-slate-100 placeholder-slate-500 outline-none focus:border-evonik-teal transition-colors disabled:opacity-50"
            />
            <button
              type="button"
              onClick={() => void sendMessage(input)}
              disabled={isLoading || !input.trim()}
              className="flex-shrink-0 rounded-xl bg-evonik-teal px-4 py-2.5 text-sm font-semibold text-white transition-opacity hover:opacity-90 disabled:opacity-40"
            >
              Send
            </button>
          </div>
        </div>
      </div>

      {/* ── RIGHT: Graph + Results Panel ─────────────────────────────────── */}
      <div className="flex w-1/2 flex-col overflow-hidden">
        {/* Compact top progress */}
        {showProgressPanel && (
          <div className="flex-shrink-0 border-b border-slate-800 bg-slate-900/70 px-5 py-3">
            <div className="flex items-center justify-between gap-3">
              <p className="truncate text-xs font-semibold uppercase tracking-wide text-evonik-teal">
                {progressStatus === 'running'
                  ? `Searching: ${SEARCH_STEPS[progressStep]?.title ?? 'Working'}`
                  : progressStatus === 'done'
                    ? 'Search completed'
                    : progressStatus === 'error'
                      ? 'Search failed'
                      : 'Search idle'}
              </p>
              <p className="text-xs text-slate-400">
                {progressStatus === 'running'
                  ? `${elapsedSeconds}s`
                  : progressStatus === 'done'
                    ? 'done'
                    : progressStatus === 'error'
                      ? 'failed'
                      : 'idle'}
              </p>
            </div>
            <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
              <div
                className={`h-full rounded-full transition-all duration-500 ${
                  progressStatus === 'error' ? 'bg-amber-500' : 'bg-evonik-teal'
                }`}
                style={{
                  width: `${
                    progressStatus === 'error'
                      ? Math.max(((progressStep + 1) / SEARCH_STEPS.length) * 100, 35)
                      : ((progressStep + 1) / SEARCH_STEPS.length) * 100
                  }%`,
                }}
              />
            </div>
            {executionReport && (
              <p className="mt-2 text-[11px] text-slate-400">
                Crawled: {executionReport.sources_crawled} · Forum hits:{' '}
                {executionReport.forum_companies_found} · Candidates:{' '}
                {executionReport.candidate_count}
              </p>
            )}
          </div>
        )}

        {/* Graph header + filters */}
        <div className="flex-shrink-0 border-b border-slate-800 px-5 py-3">
          <div className="flex items-center justify-between">
            <p className="text-xs font-medium uppercase tracking-wide text-slate-500">
              Partner Network
              {graphData && (
                <span className="ml-2 text-evonik-teal">
                  {graphData.nodes.length} companies · {graphData.edges.length} links
                </span>
              )}
            </p>
            <div className="flex gap-1">
              {(['all', 'producers', 'available'] as const).map(f => (
                <button
                  key={f}
                  type="button"
                  onClick={() => setGraphFilter(f)}
                  className={`rounded-lg px-2.5 py-1 text-xs capitalize transition-colors ${
                    graphFilter === f
                      ? 'bg-evonik-teal text-white'
                      : 'bg-slate-800 text-slate-400 hover:bg-slate-700'
                  }`}
                >
                  {f}
                </button>
              ))}
            </div>
          </div>
          {!isLoading && (
            <p className="mt-2 text-[11px] uppercase tracking-wide text-slate-600">
              Latest phase: <span className="text-slate-400">{lastPhase}</span>
            </p>
          )}
        </div>

        {/* Graph */}
        <div className="flex-shrink-0 border-b border-slate-800" style={{ height: '42%' }}>
          <PartnerGraph
            data={graphData}
            onNodeClick={handleNodeClick}
            activeFilter={graphFilter}
          />
        </div>

        {/* Results — scrollable */}
        <div className="flex-1 overflow-y-auto px-5 py-4">
          {!hasResults && (
            <div className="flex h-full items-center justify-center">
              <p className="text-sm text-slate-600">
                Results will appear here after your search
              </p>
            </div>
          )}

          {rankedCompanies.length > 0 && (
            <section className="mb-6">
              <div className="mb-3 flex items-center gap-2">
                <div className="h-2 w-2 rounded-full bg-evonik-purple" />
                <h2 className="text-xs font-semibold uppercase tracking-wide text-slate-400">
                  Ranked Company Summary
                </h2>
                <span className="rounded-full bg-evonik-purple/20 px-2 py-0.5 text-xs text-evonik-purple">
                  {rankedCompanies.length}
                </span>
              </div>
              <div className="overflow-hidden rounded-xl border border-slate-800">
                <table className="w-full text-left text-sm">
                  <thead className="bg-slate-900/90 text-xs uppercase tracking-wide text-slate-400">
                    <tr>
                      <th className="px-3 py-2">Rank</th>
                      <th className="px-3 py-2">Company</th>
                      <th className="px-3 py-2">Country</th>
                      <th className="px-3 py-2">Score</th>
                      <th className="px-3 py-2">Type</th>
                      <th className="px-3 py-2">Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {rankedCompanies.map((c) => (
                      <tr
                        key={`${c.company}-${c.rank}`}
                        className="border-t border-slate-800 bg-slate-900/40 hover:bg-slate-800/50"
                      >
                        <td className="px-3 py-2 text-slate-400">{c.rank}</td>
                        <td className="px-3 py-2 font-medium text-slate-200">{c.company}</td>
                        <td className="px-3 py-2 text-slate-300">{c.country || "-"}</td>
                        <td className="px-3 py-2 text-evonik-teal">{c.score ?? 0}</td>
                        <td className="px-3 py-2 text-slate-300">
                          {c.entity_type || "unknown"}
                        </td>
                        <td className="px-3 py-2">
                          {c.is_open ? (
                            <span className="rounded bg-emerald-900/60 px-2 py-0.5 text-xs text-emerald-300">
                              open
                            </span>
                          ) : (
                            <span className="rounded bg-slate-800 px-2 py-0.5 text-xs text-slate-400">
                              review
                            </span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          )}

          {false && candidates.length > 0 && (
            <section className="mb-6">
              <div className="mb-3 flex items-center gap-2">
                <div className="h-2 w-2 rounded-full bg-evonik-teal" />
                <h2 className="text-xs font-semibold uppercase tracking-wide text-slate-400">
                  Partnership Candidates
                </h2>
                <span className="rounded-full bg-evonik-teal/20 px-2 py-0.5 text-xs text-evonik-teal">
                  {candidates.length}
                </span>
              </div>
              <div className="space-y-3">
                {candidates.map((c, i) => (
                  <CompanyCard
                    key={`${c.company}-${i}`}
                    company={c}
                    group="candidate"
                    onClick={name =>
                      void sendMessage(
                        `Tell me more about ${name} — what do we know about their production capacity, existing partnerships, and availability?`,
                      )
                    }
                  />
                ))}
              </div>
            </section>
          )}

          {false && intel.length > 0 && (
            <section>
              <button
                type="button"
                className="mb-3 flex w-full items-center gap-2"
                onClick={() => setIntelOpen(o => !o)}
              >
                <div className="h-2 w-2 rounded-full bg-amber-500" />
                <h2 className="text-xs font-semibold uppercase tracking-wide text-slate-400">
                  Market Intelligence
                </h2>
                <span className="rounded-full bg-amber-900/40 px-2 py-0.5 text-xs text-amber-400">
                  {intel.length}
                </span>
                <span className="ml-auto text-slate-500">{intelOpen ? '▴' : '▾'}</span>
              </button>
              {intelOpen && (
                <div className="space-y-3">
                  {intel.map((c, i) => (
                    <CompanyCard
                      key={`${c.company}-${i}`}
                      company={c}
                      group="intel"
                      onClick={name =>
                        void sendMessage(
                          `Tell me about ${name} — are they a distributor or producer? Who do they distribute for?`,
                        )
                      }
                    />
                  ))}
                </div>
              )}
            </section>
          )}
        </div>
      </div>
    </div>
  )
}
