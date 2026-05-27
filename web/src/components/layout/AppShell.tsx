import Sidebar from './Sidebar'
import TopBar from './TopBar'
import ChatDock from './ChatDock'
import type { ReactNode } from 'react'

export default function AppShell({ children }: { children: ReactNode }) {
  return (
    <div className="min-h-screen bg-[var(--bg)]">
      <Sidebar />
      <TopBar />
      <main className="ml-[220px] pt-[76px]">{children}</main>
      <ChatDock />
    </div>
  )
}
