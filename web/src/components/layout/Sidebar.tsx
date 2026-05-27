'use client'

import Link from 'next/link'
import { usePathname } from 'next/navigation'

const navItems = [
  { label: 'Home', href: '/', icon: '⌂' },
  { label: 'Discover', href: '/discover', icon: '⌕' },
  { label: 'Partners', href: '/partners', icon: '♙' },
  { label: 'Comparisons', href: '/comparisons', icon: '▥' },
  { label: 'Briefings', href: '/briefings', icon: '▤' },
  { label: 'Projects', href: '/projects', icon: '□' },
  { label: 'Alerts', href: '/alerts', icon: '♢' },
]

function isActive(pathname: string, href: string) {
  if (href === '/') return pathname === '/'
  return pathname.startsWith(href)
}

export default function Sidebar() {
  const pathname = usePathname()

  return (
    <aside className="fixed inset-y-0 left-0 z-40 flex w-[220px] flex-col border-r border-[var(--border)] bg-white">
      <div className="flex h-[76px] items-center border-b border-[var(--border)] px-5">
        <div>
          <div className="flex items-center gap-2 text-[28px] font-black tracking-tight text-[var(--evonik-purple)]">
            <span className="flex h-8 w-8 items-center justify-center rounded-full border-4 border-[var(--evonik-purple)] text-base">
              e
            </span>
            evonik
          </div>
          <p className="-mt-1 pl-10 text-[9px] font-semibold text-[var(--text-muted)]">
            Leading Beyond Chemistry
          </p>
        </div>
      </div>

      <nav className="flex-1 px-3 py-5">
        <div className="space-y-1">
          {navItems.map(item => {
            const active = isActive(pathname, item.href)
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex h-11 items-center gap-3 rounded-lg px-3 text-sm transition-colors ${
                  active
                    ? 'bg-[#F5EAF7] font-semibold text-[var(--evonik-purple)]'
                    : 'text-[var(--text-secondary)] hover:bg-[var(--surface-muted)]'
                }`}
              >
                <span className="w-6 text-xl leading-none">{item.icon}</span>
                {item.label}
              </Link>
            )
          })}
        </div>

        <div className="mt-6 border-t border-[var(--border)] pt-5">
          <Link
            href="/saved"
            className="flex h-11 items-center justify-between rounded-lg px-3 text-sm text-[var(--text-secondary)] hover:bg-[var(--surface-muted)]"
          >
            <span className="flex items-center gap-3">
              <span className="w-6 text-xl">▯</span>
              Saved searches
            </span>
            <span>›</span>
          </Link>
        </div>
      </nav>

      <div className="space-y-1 px-3 py-5">
        <Link
          href="/settings"
          className="flex h-11 items-center gap-3 rounded-lg px-3 text-sm text-[var(--text-secondary)] hover:bg-[var(--surface-muted)]"
        >
          <span className="w-6 text-xl">⚙</span>
          Settings
        </Link>
        <Link
          href="/feedback"
          className="flex h-11 items-center gap-3 rounded-lg px-3 text-sm text-[var(--text-secondary)] hover:bg-[var(--surface-muted)]"
        >
          <span className="w-6 text-xl">☷</span>
          Feedback
        </Link>
      </div>
    </aside>
  )
}
