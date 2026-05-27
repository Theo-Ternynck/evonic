export default function TopBar() {
  return (
    <header className="fixed left-[220px] right-0 top-0 z-30 flex h-[76px] items-center justify-between border-b border-[var(--border)] bg-white px-8 shadow-sm">
      <div>
        <h1 className="text-xl font-bold text-[var(--evonik-purple)]">
          Partner Discovery Co-Pilot
        </h1>
        <p className="text-sm text-[var(--text-secondary)]">Evonik Specialty Nutrition</p>
      </div>

      <div className="flex items-center gap-5 text-sm text-[var(--text-secondary)]">
        <button type="button" className="flex items-center gap-2 hover:text-[var(--evonik-purple)]">
          <span className="flex h-6 w-6 items-center justify-center rounded-full border border-gray-400 text-xs">
            ?
          </span>
          Help
        </button>
        <button
          type="button"
          className="relative flex h-9 w-9 items-center justify-center border-l border-[var(--border)] text-xl"
          aria-label="Notifications"
        >
          ♧
          <span className="absolute right-0 top-0 flex h-4 w-4 items-center justify-center rounded-full bg-[var(--evonik-purple)] text-[10px] font-bold text-white">
            3
          </span>
        </button>
        <button type="button" className="flex items-center gap-2">
          <span className="flex h-10 w-10 items-center justify-center rounded-full bg-[var(--evonik-purple)] font-bold text-white">
            AS
          </span>
          <span>⌄</span>
        </button>
      </div>
    </header>
  )
}
