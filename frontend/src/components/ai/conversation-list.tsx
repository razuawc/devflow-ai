'use client'

import { useState, useMemo } from 'react'

interface Conversation {
  id: string
  title: string
  lastMessage: string
  updatedAt: Date
}

interface ConversationListProps {
  conversations: Conversation[]
  activeId: string | null
  onSelect: (id: string) => void
  onCreate: () => void
  onDelete: (id: string) => void
}

function formatDate(date: Date): string {
  const now = new Date()
  const diff = now.getTime() - new Date(date).getTime()
  const days = Math.floor(diff / (1000 * 60 * 60 * 24))

  if (days === 0) return 'Today'
  if (days === 1) return 'Yesterday'
  if (days < 7) return `${days}d ago`
  return new Date(date).toLocaleDateString([], { month: 'short', day: 'numeric' })
}

export default function ConversationList({
  conversations,
  activeId,
  onSelect,
  onCreate,
  onDelete,
}: ConversationListProps) {
  const [searchQuery, setSearchQuery] = useState('')
  const [deleteConfirmId, setDeleteConfirmId] = useState<string | null>(null)
  const [isLoading, setIsLoading] = useState(false)

  const filtered = useMemo(() => {
    if (!searchQuery.trim()) return conversations
    const q = searchQuery.toLowerCase()
    return conversations.filter(
      c => c.title.toLowerCase().includes(q) || c.lastMessage.toLowerCase().includes(q)
    )
  }, [conversations, searchQuery])

  const handleDelete = (id: string) => {
    if (deleteConfirmId === id) {
      onDelete(id)
      setDeleteConfirmId(null)
    } else {
      setDeleteConfirmId(id)
      setTimeout(() => setDeleteConfirmId(null), 3000)
    }
  }

  return (
    <div className="flex w-72 flex-col border-r bg-card">
      <div className="border-b p-3">
        <button
          onClick={onCreate}
          className="flex w-full items-center justify-center gap-2 rounded-lg bg-primary py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90"
        >
          <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
          </svg>
          New Chat
        </button>
      </div>

      <div className="border-b p-3">
        <div className="relative">
          <svg className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
          </svg>
          <input
            type="text"
            value={searchQuery}
            onChange={e => setSearchQuery(e.target.value)}
            placeholder="Search conversations..."
            className="w-full rounded-lg border bg-background py-2 pl-9 pr-3 text-sm placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-primary/50"
          />
        </div>
      </div>

      <div className="flex-1 overflow-y-auto">
        {isLoading ? (
          <div className="space-y-2 p-3">
            {[...Array(5)].map((_, i) => (
              <div key={i} className="animate-pulse space-y-2 rounded-lg p-3">
                <div className="h-4 w-3/4 rounded bg-muted" />
                <div className="h-3 w-1/2 rounded bg-muted" />
              </div>
            ))}
          </div>
        ) : filtered.length === 0 ? (
          <div className="p-6 text-center text-sm text-muted-foreground">
            {searchQuery ? 'No conversations found.' : 'No conversations yet.'}
          </div>
        ) : (
          filtered.map(conv => (
            <div
              key={conv.id}
              className={`group relative border-b last:border-b-0 ${
                activeId === conv.id ? 'bg-primary/5' : ''
              }`}
            >
              <button
                onClick={() => onSelect(conv.id)}
                className="w-full px-3 py-3 text-left"
              >
                <div className="flex items-start justify-between gap-2">
                  <span className="line-clamp-1 text-sm font-medium">
                    {conv.title || 'New Chat'}
                  </span>
                  <span className="mt-0.5 flex-shrink-0 text-[10px] text-muted-foreground">
                    {formatDate(conv.updatedAt)}
                  </span>
                </div>
                {conv.lastMessage && (
                  <p className="mt-1 line-clamp-1 text-xs text-muted-foreground">
                    {conv.lastMessage}
                  </p>
                )}
              </button>

              <button
                onClick={() => handleDelete(conv.id)}
                className={`absolute right-2 top-2 rounded p-1 transition-opacity ${
                  deleteConfirmId === conv.id
                    ? 'bg-destructive text-destructive-foreground'
                    : 'opacity-0 hover:bg-muted group-hover:opacity-100'
                }`}
                title={deleteConfirmId === conv.id ? 'Click to confirm' : 'Delete'}
              >
                {deleteConfirmId === conv.id ? (
                  <span className="px-1 text-[10px]">Confirm</span>
                ) : (
                  <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                  </svg>
                )}
              </button>
            </div>
          ))
        )}
      </div>
    </div>
  )
}
