'use client'

import { useState } from 'react'

interface Message {
  role: 'user' | 'assistant'
  content: string
}

export default function ChatDock() {
  const [open, setOpen] = useState(false)
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [messages, setMessages] = useState<Message[]>([
    {
      role: 'assistant',
      content: 'Hi, I can help search partners, explain scores, or prepare follow-up questions.',
    },
  ])

  const send = async () => {
    const text = input.trim()
    if (!text || loading) return

    setInput('')
    setLoading(true)
    setMessages(prev => [...prev, { role: 'user', content: text }])

    try {
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: text, session_id: 'ui-chat-dock' }),
      })
      const data = await res.json() as { response?: string }
      setMessages(prev => [
        ...prev,
        { role: 'assistant', content: data.response || 'I could not get a response.' },
      ])
    } catch {
      setMessages(prev => [
        ...prev,
        { role: 'assistant', content: 'Backend connection failed. Check that port 8000 is running.' },
      ])
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="fixed bottom-5 right-5 z-50">
      {open && (
        <div className="mb-3 flex h-[480px] w-[380px] flex-col overflow-hidden rounded-2xl border border-[var(--border)] bg-white shadow-2xl">
          <div className="flex items-center justify-between border-b border-[var(--border)] px-4 py-3">
            <div>
              <p className="font-bold text-[var(--evonik-purple)]">Partner Co-Pilot</p>
              <p className="text-xs text-[var(--text-muted)]">Connected to local backend</p>
            </div>
            <button
              type="button"
              onClick={() => setOpen(false)}
              className="rounded-md px-2 py-1 text-[var(--text-muted)] hover:bg-[var(--surface-muted)]"
              aria-label="Close chat"
            >
              ×
            </button>
          </div>

          <div className="flex-1 space-y-3 overflow-y-auto bg-[var(--bg)] p-4">
            {messages.map((message, index) => (
              <div
                key={`${message.role}-${index}`}
                className={`rounded-xl px-3 py-2 text-sm leading-6 ${
                  message.role === 'user'
                    ? 'ml-10 bg-[var(--evonik-purple)] text-white'
                    : 'mr-10 border border-[var(--border)] bg-white text-[var(--text-primary)]'
                }`}
              >
                {message.content}
              </div>
            ))}
            {loading && (
              <div className="mr-10 rounded-xl border border-[var(--border)] bg-white px-3 py-2 text-sm text-[var(--text-muted)]">
                Thinking...
              </div>
            )}
          </div>

          <div className="border-t border-[var(--border)] p-3">
            <div className="flex gap-2">
              <input
                value={input}
                onChange={event => setInput(event.target.value)}
                onKeyDown={event => {
                  if (event.key === 'Enter') void send()
                }}
                placeholder="Ask about partners, evidence, or next steps..."
                className="min-w-0 flex-1 rounded-lg border border-[var(--border)] px-3 py-2 text-sm outline-none focus:border-[var(--evonik-purple)]"
              />
              <button
                type="button"
                onClick={() => void send()}
                disabled={!input.trim() || loading}
                className="rounded-lg bg-[var(--evonik-purple)] px-4 font-bold text-white disabled:opacity-40"
              >
                ›
              </button>
            </div>
          </div>
        </div>
      )}

      <button
        type="button"
        onClick={() => setOpen(prev => !prev)}
        className="flex h-14 items-center gap-3 rounded-full bg-[var(--evonik-purple)] px-5 font-bold text-white shadow-xl"
      >
        ✨ Chat
      </button>
    </div>
  )
}
