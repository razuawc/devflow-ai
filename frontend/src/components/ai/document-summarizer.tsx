'use client'

import { useState } from 'react'

interface Document {
  id: string
  name: string
  type: string
  size: string
  uploadedAt: string
}

const MOCK_DOCUMENTS: Document[] = [
  { id: '1', name: 'Project Proposal.pdf', type: 'PDF', size: '2.4 MB', uploadedAt: '2026-07-10' },
  { id: '2', name: 'Meeting Notes.docx', type: 'DOCX', size: '156 KB', uploadedAt: '2026-07-12' },
  { id: '3', name: 'Research Paper.pdf', type: 'PDF', size: '5.1 MB', uploadedAt: '2026-07-08' },
  { id: '4', name: 'Technical Specs.md', type: 'MD', size: '45 KB', uploadedAt: '2026-07-14' },
]

type SummaryLength = 'short' | 'medium' | 'long'

const LENGTH_LABELS: Record<SummaryLength, string> = {
  short: 'Short (2-3 sentences)',
  medium: 'Medium (1 paragraph)',
  long: 'Long (detailed summary)',
}

export default function DocumentSummarizer() {
  const [selectedDocId, setSelectedDocId] = useState<string>('')
  const [summaryLength, setSummaryLength] = useState<SummaryLength>('medium')
  const [isGenerating, setIsGenerating] = useState(false)
  const [summary, setSummary] = useState<string | null>(null)
  const [copied, setCopied] = useState(false)

  const selectedDoc = MOCK_DOCUMENTS.find(d => d.id === selectedDocId)

  const handleGenerate = async () => {
    if (!selectedDocId) return
    setIsGenerating(true)
    setSummary(null)

    try {
      const res = await fetch('/api/ai/summarize', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          documentId: selectedDocId,
          length: summaryLength,
        }),
      })

      if (!res.ok) throw new Error('Failed to summarize')

      const data = await res.json()
      setSummary(data.summary)
    } catch {
      setSummary('Unable to generate summary at this time. Please try again.')
    } finally {
      setIsGenerating(false)
    }
  }

  const handleCopy = async () => {
    if (!summary) return
    await navigator.clipboard.writeText(summary)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  const handleSave = () => {
    const blob = new Blob([summary || ''], { type: 'text/plain' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `${selectedDoc?.name.replace(/\.[^.]+$/, '') || 'summary'}-summary.txt`
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div className="space-y-5">
      <div>
        <label className="mb-1.5 block text-sm font-medium">Select Document</label>
        <select
          value={selectedDocId}
          onChange={e => { setSelectedDocId(e.target.value); setSummary(null) }}
          className="w-full rounded-lg border bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary/50"
        >
          <option value="">Choose a document...</option>
          {MOCK_DOCUMENTS.map(doc => (
            <option key={doc.id} value={doc.id}>
              {doc.name} ({doc.size})
            </option>
          ))}
        </select>
      </div>

      <div>
        <label className="mb-1.5 block text-sm font-medium">Summary Length</label>
        <div className="flex gap-2">
          {(Object.entries(LENGTH_LABELS) as [SummaryLength, string][]).map(([key, label]) => (
            <button
              key={key}
              onClick={() => setSummaryLength(key)}
              className={`flex-1 rounded-lg border px-3 py-2 text-xs font-medium transition-colors ${
                summaryLength === key
                  ? 'border-primary bg-primary/10 text-primary'
                  : 'hover:bg-muted'
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      <button
        onClick={handleGenerate}
        disabled={!selectedDocId || isGenerating}
        className="flex w-full items-center justify-center gap-2 rounded-lg bg-primary py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90 disabled:opacity-50"
      >
        {isGenerating ? (
          <>
            <svg className="h-4 w-4 animate-spin" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
            </svg>
            Generating...
          </>
        ) : (
          <>
            <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
            </svg>
            Generate Summary
          </>
        )}
      </button>

      {summary && (
        <div className="rounded-lg border bg-card">
          <div className="flex items-center justify-between border-b px-4 py-2.5">
            <span className="text-xs font-medium text-muted-foreground">Summary</span>
            <div className="flex gap-1">
              <button
                onClick={handleCopy}
                className="rounded p-1.5 text-muted-foreground hover:bg-muted"
                title="Copy summary"
              >
                {copied ? (
                  <svg className="h-4 w-4 text-green-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                  </svg>
                ) : (
                  <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
                  </svg>
                )}
              </button>
              <button
                onClick={handleSave}
                className="rounded p-1.5 text-muted-foreground hover:bg-muted"
                title="Save summary"
              >
                <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
                </svg>
              </button>
            </div>
          </div>
          <div className="p-4">
            <p className="text-sm leading-relaxed">{summary}</p>
          </div>
        </div>
      )}
    </div>
  )
}
