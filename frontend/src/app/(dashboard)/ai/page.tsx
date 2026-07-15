'use client'

import { useState, useRef, useEffect, useCallback } from 'react'
import ConversationList from '@/components/ai/conversation-list'
import ChatMessage from '@/components/ai/chat-message'
import ChatInput from '@/components/ai/chat-input'

interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  timestamp: Date
}

interface Conversation {
  id: string
  title: string
  lastMessage: string
  updatedAt: Date
  messages: Message[]
}

export default function AIChatPage() {
  const [conversations, setConversations] = useState<Conversation[]>([])
  const [activeConversationId, setActiveConversationId] = useState<string | null>(null)
  const [isStreaming, setIsStreaming] = useState(false)
  const [streamingContent, setStreamingContent] = useState('')
  const messagesEndRef = useRef<HTMLDivElement>(null)

  const activeConversation = conversations.find(c => c.id === activeConversationId)

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [activeConversation?.messages, streamingContent])

  const createConversation = useCallback(() => {
    const newConv: Conversation = {
      id: crypto.randomUUID(),
      title: 'New Chat',
      lastMessage: '',
      updatedAt: new Date(),
      messages: [],
    }
    setConversations(prev => [newConv, ...prev])
    setActiveConversationId(newConv.id)
  }, [])

  const deleteConversation = useCallback((id: string) => {
    setConversations(prev => prev.filter(c => c.id !== id))
    if (activeConversationId === id) {
      setActiveConversationId(null)
    }
  }, [activeConversationId])

  const sendMessage = useCallback(async (content: string, model: string) => {
    if (!activeConversationId || !content.trim()) return

    const userMessage: Message = {
      id: crypto.randomUUID(),
      role: 'user',
      content,
      timestamp: new Date(),
    }

    setConversations(prev => prev.map(c => {
      if (c.id !== activeConversationId) return c
      return {
        ...c,
        title: c.messages.length === 0 ? content.slice(0, 50) + (content.length > 50 ? '...' : '') : c.title,
        lastMessage: content,
        updatedAt: new Date(),
        messages: [...c.messages, userMessage],
      }
    }))

    setIsStreaming(true)
    setStreamingContent('')

    try {
      const response = await fetch('/api/ai/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: content,
          model,
          conversationId: activeConversationId,
        }),
      })

      if (!response.ok) throw new Error('Failed to send message')

      if (response.body) {
        const reader = response.body.getReader()
        const decoder = new TextDecoder()
        let accumulated = ''

        while (true) {
          const { done, value } = await reader.read()
          if (done) break

          const chunk = decoder.decode(value, { stream: true })
          accumulated += chunk
          setStreamingContent(accumulated)
        }

        const assistantMessage: Message = {
          id: crypto.randomUUID(),
          role: 'assistant',
          content: accumulated,
          timestamp: new Date(),
        }

        setConversations(prev => prev.map(c => {
          if (c.id !== activeConversationId) return c
          return {
            ...c,
            lastMessage: accumulated.slice(0, 100),
            messages: [...c.messages, assistantMessage],
          }
        }))
      }
    } catch (error) {
      const errorMessage: Message = {
        id: crypto.randomUUID(),
        role: 'assistant',
        content: 'Sorry, an error occurred while processing your request.',
        timestamp: new Date(),
      }
      setConversations(prev => prev.map(c => {
        if (c.id !== activeConversationId) return c
        return { ...c, messages: [...c.messages, errorMessage] }
      }))
    } finally {
      setIsStreaming(false)
      setStreamingContent('')
    }
  }, [activeConversationId])

  return (
    <div className="flex h-full gap-0">
      <ConversationList
        conversations={conversations}
        activeId={activeConversationId}
        onSelect={setActiveConversationId}
        onCreate={createConversation}
        onDelete={deleteConversation}
      />

      <div className="flex flex-1 flex-col">
        {activeConversation ? (
          <>
            <div className="flex-1 overflow-y-auto px-4 py-6">
              <div className="mx-auto max-w-3xl space-y-4">
                {activeConversation.messages.map(message => (
                  <ChatMessage key={message.id} message={message} />
                ))}
                {isStreaming && streamingContent && (
                  <ChatMessage
                    message={{
                      id: 'streaming',
                      role: 'assistant',
                      content: streamingContent,
                      timestamp: new Date(),
                    }}
                    isStreaming
                  />
                )}
                {isStreaming && !streamingContent && (
                  <div className="flex items-start gap-3">
                    <div className="flex h-8 w-8 items-center justify-center rounded-full bg-primary/10 text-xs font-medium text-primary">
                      AI
                    </div>
                    <div className="flex items-center gap-1 rounded-lg bg-muted px-4 py-3">
                      <span className="h-2 w-2 animate-bounce rounded-full bg-muted-foreground/40" style={{ animationDelay: '0ms' }} />
                      <span className="h-2 w-2 animate-bounce rounded-full bg-muted-foreground/40" style={{ animationDelay: '150ms' }} />
                      <span className="h-2 w-2 animate-bounce rounded-full bg-muted-foreground/40" style={{ animationDelay: '300ms' }} />
                    </div>
                  </div>
                )}
                <div ref={messagesEndRef} />
              </div>
            </div>

            <div className="border-t bg-background px-4 py-3">
              <div className="mx-auto max-w-3xl">
                <ChatInput
                  onSend={sendMessage}
                  isStreaming={isStreaming}
                />
              </div>
            </div>
          </>
        ) : (
          <div className="flex flex-1 items-center justify-center">
            <div className="text-center">
              <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-full bg-primary/10">
                <svg className="h-8 w-8 text-primary" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
                </svg>
              </div>
              <h2 className="mb-2 text-xl font-semibold">AI Chat</h2>
              <p className="mb-6 text-sm text-muted-foreground">
                Select a conversation or create a new one to start chatting.
              </p>
              <button
                onClick={createConversation}
                className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90"
              >
                <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
                </svg>
                New Conversation
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
