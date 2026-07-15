'use client'

import { useState, useMemo } from 'react'

interface PromptTemplate {
  id: string
  name: string
  description: string
  category: string
  content: string
  variables: string[]
}

const TEMPLATES: PromptTemplate[] = [
  {
    id: 'summary',
    name: 'Summarize',
    description: 'Summarize a long text into key points',
    category: 'Writing',
    content: 'Please summarize the following text in {{length}}:\n\n{{text}}',
    variables: ['length', 'text'],
  },
  {
    id: 'explain',
    name: 'Explain Simply',
    description: 'Explain a complex topic in simple terms',
    category: 'Learning',
    content: 'Explain {{topic}} to me like I am {{audience}}.',
    variables: ['topic', 'audience'],
  },
  {
    id: 'brainstorm',
    name: 'Brainstorm Ideas',
    description: 'Generate creative ideas for a topic',
    category: 'Creative',
    content: 'Give me {{count}} creative ideas for {{topic}}.',
    variables: ['count', 'topic'],
  },
  {
    id: 'rewrite',
    name: 'Rewrite Content',
    description: 'Rewrite text in a different tone or style',
    category: 'Writing',
    content: 'Rewrite the following text in a {{tone}} tone:\n\n{{text}}',
    variables: ['tone', 'text'],
  },
  {
    id: 'code-review',
    name: 'Code Review',
    description: 'Review code for issues and improvements',
    category: 'Development',
    content: 'Review the following code and suggest improvements:\n\n```\n{{code}}\n```',
    variables: ['code'],
  },
  {
    id: 'translate',
    name: 'Translate',
    description: 'Translate text to another language',
    category: 'Writing',
    content: 'Translate the following text to {{language}}:\n\n{{text}}',
    variables: ['language', 'text'],
  },
  {
    id: 'meeting-notes',
    name: 'Meeting Notes',
    description: 'Generate structured meeting notes',
    category: 'Productivity',
    content: 'Create structured meeting notes from the following:\n\nTitle: {{title}}\nAttendees: {{attendees}}\nNotes:\n{{notes}}',
    variables: ['title', 'attendees', 'notes'],
  },
  {
    id: 'email-draft',
    name: 'Draft Email',
    description: 'Write an email for a given context',
    category: 'Productivity',
    content: 'Draft a {{tone}} email about {{topic}} to {{recipient}}.\n\nContext: {{context}}',
    variables: ['tone', 'topic', 'recipient', 'context'],
  },
]

const CATEGORIES = ['All', 'Writing', 'Learning', 'Creative', 'Development', 'Productivity']

interface PromptTemplateSelectorProps {
  onApply: (content: string) => void
}

export default function PromptTemplateSelector({ onApply }: PromptTemplateSelectorProps) {
  const [search, setSearch] = useState('')
  const [activeCategory, setActiveCategory] = useState('All')
  const [previewId, setPreviewId] = useState<string | null>(null)

  const filtered = useMemo(() => {
    return TEMPLATES.filter(t => {
      const matchesSearch = !search.trim() ||
        t.name.toLowerCase().includes(search.toLowerCase()) ||
        t.description.toLowerCase().includes(search.toLowerCase())
      const matchesCategory = activeCategory === 'All' || t.category === activeCategory
      return matchesSearch && matchesCategory
    })
  }, [search, activeCategory])

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-3">
        <div className="relative flex-1">
          <svg className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
          </svg>
          <input
            type="text"
            value={search}
            onChange={e => setSearch(e.target.value)}
            placeholder="Search templates..."
            className="w-full rounded-lg border bg-background py-2 pl-9 pr-3 text-sm placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-primary/50"
          />
        </div>
      </div>

      <div className="flex gap-1.5 overflow-x-auto pb-1">
        {CATEGORIES.map(cat => (
          <button
            key={cat}
            onClick={() => setActiveCategory(cat)}
            className={`flex-shrink-0 rounded-full px-3 py-1.5 text-xs font-medium transition-colors ${
              activeCategory === cat
                ? 'bg-primary text-primary-foreground'
                : 'bg-muted text-muted-foreground hover:bg-muted/80'
            }`}
          >
            {cat}
          </button>
        ))}
      </div>

      <div className="grid gap-3 sm:grid-cols-2">
        {filtered.map(template => (
          <div
            key={template.id}
            className="group rounded-lg border bg-card p-4 transition-shadow hover:shadow-md"
          >
            <div className="mb-1 flex items-start justify-between gap-2">
              <div>
                <h3 className="text-sm font-medium">{template.name}</h3>
                <span className="text-[10px] text-muted-foreground">{template.category}</span>
              </div>
              <div className="flex gap-1">
                <button
                  onClick={() => setPreviewId(previewId === template.id ? null : template.id)}
                  className="rounded p-1.5 text-muted-foreground hover:bg-muted"
                  title="Preview"
                >
                  <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                  </svg>
                </button>
                <button
                  onClick={() => onApply(template.content)}
                  className="rounded p-1.5 text-muted-foreground hover:bg-muted hover:text-primary"
                  title="Use template"
                >
                  <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
                  </svg>
                </button>
              </div>
            </div>
            <p className="text-xs text-muted-foreground">{template.description}</p>

            {previewId === template.id && (
              <div className="mt-3 rounded-md bg-muted p-3">
                <pre className="whitespace-pre-wrap text-xs text-foreground">{template.content}</pre>
              </div>
            )}
          </div>
        ))}

        {filtered.length === 0 && (
          <div className="col-span-full py-8 text-center text-sm text-muted-foreground">
            No templates found. Try a different search or category.
          </div>
        )}
      </div>
    </div>
  )
}
