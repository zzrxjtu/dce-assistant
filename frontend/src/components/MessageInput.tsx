import { useRef, KeyboardEvent } from 'react'
import { Button, Tooltip } from '@arco-design/web-react'
import {
  IconSend,
  IconStop,
  IconAttachment,
} from '@arco-design/web-react/icon'

interface MessageInputProps {
  value: string
  onChange: (value: string) => void
  onSend: (text: string) => void
  onStop?: () => void
  isLoading?: boolean
  placeholder?: string
  disabled?: boolean
}

export default function MessageInput({
  value,
  onChange,
  onSend,
  onStop,
  isLoading = false,
  placeholder = '输入问题，Enter 发送，Shift+Enter 换行...',
  disabled = false,
}: MessageInputProps) {
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  const handleSend = () => {
    const trimmed = value.trim()
    if (!trimmed || isLoading || disabled) return
    onSend(trimmed)
  }

  const handleInput = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    onChange(e.target.value)
    // Auto-resize textarea
    const el = e.target
    el.style.height = 'auto'
    el.style.height = Math.min(el.scrollHeight, 200) + 'px'
  }

  return (
    <div
      className="flex items-end gap-2 px-4 py-3 bg-white rounded-2xl shadow-md border border-gray-200"
      style={{ boxShadow: '0 2px 16px rgba(0,0,0,0.08)' }}
    >
      {/* Attachment button (placeholder for Phase 2) */}
      <Tooltip content="上传文件（即将推出）">
        <Button
          type="text"
          icon={<IconAttachment />}
          disabled
          style={{ color: '#94a3b8', flexShrink: 0 }}
        />
      </Tooltip>

      {/* Textarea */}
      <textarea
        ref={textareaRef}
        value={value}
        onChange={handleInput}
        onKeyDown={handleKeyDown}
        placeholder={placeholder}
        disabled={disabled || isLoading}
        rows={1}
        style={{
          flex: 1,
          resize: 'none',
          border: 'none',
          outline: 'none',
          fontSize: 14,
          lineHeight: '1.6',
          color: '#1e293b',
          backgroundColor: 'transparent',
          minHeight: 24,
          maxHeight: 200,
          overflow: 'auto',
          fontFamily: 'inherit',
        }}
      />

      {/* Send / Stop button */}
      {isLoading ? (
        <Tooltip content="停止生成">
          <Button
            type="primary"
            icon={<IconStop />}
            onClick={onStop}
            style={{
              backgroundColor: '#ef4444',
              borderColor: '#ef4444',
              flexShrink: 0,
              borderRadius: 10,
            }}
          />
        </Tooltip>
      ) : (
        <Tooltip content="发送 (Enter)">
          <Button
            type="primary"
            icon={<IconSend />}
            onClick={handleSend}
            disabled={!value.trim() || disabled}
            style={{
              backgroundColor: value.trim() ? '#10B981' : undefined,
              borderColor: value.trim() ? '#10B981' : undefined,
              flexShrink: 0,
              borderRadius: 10,
            }}
          />
        </Tooltip>
      )}
    </div>
  )
}
