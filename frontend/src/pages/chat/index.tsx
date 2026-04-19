import { useState, useEffect, useRef, useCallback } from 'react'
import { useParams, useLocation, useNavigate } from 'react-router-dom'
import { Message, Spin, Empty, Button, Typography } from '@arco-design/web-react'
import { IconLeft } from '@arco-design/web-react/icon'
import ChatMessage from '@/components/ChatMessage'
import MessageInput from '@/components/MessageInput'
import { useSessionStore } from '@/stores/useSessionStore'
import { useSSE } from '@/hooks/useSSE'
import { chat } from '@/api/session'
import { generateId } from '@/utils'
import type { ChatMessage as ChatMessageType } from '@/stores/useSessionStore'

const { Text } = Typography

export default function ChatPage() {
  const { id: sessionId } = useParams<{ id: string }>()
  const location = useLocation()
  const navigate = useNavigate()

  const {
    messages,
    currentSession,
    loading: sessionLoading,
    loadSession,
    addMessageLocally,
    updateLastMessage,
  } = useSessionStore()

  const [inputValue, setInputValue] = useState('')
  const [streamingMsgId, setStreamingMsgId] = useState<string | null>(null)
  const scrollRef = useRef<HTMLDivElement>(null)
  const currentAnswerRef = useRef('')
  const currentThinkingRef = useRef('')
  const hasLoadedRef = useRef(false)

  // Use stable refs for SSE callbacks to avoid stale closures
  const updateLastMessageRef = useRef(updateLastMessage)
  updateLastMessageRef.current = updateLastMessage

  const sseOptions = useRef({
    onMessage: (msg: import('@/hooks/useSSE').SSEMessage) => {
      if (msg.type === 'thinking') {
        currentThinkingRef.current += (msg.content ?? '')
        updateLastMessageRef.current(currentAnswerRef.current, currentThinkingRef.current)
      } else if (msg.type === 'answer' || msg.type === 'text' || msg.type === 'delta') {
        currentAnswerRef.current += (msg.content ?? '')
        updateLastMessageRef.current(
          currentAnswerRef.current,
          currentThinkingRef.current || undefined
        )
      } else if (msg.type === 'done') {
        setStreamingMsgId(null)
      }
    },
    onDone: () => {
      setStreamingMsgId(null)
    },
    onError: (err: Error) => {
      Message.error(err.message || '对话出现错误，请重试')
      setStreamingMsgId(null)
    },
  })

  // SSE hook
  const { isStreaming, startStream, stopStream } = useSSE(sseOptions.current)

  // Auto-scroll to bottom
  const scrollToBottom = useCallback((smooth = true) => {
    const el = scrollRef.current
    if (!el) return
    el.scrollTo({
      top: el.scrollHeight,
      behavior: smooth ? 'smooth' : 'auto',
    })
  }, [])

  useEffect(() => {
    scrollToBottom()
  }, [messages, scrollToBottom])

  // Load session on mount
  useEffect(() => {
    if (!sessionId || hasLoadedRef.current) return
    hasLoadedRef.current = true
    loadSession(sessionId)
  }, [sessionId, loadSession])

  // Handle initial message passed via navigation state
  // After session loaded, send initial message if present
  const [pendingInitial, setPendingInitial] = useState<string | null>(() => {
    const state = location.state as { initialMessage?: string } | null
    return state?.initialMessage ?? null
  })

  useEffect(() => {
    if (pendingInitial && sessionId && !sessionLoading && !isStreaming) {
      const msg = pendingInitial
      setPendingInitial(null)
      window.history.replaceState({}, '')
      handleSend(msg)
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pendingInitial, sessionId, sessionLoading])

  const handleSend = async (text: string) => {
    if (!text.trim() || isStreaming || !sessionId) return

    // Add user message locally
    const userMsg: ChatMessageType = {
      id: generateId(),
      role: 'user',
      content: text,
      created_at: new Date().toISOString(),
    }
    addMessageLocally(userMsg)
    setInputValue('')

    // Add placeholder assistant message
    const assistantMsgId = generateId()
    const assistantMsg: ChatMessageType = {
      id: assistantMsgId,
      role: 'assistant',
      content: '',
      thinking: '',
      created_at: new Date().toISOString(),
    }
    addMessageLocally(assistantMsg)
    setStreamingMsgId(assistantMsgId)
    currentAnswerRef.current = ''
    currentThinkingRef.current = ''

    try {
      const response = await chat({
        session_id: sessionId,
        question: text,
        use_knowledge: true,
        use_memory: true,
      })
      await startStream(response)
    } catch (err) {
      Message.error((err as Error).message || '发送失败，请重试')
      setStreamingMsgId(null)
    }
  }

  const handleStop = () => {
    stopStream()
    setStreamingMsgId(null)
  }

  if (sessionLoading && messages.length === 0) {
    return (
      <div className="flex items-center justify-center h-full">
        <Spin size={32} tip="加载对话中..." />
      </div>
    )
  }

  return (
    <div className="flex flex-col h-full">
      {/* Session header */}
      <div
        className="flex items-center gap-3 px-6 py-3 bg-white border-b border-gray-100"
        style={{ flexShrink: 0 }}
      >
        <Button
          type="text"
          icon={<IconLeft />}
          onClick={() => navigate('/chat')}
          style={{ color: '#6b7280' }}
        />
        <div className="flex-1 min-w-0">
          <Text
            bold
            style={{
              fontSize: 15,
              color: '#0f172a',
              display: 'block',
              overflow: 'hidden',
              textOverflow: 'ellipsis',
              whiteSpace: 'nowrap',
            }}
          >
            {currentSession?.title || '对话'}
          </Text>
        </div>
        {isStreaming && (
          <div className="flex items-center gap-1.5">
            <span className="typing-dot" />
            <span className="typing-dot" />
            <span className="typing-dot" />
            <Text type="secondary" style={{ fontSize: 12 }}>
              AI 正在思考...
            </Text>
          </div>
        )}
      </div>

      {/* Messages area */}
      <div
        ref={scrollRef}
        className="flex-1 overflow-y-auto px-6 py-6"
        style={{ scrollBehavior: 'smooth' }}
      >
        {messages.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full gap-4">
            <Empty
              description={
                <span style={{ color: '#94a3b8' }}>
                  发送第一条消息，开始对话
                </span>
              }
            />
          </div>
        ) : (
          <div className="flex flex-col gap-6 max-w-4xl mx-auto">
            {messages.map((msg) => (
              <ChatMessage
                key={msg.id}
                message={msg}
                isStreaming={isStreaming && msg.id === streamingMsgId}
              />
            ))}
          </div>
        )}
      </div>

      {/* Input area */}
      <div
        className="px-6 py-4 bg-white border-t border-gray-100"
        style={{ flexShrink: 0 }}
      >
        <div className="max-w-4xl mx-auto">
          <MessageInput
            value={inputValue}
            onChange={setInputValue}
            onSend={handleSend}
            onStop={handleStop}
            isLoading={isStreaming}
            placeholder="输入问题，Enter 发送，Shift+Enter 换行..."
          />
          <div className="mt-2 text-center">
            <Text type="secondary" style={{ fontSize: 11 }}>
              AI 回答仅供参考，请结合实际情况和专业判断
            </Text>
          </div>
        </div>
      </div>
    </div>
  )
}
