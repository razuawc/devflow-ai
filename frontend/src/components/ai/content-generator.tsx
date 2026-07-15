'use client'

import { useState } from 'react'

interface Template {
  id: string
  name: string
  description: string
  variables: { key: string; label: string; type: 'text' | 'textarea' }[]
  prompt: string
}

const TEMPLATES: Template[] = [
  {
    id: 'blog-post',
    name: 'Blog Post',
    description: 'Generate a blog post outline',
    variables: [
      { key: 'topic', label: 'Topic', type: 'text' },
      { key: 'audience', label: 'Target Audience', type: 'text' },
      { key: 'tone', label: 'Tone', type: 'text' },
    ],
    prompt: 'Write a blog post outline about {{topic}} for {{audience}} in a {{tone}} tone.',
  },
  {
    id: 'social-post',
    name: 'Social Media Post',
    description: 'Create a social media caption',
    variables: [
      { key: 'platform', label: 'Platform', type: 'text' },
      { key: 'message', label: 'Key Message', type: 'textarea' },
      { key: 'cta', label: 'Call to Action', type: 'text' },
    ],
    prompt: 'Create a {{platform}} post with the message: {{message}}. CTA: {{cta}}',
  },
  {
    id: 'landing-page',
    name: 'Landing Page Copy',
    description: 'Write landing page copy',
    variables: [
      { key: 'product', label: 'Product Name', type: 'text' },
      { key: 'usp', label: 'Unique Selling Point', type: 'textarea' },
      { key: 'target', label: 'Target Customer', type: 'text' },
    ],
    prompt: 'Write landing page copy for {{product}}. USP: {{usp}}. Target: {{target}}',
  },
]

export default function ContentGenerator() {
  const [selectedTemplate, setSelectedTemplate] = useState<Template | null>(null)
  const [variables, setVariables] = useState<Record<string, string>>({})
  const [isGenerating, setIsGenerating] = useState(false)
  const [result, setResult] = useState<string | null>(null)
  const [copied, setCopied] = useState(false)

  const handleSelectTemplate = (template: Template) => {
    setSelectedTemplate(template)
    setVariables({})
    setResult(null)
  }

  const handleVariableChange = (key: string, value: string) => {
    setVariables(prev => ({ ...prev, [key]: value }))
  }

  const handleGenerate = async () => {
    if (!selectedTemplate) return
    setIsGenerating(true)
    setResult(null)

    let filledPrompt = selectedTemplate.prompt
    for (const [key, value] of Object.entries(variables)) {
      filledPrompt = filledPrompt.replace(`{{${key}}}`, value)
    }

    try {
      const res = await fetch('/api/ai/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          templateId: selectedTemplate.id,
          variables,
          prompt: filledPrompt,
        }),
      })

      if (!res.ok) throw new Error('Generation failed')

      const data = await res.json()
      setResult(data.content)
    } catch {
      setResult('Failed to generate content. Please try again.')
    } finally {
      setIsGenerating(false)
    }
  }

  const handleCopy = async () => {
    if (!result) return
    await navigator.clipboard.writeText(result)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  const handleDownload = () => {
    if (!result) return
    const blob = new Blob([result], { type: 'text/plain' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `${selectedTemplate?.name || 'content'}.txt`
    a.click()
    URL.revokeObjectURL(url)
  }

  if (!selectedTemplate) {
    return (
      <div className="space-y-4">
        <p className="text-sm text-muted-foreground">Select a content template to get started.</p>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {TEMPLATES.map(t => (
            <button
              key={t.id}
              onClick={() => handleSelectTemplate(t)}
              className="rounded-lg border bg-card p-4 text-left transition-shadow hover:shadow-md"
            >
              <h3 className="text-sm font-medium">{t.name}</h3>
              <p className="mt-1 text-xs text-muted-foreground">{t.description}</p>
            </button>
          ))}
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-sm font-medium">{selectedTemplate.name}</h3>
          <p className="text-xs text-muted-foreground">{selectedTemplate.description}</p>
        </div>
        <button
          onClick={() => setSelectedTemplate(null)}
          className="text-xs text-muted-foreground hover:text-foreground"
        >
          Change template
        </button>
      </div>

      <div className="space-y-3">
        {selectedTemplate.variables.map(v => (
          <div key={v.key}>
            <label className="mb-1 block text-xs font-medium text-muted-foreground">
              {v.label}
            </label>
            {v.type === 'textarea' ? (
              <textarea
                value={variables[v.key] || ''}
                onChange={e => handleVariableChange(v.key, e.target.value)}
                rows={3}
                className="w-full rounded-lg border bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary/50"
              />
            ) : (
              <input
                type="text"
                value={variables[v.key] || ''}
                onChange={e => handleVariableChange(v.key, e.target.value)}
                className="w-full rounded-lg border bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary/50"
              />
            )}
          </div>
        ))}
      </div>

      <button
        onClick={handleGenerate}
        disabled={isGenerating || Object.values(variables).some(v => !v.trim())}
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
            Generate
          </>
        )}
      </button>

      {result && (
        <div className="rounded-lg border bg-card">
          <div className="flex items-center justify-between border-b px-4 py-2.5">
            <span className="text-xs font-medium text-muted-foreground">Result</span>
            <div className="flex gap-1">
              <button
                onClick={handleCopy}
                className="rounded p-1.5 text-muted-foreground hover:bg-muted"
                title="Copy"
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
                onClick={handleDownload}
                className="rounded p-1.5 text-muted-foreground hover:bg-muted"
                title="Download"
              >
                <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
              </button>
              <button
                onClick={handleGenerate}
                disabled={isGenerating}
                className="rounded p-1.5 text-muted-foreground hover:bg-muted"
                title="Regenerate"
              >
                <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                </svg>
              </button>
            </div>
          </div>
          <div className="p-4">
            <pre className="whitespace-pre-wrap text-sm leading-relaxed">{result}</pre>
          </div>
        </div>
      )}
    </div>
  )
}
