const shortlist = [
  ['NutraScience Labs', 'Manufacturer', 'India', '92%', 'High'],
  ['BioVetica GmbH', 'Manufacturer', 'Germany', '88%', 'High'],
  ['AgriWell Solutions', 'Distributor', 'South Africa', '76%', 'Medium'],
  ['PhytoLab Analytics', 'Service', 'Netherlands', '72%', 'Medium'],
  ['GreenField Exports', 'Distributor', 'Brazil', '68%', 'Medium'],
]

export default function DiscoverPage() {
  return (
    <div className="grid grid-cols-[270px_minmax(0,1fr)_320px] gap-5 p-8">
      <aside className="space-y-4">
        <div>
          <h2 className="text-2xl font-bold text-[var(--evonik-purple)]">
            Partner network explorer
          </h2>
          <p className="mt-1 text-sm text-[var(--text-secondary)]">
            Explore relationships, uncover hidden champions, and validate opportunities.
          </p>
        </div>
        <div className="rounded-xl border border-[var(--border)] bg-white p-4 shadow-sm">
          <div className="flex items-center justify-between">
            <h3 className="font-bold text-[var(--evonik-purple)]">Shortlist (12)</h3>
            <span className="text-xs text-[var(--text-muted)]">Sort by: Relevance⌄</span>
          </div>
          <div className="mt-4 space-y-3">
            {shortlist.map(item => (
              <div key={item[0]} className="rounded-xl border border-[var(--border)] bg-white p-4 shadow-sm">
                <div className="flex items-start justify-between">
                  <div>
                    <p className="font-bold text-[var(--evonik-purple)]">{item[0]}</p>
                    <p className="mt-2 text-sm">{item[1]} · {item[2]}</p>
                  </div>
                  <span className="rounded-full bg-green-50 px-2 py-1 text-xs font-semibold text-green-700">{item[4]}</span>
                </div>
                <div className="mt-4 grid grid-cols-2 gap-4 text-sm">
                  <div>
                    <p>Match</p>
                    <p className="font-bold">{item[3]}</p>
                  </div>
                  <div>
                    <p>Evidence</p>
                    <div className="mt-2 flex gap-1">
                      {[0, 1, 2, 3].map(i => <span key={i} className="h-1.5 flex-1 rounded bg-[var(--evonik-purple)]" />)}
                      <span className="h-1.5 flex-1 rounded bg-gray-200" />
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
          <button className="mt-4 font-bold text-[var(--evonik-purple)]">View full shortlist →</button>
        </div>
      </aside>

      <section className="space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex gap-3">
            {['CASE 1 SpeoCare T60 ×', 'CASE 2 Phytogenic / Eimeria ×'].map(item => (
              <span key={item} className="rounded-lg border border-[var(--border)] bg-white px-3 py-2 text-sm font-semibold">
                {item}
              </span>
            ))}
          </div>
          <div className="flex gap-3">
            <button className="rounded-lg border border-[var(--border)] bg-white px-4 py-2 font-semibold text-[var(--evonik-purple)]">☆ Save view</button>
            <button className="rounded-lg border border-[var(--border)] bg-white px-4 py-2">⋯</button>
          </div>
        </div>

        <div className="grid grid-cols-5 gap-3">
          {['Product category', 'Region', 'Company type', 'Certification', 'Evidence confidence'].map(filter => (
            <button key={filter} className="rounded-lg border border-[var(--border)] bg-white p-4 text-left text-sm shadow-sm">
              <p className="text-[var(--text-muted)]">{filter}</p>
              <p className="mt-2 font-semibold">All ⌄</p>
            </button>
          ))}
        </div>

        <div className="rounded-xl border border-[var(--border)] bg-white p-5 shadow-sm">
          <div className="grid grid-cols-5 border-b border-[var(--border)] pb-4 text-center">
            {['128 Companies', '214 Products', '86 Distributors', '62 Certifications', '42 Countries'].map(item => (
              <div key={item}>
                <p className="text-xl font-bold">{item.split(' ')[0]}</p>
                <p className="text-sm text-[var(--text-secondary)]">{item.split(' ').slice(1).join(' ')}</p>
              </div>
            ))}
          </div>

          <div className="relative mt-6 h-[620px] overflow-hidden rounded-xl bg-[radial-gradient(circle,#E5E7EB_1px,transparent_1px)] [background-size:24px_24px]">
            <svg className="absolute inset-0 h-full w-full">
              <line x1="50%" y1="50%" x2="24%" y2="24%" stroke="#7A1E8B" strokeWidth="2" />
              <line x1="50%" y1="50%" x2="72%" y2="30%" stroke="#009999" strokeWidth="2" />
              <line x1="50%" y1="50%" x2="30%" y2="76%" stroke="#7A1E8B" strokeWidth="2" />
              <line x1="50%" y1="50%" x2="70%" y2="74%" stroke="#999" strokeDasharray="5 5" />
            </svg>
            <div className="absolute left-1/2 top-1/2 flex h-28 w-28 -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full bg-[var(--evonik-purple)] text-center font-bold text-white shadow-xl">
              SpeoCare<br />T60
            </div>
            {[
              ['NutraScience Labs', '24%', '24%', 'h-24 w-24'],
              ['GlobalVet Dist.', '72%', '30%', 'h-20 w-20'],
              ['AgriWell Solutions', '30%', '76%', 'h-20 w-20'],
              ['BioVetica GmbH', '18%', '42%', 'h-20 w-20'],
              ['PhytoLab Analytics', '72%', '72%', 'h-20 w-20'],
              ['India', '78%', '44%', 'h-16 w-16'],
              ['FAMI-QS', '35%', '50%', 'h-16 w-16'],
            ].map(node => (
              <div
                key={node[0]}
                className={`absolute ${node[3]} flex -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full border border-[#D8A8D8] bg-[#F8EAF8] p-2 text-center text-xs font-semibold text-[var(--text-primary)] shadow-sm`}
                style={{ left: node[1], top: node[2] }}
              >
                {node[0]}
              </div>
            ))}
            <div className="absolute bottom-4 left-4 flex gap-2 rounded-lg border border-[var(--border)] bg-white p-2">
              <button className="px-3">−</button>
              <span className="px-3">100%</span>
              <button className="px-3">＋</button>
            </div>
          </div>
        </div>
      </section>

      <aside className="space-y-4">
        <div className="rounded-xl border border-[var(--border)] bg-white p-5 shadow-sm">
          <div className="flex justify-between">
            <h3 className="text-lg font-bold text-[var(--evonik-purple)]">NutraScience Labs</h3>
            <span>×</span>
          </div>
          <span className="mt-4 inline-block rounded-full bg-green-50 px-3 py-1 text-sm font-semibold text-green-700">High confidence</span>
          <p className="mt-5 text-sm leading-6 text-[var(--text-secondary)]">
            Manufacturer · India · specializes in yeast-based feed ingredients and postbiotics for
            animal nutrition.
          </p>
          <div className="mt-5 rounded-lg border border-[var(--border)] p-4">
            <h4 className="font-bold text-[var(--evonik-purple)]">Product match</h4>
            <p className="mt-3 flex justify-between"><span>SpeoCare T60</span><strong>92%</strong></p>
            <p className="mt-2 flex justify-between"><span>SpeoCare T40</span><strong>78%</strong></p>
          </div>
          <div className="mt-4 rounded-lg border border-[var(--border)] p-4">
            <h4 className="font-bold text-[var(--evonik-purple)]">Distributors (3)</h4>
            <p className="mt-3">GlobalVet Distributors · Singapore</p>
            <p className="mt-2">NutriTrade Asia · Malaysia</p>
          </div>
          <button className="mt-5 h-12 w-full rounded-lg border border-[var(--evonik-purple)] font-bold text-[var(--evonik-purple)]">☆ Add to shortlist</button>
        </div>
      </aside>
    </div>
  )
}
