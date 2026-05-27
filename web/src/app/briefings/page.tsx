const sections = [
  ['⌘', 'Company overview', 'Supplier snapshot, capabilities, facilities, and track record.'],
  ['✣', 'Product match', 'How the product meets your needs and success criteria.'],
  ['▤', 'Specifications', 'Key specs, composition, and analytical data.'],
  ['▱', 'Certifications', 'Quality, safety, and management system certificates.'],
  ['▥', 'Regulatory status by market', 'Registration and compliance status across key markets.'],
  ['▱', 'Quality & contamination checks', 'Internal quality checks and third-party test results.'],
  ['▤', 'Source evidence', 'Supporting documents and references.'],
  ['?', 'Open questions', 'Items needing expert input or supplier follow-up.'],
]

export default function BriefingsPage() {
  return (
    <div className="grid grid-cols-[minmax(0,1fr)_340px] gap-6 p-8">
      <section className="space-y-5">
        <div>
          <h2 className="text-2xl font-bold text-[var(--evonik-purple)]">Expert briefing package</h2>
          <p className="mt-1 text-[var(--text-secondary)]">
            Review your generated dossier and share it with the right experts.
          </p>
        </div>

        <div className="flex items-center gap-3 rounded-xl border border-[var(--border)] bg-white p-3 shadow-sm">
          <span className="px-3 text-sm font-bold text-[var(--evonik-purple)]">Selected cases</span>
          <span className="rounded-lg border border-[var(--border)] px-5 py-2 text-sm font-bold">CASE 1 SpeoCare T60</span>
          <span className="rounded-lg bg-[var(--evonik-purple)] px-5 py-2 text-sm font-bold text-white">CASE 2 Phytogenic / Eimeria ✓</span>
          <button className="ml-auto rounded-lg border border-[var(--border)] px-5 py-2">＋ Add case</button>
        </div>

        <div className="rounded-xl border border-[var(--border)] bg-white p-6 shadow-sm">
          <div className="flex items-center gap-3">
            <h3 className="text-lg font-bold text-[var(--evonik-purple)]">Dossier preview</h3>
            <span className="rounded bg-green-100 px-2 py-1 text-sm font-semibold text-green-700">Ready for review</span>
          </div>

          <div className="mt-6 grid grid-cols-[1.2fr_1fr] gap-6">
            <div className="overflow-hidden rounded-xl border border-[var(--border)]">
              {sections.map((section, index) => (
                <div key={section[1]} className="flex items-center gap-4 border-b border-[var(--border)] p-4 last:border-b-0">
                  <span className="w-8 text-2xl text-[var(--evonik-purple)]">{section[0]}</span>
                  <div>
                    <p className="font-bold text-[var(--evonik-purple)]">{index + 1}. {section[1]}</p>
                    <p className="mt-1 text-sm text-[var(--text-secondary)]">{section[2]}</p>
                  </div>
                  <span className="ml-auto text-2xl text-[var(--text-muted)]">›</span>
                </div>
              ))}
            </div>

            <div>
              <div className="relative flex h-[520px] flex-col rounded-xl border border-[var(--border)] bg-white p-10 shadow-sm">
                <div className="text-[var(--evonik-purple)]">
                  <p className="text-2xl font-black">evonik</p>
                  <p className="mt-14 text-xl font-bold">Expert Briefing Package</p>
                  <p className="mt-2 font-bold">Phytogenic / Eimeria</p>
                  <span className="mt-6 inline-block rounded bg-[var(--evonik-purple)] px-3 py-1 text-sm font-bold text-white">CASE 2</span>
                </div>
                <div className="mt-8 space-y-5 text-sm">
                  <p><strong>Supplier</strong><br />PhytoNutrition GmbH</p>
                  <p><strong>Dossier date</strong><br />May 22, 2025</p>
                  <p><strong>Prepared for</strong><br />Evonik Specialty Nutrition</p>
                  <p><strong>Prepared by</strong><br />Partner Discovery Co-Pilot</p>
                </div>
                <div className="absolute bottom-0 right-0 h-72 w-40 rounded-tl-full bg-gradient-to-t from-[#E6B8EA] to-transparent opacity-70" />
              </div>
              <button className="mt-4 rounded-lg border border-[var(--border)] px-6 py-3 font-semibold text-[var(--evonik-purple)]">
                View full preview ↗
              </button>
            </div>
          </div>

          <div className="ml-auto mt-5 max-w-[460px] rounded-xl border border-[var(--border)] p-4">
            <h4 className="font-bold text-[var(--evonik-purple)]">Source evidence (8)</h4>
            <div className="mt-4 grid grid-cols-5 gap-3 text-center text-xs">
              {['SDS PDF', 'TDS PDF', 'Brochure PDF', 'Label photo JPG', 'Add more'].map((item, index) => (
                <div key={item} className="rounded-lg border border-[var(--border)] bg-[var(--surface-muted)] p-3">
                  <div className="mx-auto mb-2 flex h-12 w-12 items-center justify-center rounded bg-white text-xl">
                    {index === 4 ? '+' : '▤'}
                  </div>
                  {item}
                </div>
              ))}
            </div>
          </div>
        </div>

        <div className="flex items-center justify-between rounded-xl border border-[var(--border)] bg-white p-4 text-[var(--text-secondary)]">
          <span>ⓘ Questions or missing information? Send follow-up to the supplier.</span>
          <button className="rounded-lg border border-[var(--border)] px-5 py-2 font-semibold text-[var(--text-primary)]">Send follow-up</button>
        </div>
      </section>

      <aside className="space-y-6">
        <div className="rounded-xl border border-[var(--border)] bg-white p-6 shadow-sm">
          <h3 className="text-xl font-bold text-[var(--evonik-purple)]">Share with experts</h3>
          <p className="mt-2 text-sm text-[var(--text-secondary)]">
            Route the briefing package to the right experts for review.
          </p>
          <div className="mt-5 space-y-4">
            {[
              ['Regulatory', 'Review market access and compliance status.', 'Ready for review'],
              ['Quality', 'Assess quality, specifications, and certifications.', 'Missing evidence'],
              ['Supply Chain', 'Evaluate supply reliability, capacity, and logistics.', 'Follow-up needed'],
            ].map(item => (
              <div key={item[0]} className="rounded-xl border border-[var(--border)] p-4">
                <div className="flex items-center gap-4">
                  <span className="flex h-12 w-12 items-center justify-center rounded-full bg-[#F7EAF8] text-2xl text-[var(--evonik-purple)]">▱</span>
                  <div>
                    <p className="font-bold">{item[0]}</p>
                    <p className="text-sm text-[var(--text-secondary)]">{item[1]}</p>
                  </div>
                  <span className="ml-auto text-2xl text-[var(--evonik-purple)]">›</span>
                </div>
                <span className="ml-16 mt-3 inline-block rounded bg-green-50 px-3 py-1 text-sm text-green-700">{item[2]}</span>
              </div>
            ))}
          </div>
          <button className="mt-5 rounded-lg border border-[var(--evonik-purple)] px-6 py-3 font-bold text-[var(--evonik-purple)]">Manage workflow</button>
        </div>

        <div className="rounded-xl border border-[var(--border)] bg-white p-6 shadow-sm">
          <h3 className="text-xl font-bold text-[var(--evonik-purple)]">Next steps</h3>
          <p className="mt-2 text-sm text-[var(--text-secondary)]">Finalize the dossier and share with your experts.</p>
          <button className="mt-6 h-12 w-full rounded-lg bg-[var(--evonik-purple)] font-bold text-white">⌁ Share with experts</button>
          <button className="mt-3 h-12 w-full rounded-lg border border-[var(--evonik-purple)] font-bold text-[var(--evonik-purple)]">⇩ Export PDF</button>
          <p className="mt-3 text-xs text-[var(--text-muted)]">PDF includes all sections and attachments.</p>
        </div>
      </aside>
    </div>
  )
}
