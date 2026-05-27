'use client'

interface CompanyData {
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
}

interface CompanyCardProps {
  company: CompanyData
  group: 'candidate' | 'intel'
  onClick?: (name: string) => void
}

const TAG_COLORS: Record<string, string> = {
  'PRODUCER': 'bg-teal-900/60 text-teal-300 border-teal-700',
  'HIDDEN CHAMPION': 'bg-teal-900/60 text-teal-300 border-teal-700',
  'DISTRIBUTOR': 'bg-amber-900/60 text-amber-300 border-amber-700',
  'TRADER': 'bg-amber-900/60 text-amber-300 border-amber-700',
  'COMPETITOR': 'bg-red-900/60 text-red-300 border-red-700',
  'EXCLUSIVE LOCKED': 'bg-red-900/60 text-red-300 border-red-700',
  'AVAILABLE': 'bg-emerald-900/60 text-emerald-300 border-emerald-700',
}

function tagColor(tag: string): string {
  return TAG_COLORS[tag] ?? 'bg-slate-800 text-slate-300 border-slate-600'
}

export default function CompanyCard({ company, group, onClick }: CompanyCardProps) {
  const borderColor = group === 'candidate' ? 'border-l-evonik-teal' : 'border-l-amber-500'
  const scorePct = Math.min(100, Math.max(0, company.score))
  const scoreColor =
    scorePct >= 60
      ? 'bg-emerald-500'
      : scorePct >= 30
      ? 'bg-evonik-teal'
      : 'bg-amber-500'

  return (
    <div
      className={`rounded-xl border border-slate-800 border-l-4 ${borderColor} bg-slate-900/70 p-4 cursor-pointer hover:bg-slate-800/60 transition-colors`}
      onClick={() => onClick?.(company.company)}
    >
      {/* Header row */}
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2 flex-wrap">
            <h3 className="font-semibold text-slate-100 truncate">{company.company}</h3>
            {company.is_open && (
              <span className="flex-shrink-0 rounded-full bg-emerald-900/70 border border-emerald-600 px-2 py-0.5 text-xs font-bold text-emerald-300">
                ✓ OPEN
              </span>
            )}
          </div>
          {company.country && (
            <p className="mt-0.5 text-xs text-slate-500">{company.country}</p>
          )}
        </div>
        <div className="flex-shrink-0 text-right">
          <p className="text-xl font-bold text-evonik-teal">{scorePct}</p>
          <p className="text-xs text-slate-500">score</p>
        </div>
      </div>

      {/* Score bar */}
      <div className="mt-2 h-1 rounded-full bg-slate-800 overflow-hidden">
        <div
          className={`h-full rounded-full ${scoreColor} transition-all`}
          style={{ width: `${scorePct}%` }}
        />
      </div>

      {/* Tags */}
      {company.tags.length > 0 && (
        <div className="mt-2 flex flex-wrap gap-1">
          {company.tags.map(tag => (
            <span
              key={tag}
              className={`rounded border px-1.5 py-0.5 text-xs ${tagColor(tag)}`}
            >
              {tag}
            </span>
          ))}
        </div>
      )}

      {/* Rationale or intel value */}
      {(company.rationale || company.intel_value) && (
        <p className="mt-2 text-xs text-slate-400 leading-relaxed">
          {company.intel_value ?? company.rationale}
        </p>
      )}

      {/* Products */}
      {company.products && company.products.length > 0 && (
        <p className="mt-1.5 text-xs text-slate-500">
          Products: {company.products.join(', ')}
        </p>
      )}

      {/* Footer: source + partner count */}
      <div className="mt-2 flex items-center justify-between">
        <div className="flex items-center gap-2">
          {company.source_url ? (
            <a
              href={company.source_url}
              target="_blank"
              rel="noopener noreferrer"
              className="text-xs text-evonik-teal hover:underline"
              onClick={e => e.stopPropagation()}
            >
              {company.source ?? 'source'} ↗
            </a>
          ) : (
            <span className="text-xs text-slate-600">{company.source ?? ''}</span>
          )}
        </div>
        {company.partner_count !== undefined && (
          <span className="text-xs text-slate-600">
            {company.partner_count === 0
              ? 'No known partners'
              : `${company.partner_count} partner(s)`}
          </span>
        )}
      </div>
    </div>
  )
}
