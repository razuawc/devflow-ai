'use client'

import { useState, ReactNode } from 'react'
import ChatPage from './page'
import DocumentSummarizer from '@/components/ai/document-summarizer'
import ContentGenerator from '@/components/ai/content-generator'
import PromptTemplateSelector from '@/components/ai/prompt-template-selector'

type Tab = 'chat' | 'summarize' | 'generate' | 'templates'

const TABS: { id: Tab; label: string; icon: ReactNode }[] = [
  {
    id: 'chat',
    label: 'Chat',
    icon: (
      <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
      </svg>
    ),
  },
  {
    id: 'summarize',
    label: 'Summarize',
    icon: (
      <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
      </svg>
    ),
  },
  {
    id: 'generate',
    label: 'Content Generator',
    icon: (
      <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
      </svg>
    ),
  },
  {
    id: 'templates',
    label: 'Prompt Templates',
    icon: (
      <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 5a1 1 0 011-1h14a1 1 0 011 1v2a1 1 0 01-1 1H5a1 1 0 01-1-1V5zM4 13a1 1 0 011-1h6a1 1 0 011 1v6a1 1 0 01-1 1H5a1 1 0 01-1-1v-6zM16 13a1 1 0 011-1h2a1 1 0 011 1v6a1 1 0 01-1 1h-2a1 1 0 01-1-1v-6z" />
      </svg>
    ),
  },
]

export default function AILayout() {
  const [activeTab, setActiveTab] = useState<Tab>('chat')

  return (
    <div className="flex h-full flex-col">
      <div className="border-b bg-card">
        <div className="flex px-2">
          {TABS.map(tab => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center gap-2 border-b-2 px-4 py-3 text-sm font-medium transition-colors ${
                activeTab === tab.id
                  ? 'border-primary text-primary'
                  : 'border-transparent text-muted-foreground hover:text-foreground'
              }`}
            >
              {tab.icon}
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      <div className="flex-1 overflow-hidden">
        {activeTab === 'chat' && <ChatPage />}
        {activeTab === 'summarize' && (
          <div className="mx-auto max-w-2xl p-6">
            <div className="mb-6">
              <h2 className="text-lg font-semibold">Document Summarizer</h2>
              <p className="text-sm text-muted-foreground">
                Upload or select a document to generate an AI-powered summary.
              </p>
            </div>
            <DocumentSummarizer />
          </div>
        )}
        {activeTab === 'generate' && (
          <div className="mx-auto max-w-2xl p-6">
            <div className="mb-6">
              <h2 className="text-lg font-semibold">Content Generator</h2>
              <p className="text-sm text-muted-foreground">
                Generate content using AI-powered templates.
              </p>
            </div>
            <ContentGenerator />
          </div>
        )}
        {activeTab === 'templates' && (
          <div className="mx-auto max-w-3xl p-6">
            <div className="mb-6">
              <h2 className="text-lg font-semibold">Prompt Templates</h2>
              <p className="text-sm text-muted-foreground">
                Browse and apply pre-built prompt templates to your conversations.
              </p>
            </div>
            <PromptTemplateSelector
              onApply={(content) => {
                setActiveTab('chat')
                // In a full implementation, we'd set the input value via a shared state or event
                console.log('Template applied:', content)
              }}
            />
          </div>
        )}
      </div>
    </div>
  )
}
