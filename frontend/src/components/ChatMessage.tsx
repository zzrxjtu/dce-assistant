import { useState } from 'react'
import { Avatar } from '@arco-design/web-react'
import { IconRobot, IconUser, IconDown, IconRight } from '@arco-design/web-react/icon'
import MarkdownRenderer from './MarkdownRenderer'
import type { ChatMessage as ChatMessageType } from '@/stores/useSessionStore'
import { formatDate } from '@/utils'

interface ChatMessageProps {
  message: ChatMessageType
  isStreaming?: boolean
}

export default function ChatMessage({ message, isStreaming }: ChatMessageProps) {
  const [thinkingExpanded, setThinkingExpanded] = useState(false)
  const isUser = message.role === 'user'

  return (
    <div
      className={`flex gap-3 msg-enter ${isUser ? 'flex-row-reverse' : 'flex-row'}`}
    >
      {/* Avatar */}
      <div className="flex-shrink-0">
        {isUser ? (
          <Avatar
            size={36}
            style={{ backgroundColor: '#10B981' }}
          >
            <IconUser />
          </Avatar>
        ) : (
          <Avatar
            size={36}
            style={{
              background: 'linear-gradient(135deg, #10B981, #6366F1)',
            }}
          >
            <IconRobot />
          </Avatar>
        )}
      </div>

      {/* Message content */}
      <div
        className={`flex flex-col gap-1 max-w-[75%] ${
          isUser ? 'items-end' : 'items-start'
        }`}
      >
        {/* Timestamp */}
        <span className="text-xs text-gray-400 px-1">
          {formatDate(message.created_at)}
        </span>

        {/* Thinking section (only for assistant) */}
        {!isUser && message.thinking && (
          <div className="thinking-block w-full mb-2">
            <div
              className="thinking-block-header"
              onClick={() => setThinkingExpanded((v) => !v)}
            >
              {thinkingExpanded ? (
                <IconDown style={{ fontSize: 12, color: '#059669' }} />
              ) : (
                <IconRight style={{ fontSize: 12, color: '#059669' }} />
              )}
              <span className="text-xs font-medium text-emerald-700">
                思考过程
              </span>
            </div>
            {thinkingExpanded && (
              <div className="thinking-block-content">
                {message.thinking}
              </div>
            )}
          </div>
        )}

        {/* Bubble */}
        {isUser ? (
          <div
            className="px-4 py-3 rounded-2xl rounded-tr-sm text-sm leading-relaxed text-white"
            style={{ backgroundColor: '#10B981' }}
          >
            <pre className="whitespace-pre-wrap font-sans m-0">
              {message.content}
            </pre>
          </div>
        ) : (
          <div
            className="px-4 py-3 rounded-2xl rounded-tl-sm bg-white shadow-sm border border-gray-100 text-sm leading-relaxed"
            style={{ minWidth: 60 }}
          >
            {message.content ? (
              <MarkdownRenderer content={message.content} />
            ) : isStreaming ? (
              <div className="flex items-center gap-1 py-1">
                <span className="typing-dot" />
                <span className="typing-dot" />
                <span className="typing-dot" />
              </div>
            ) : null}
          </div>
        )}
      </div>
    </div>
  )
}
