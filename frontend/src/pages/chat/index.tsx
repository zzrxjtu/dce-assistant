import { useState, useEffect, useRef, useCallback } from 'react'
import { useParams, useLocation, useNavigate } from 'react-router-dom'
import { Message, Spin, Empty, Button, Typography, Switch, Tooltip } from '@arco-design/web-react'
import { IconLeft, IconExperiment } from '@arco-design/web-react/icon'
import ChatMessage from '@/components/ChatMessage'
import MessageInput from '@/components/MessageInput'
import { ResearchProgress, ResearchPhase } from '@/components/ResearchProgress'
import { ResearchPanel } from '@/components/ResearchPanel'
import { useSessionStore } from '@/stores/useSessionStore'
import { useSSE } from '@/hooks/useSSE'
import { chat, deepsearch as deepSearch } from '@/api/session'
import { generateId } from '@/utils'
import type { ChatMessage as ChatMessageType } from '@/stores/useSessionStore'

const INITIAL_PHASES: ResearchPhase[] = [
  { key: 'planner', name: '研究规划', status: 'pending' },
  { key: 'explorer', name: '信息检索', status: 'pending' },
  { key: 'analyzer', name: '数据分析', status: 'pending' },
  { key: 'synthesizer', name: '知识综合', status: 'pending' },
  { key: 'composer', name: '报告撰写', status: 'pending' },
  { key: 'reviewer', name: '质量评审', status: 'pending' },
]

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

  // ── Deep research state ───────────────────────────────────────────────────
  const [researchMode, setResearchMode] = useState(false)
  const [researchRunning, setResearchRunning] = useState(false)
  const [researchPhases, setResearchPhases] = useState<ResearchPhase[]>(INITIAL_PHASES)
  const [currentPhaseKey, setCurrentPhaseKey] = useState('architect')
  const [qualityScore, setQualityScore] = useState<number | undefined>(undefined)
  const [researchSearchResults, setResearchSearchResults] = useState<any[]>([])
  const [researchDataPoints, setResearchDataPoints] = useState<any[]>([])
  const [researchCharts, setResearchCharts] = useState<any[]>([])
  const [researchEntities, setResearchEntities] = useState<any[]>([])
  const [researchReport, setResearchReport] = useState('')
  const [researchSynthesis, setResearchSynthesis] = useState('')
  const [showResearchPanel, setShowResearchPanel] = useState(false)
  const researchAbortRef = useRef<AbortController | null>(null)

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

  const handleSend = async (text: string, opts?: { kbIds?: string[]; attachmentIds?: string[] }) => {
    if (!text.trim() || isStreaming || researchRunning || !sessionId) return

    if (researchMode) {
      await handleResearchSend(text)
    } else {
      await handleChatSend(text, opts)
    }
  }

  // ── Deep research SSE handler ─────────────────────────────────────────────
  const handleResearchSend = async (text: string) => {
    const userMsg: ChatMessageType = {
      id: generateId(),
      role: 'user',
      content: `🔬 **深度研究**: ${text}`,
      created_at: new Date().toISOString(),
    }
    addMessageLocally(userMsg)
    setInputValue('')
    setResearchRunning(true)
    setShowResearchPanel(true)
    setResearchReport('')
    setResearchSearchResults([])
    setResearchDataPoints([])
    setResearchEntities([])
    setResearchCharts([])
    setResearchSynthesis('')
    setQualityScore(undefined)
    setResearchPhases(INITIAL_PHASES.map(p => ({ ...p, status: 'pending' as const })))
    setCurrentPhaseKey('architect')

    const abort = new AbortController()
    researchAbortRef.current = abort

    try {
      const response = await deepSearch({ query: text, session_id: sessionId!, max_iterations: 1 })
      const stream = response.body!
      const reader = stream.getReader()
      const decoder = new TextDecoder()
      let buffer = ''

      const updatePhase = (key: string, status: ResearchPhase['status'], detail?: string) => {
        setResearchPhases(prev => prev.map(p =>
          p.key === key ? { ...p, status, detail } : p
        ))
      }

      while (true) {
        const { done, value } = await reader.read()
        if (done || abort.signal.aborted) break
        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() ?? ''

        for (const line of lines) {
          if (line.startsWith('event:')) continue
          if (!line.startsWith('data:')) continue
          const jsonStr = line.slice(5).trim()
          if (!jsonStr) continue
          try {
            const evt = JSON.parse(jsonStr)
            const type = evt.type || evt.event

            if (type === 'phase_start') {
              const key = (evt.phase || '').toLowerCase()
              setCurrentPhaseKey(key)
              updatePhase(key, 'running')
            } else if (type === 'phase_complete') {
              const key = (evt.phase || '').toLowerCase()
              updatePhase(key, 'done')
            } else if (type === 'search_results') {
              setResearchSearchResults(evt.results || [])
            } else if (type === 'analysis_result') {
              setResearchDataPoints(evt.data_points || [])
            } else if (type === 'knowledge_graph') {
              setResearchEntities(evt.entities || [])
              setResearchSynthesis(evt.synthesis || '')
            } else if (type === 'report_chunk') {
              setResearchReport(prev => prev + (evt.text || ''))
            } else if (type === 'critic_result') {
              setQualityScore(evt.quality_score)
            } else if (type === 'research_complete') {
              setResearchReport(evt.report || '')
              setResearchCharts(evt.charts || [])
              setResearchEntities(evt.entities || [])
              // Add final assistant message
              const doneMsg: ChatMessageType = {
                id: generateId(),
                role: 'assistant',
                content: `✅ 深度研究完成，质量评分：${evt.quality_score?.toFixed?.(1) ?? '—'}/10\n\n${(evt.report || '').slice(0, 300)}${evt.report?.length > 300 ? '...' : ''}`,
                created_at: new Date().toISOString(),
              }
              addMessageLocally(doneMsg)
            } else if (type === 'research_error') {
              Message.error(`研究出错：${evt.error}`)
            }
          } catch { /* ignore parse errors */ }
        }
      }
    } catch (err: any) {
      if (!abort.signal.aborted) Message.error(err.message || '深度研究失败')
    } finally {
      setResearchRunning(false)
      researchAbortRef.current = null
    }
  }

  // ── Regular chat handler ──────────────────────────────────────────────────
  const handleChatSend = async (text: string, opts?: { kbIds?: string[]; attachmentIds?: string[] }) => {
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
        search_knowledge: !!(opts?.kbIds?.length),
        kb_ids: opts?.kbIds,
        attachment_ids: opts?.attachmentIds,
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
    if (researchAbortRef.current) {
      researchAbortRef.current.abort()
      setResearchRunning(false)
    }
  }

  if (sessionLoading && messages.length === 0) {
    return (
      <div className="flex items-center justify-center h-full">
        <Spin size={32} tip="加载对话中..." />
      </div>
    )
  }

  const isBusy = isStreaming || researchRunning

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

        {/* Deep research mode toggle */}
        <Tooltip content={researchMode ? '关闭深度研究模式' : '开启深度研究（多Agent分析）'}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <IconExperiment style={{ color: researchMode ? '#10B981' : '#9ca3af' }} />
            <Switch
              size="small"
              checked={researchMode}
              onChange={setResearchMode}
              checkedText="研究"
              uncheckedText="对话"
            />
          </div>
        </Tooltip>

        {isBusy && (
          <div className="flex items-center gap-1.5">
            <span className="typing-dot" />
            <span className="typing-dot" />
            <span className="typing-dot" />
            <Text type="secondary" style={{ fontSize: 12 }}>
              {researchRunning ? '深度研究中...' : 'AI 正在思考...'}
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

            {/* Research progress inline */}
            {researchRunning && (
              <ResearchProgress
                phases={researchPhases}
                currentPhaseKey={currentPhaseKey}
                qualityScore={qualityScore}
                isRunning={researchRunning}
              />
            )}
          </div>
        )}

        {/* Research panel */}
        {showResearchPanel && (
          <div className="max-w-4xl mx-auto mt-4">
            <ResearchPanel
              searchResults={researchSearchResults}
              dataPoints={researchDataPoints}
              charts={researchCharts}
              entities={researchEntities}
              report={researchReport}
              synthesis={researchSynthesis}
            />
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
            isLoading={isBusy}
            sessionId={sessionId}
            placeholder={researchMode ? '输入研究问题，将启动多Agent深度分析...' : '输入问题，Enter 发送，Shift+Enter 换行...'}
          />
          <div className="mt-2 text-center">
            <Text type="secondary" style={{ fontSize: 11 }}>
              {researchMode
                ? '🔬 深度研究模式：多Agent协作分析，耗时约1-3分钟'
                : 'AI 回答仅供参考，请结合实际情况和专业判断'}
            </Text>
          </div>
        </div>
      </div>
    </div>
  )
}
