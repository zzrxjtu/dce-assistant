import { useState, useEffect } from 'react'
import { useNavigate, useLocation } from 'react-router-dom'
import { Typography, Message } from '@arco-design/web-react'
import MessageInput from '@/components/MessageInput'
import { useSessionStore } from '@/stores/useSessionStore'

const { Title, Text } = Typography

const SUGGESTED_QUESTIONS = [
  {
    emoji: '⚡',
    text: '数据中心 PUE 优化策略有哪些？',
    desc: '全面了解 PUE 提升方法',
  },
  {
    emoji: '💧',
    text: '液冷技术的优缺点分析',
    desc: '冷板式、浸没式对比解析',
  },
  {
    emoji: '🌱',
    text: '如何降低数据中心碳排放？',
    desc: '绿色低碳运营实践',
  },
  {
    emoji: '📋',
    text: 'GB 40879 标准要求解读',
    desc: '国家数据中心能效强制标准',
  },
  {
    emoji: '❄️',
    text: '自然冷却技术适用场景',
    desc: '免费冷却方案评估',
  },
  {
    emoji: '🤖',
    text: 'AI 算力中心能耗优化实践',
    desc: '高密度 GPU 服务器散热方案',
  },
]

export default function NewChat() {
  const navigate = useNavigate()
  const location = useLocation()
  const [inputValue, setInputValue] = useState('')
  const [loading, setLoading] = useState(false)
  const { createSession } = useSessionStore()

  // Handle question passed from Home page
  useEffect(() => {
    const state = location.state as { initialQuestion?: string } | null
    if (state?.initialQuestion) {
      setInputValue(state.initialQuestion)
      // Clear state so navigating back doesn't re-trigger
      window.history.replaceState({}, '')
    }
  }, [location.state])

  const handleSend = async (text: string) => {
    if (!text.trim() || loading) return
    setLoading(true)
    try {
      // Derive a short title from the first 20 chars of the question
      const title = text.slice(0, 30) + (text.length > 30 ? '...' : '')
      const session = await createSession(title, 'chat')
      // Navigate to the chat page with the initial message
      navigate(`/chat/${session.id}`, { state: { initialMessage: text } })
    } catch (err) {
      Message.error('创建对话失败，请稍后重试')
      setLoading(false)
    }
  }

  const handleSuggestion = (text: string) => {
    setInputValue(text)
  }

  return (
    <div className="flex flex-col items-center justify-center min-h-full px-6 py-12">
      {/* Header */}
      <div className="text-center mb-10 max-w-lg">
        <div
          className="inline-flex items-center justify-center w-16 h-16 rounded-2xl text-white text-2xl font-bold mb-5"
          style={{ background: 'linear-gradient(135deg, #10B981, #059669)' }}
        >
          DC
        </div>
        <Title heading={3} style={{ margin: '0 0 8px', color: '#0f172a' }}>
          开始新对话
        </Title>
        <Text type="secondary">
          询问数据中心能效、冷却技术、绿色运营等相关问题
        </Text>
      </div>

      {/* Input area */}
      <div className="w-full max-w-2xl mb-8">
        <MessageInput
          value={inputValue}
          onChange={setInputValue}
          onSend={handleSend}
          isLoading={loading}
          placeholder="输入你的问题，例如：如何优化数据中心 PUE？"
        />
      </div>

      {/* Suggested questions */}
      <div className="w-full max-w-2xl">
        <Text
          type="secondary"
          style={{ fontSize: 13, display: 'block', marginBottom: 12 }}
        >
          💡 试试这些问题
        </Text>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          {SUGGESTED_QUESTIONS.map((q) => (
            <button
              key={q.text}
              onClick={() => handleSuggestion(q.text)}
              className="flex items-start gap-3 p-4 text-left rounded-xl border bg-white transition-all duration-150 cursor-pointer group"
              style={{
                borderColor: '#e2e8f0',
                fontFamily: 'inherit',
              }}
              onMouseEnter={(e) => {
                const el = e.currentTarget
                el.style.borderColor = '#10B981'
                el.style.boxShadow = '0 0 0 2px rgba(16,185,129,0.1)'
                el.style.backgroundColor = '#f0fdf4'
              }}
              onMouseLeave={(e) => {
                const el = e.currentTarget
                el.style.borderColor = '#e2e8f0'
                el.style.boxShadow = 'none'
                el.style.backgroundColor = '#ffffff'
              }}
            >
              <span className="text-xl flex-shrink-0">{q.emoji}</span>
              <div>
                <div
                  className="text-sm font-medium leading-snug"
                  style={{ color: '#0f172a' }}
                >
                  {q.text}
                </div>
                <div
                  className="text-xs mt-0.5"
                  style={{ color: '#94a3b8' }}
                >
                  {q.desc}
                </div>
              </div>
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}
