import { useRef, KeyboardEvent, useState, useEffect } from 'react'
import { Button, Tooltip, Popover, Checkbox, Tag, Message as ArcMessage } from '@arco-design/web-react'
import {
  IconSend,
  IconStop,
  IconAttachment,
  IconBook,
  IconClose,
} from '@arco-design/web-react/icon'
import { knowledgeApi, KnowledgeBase } from '@/api/knowledge'
import { uploadAttachment } from '@/api/session'

interface AttachedFile {
  id: string          // attachment ID from server
  name: string
  size: number
}

interface MessageInputProps {
  value: string
  onChange: (value: string) => void
  onSend: (text: string, opts?: { kbIds?: string[]; attachmentIds?: string[] }) => void
  onStop?: () => void
  isLoading?: boolean
  placeholder?: string
  disabled?: boolean
  sessionId?: string  // needed for attachment upload
}

export default function MessageInput({
  value,
  onChange,
  onSend,
  onStop,
  isLoading = false,
  placeholder = '输入问题，Enter 发送，Shift+Enter 换行...',
  disabled = false,
  sessionId,
}: MessageInputProps) {
  const textareaRef = useRef<HTMLTextAreaElement>(null)
  const fileInputRef = useRef<HTMLInputElement>(null)

  // ── Knowledge base selector ────────────────────────────────────────────────
  const [kbList, setKbList] = useState<KnowledgeBase[]>([])
  const [selectedKbIds, setSelectedKbIds] = useState<string[]>([])
  const [kbPopoverVisible, setKbPopoverVisible] = useState(false)
  const [kbLoading, setKbLoading] = useState(false)

  const loadKbList = async () => {
    if (kbList.length > 0) return // already loaded
    setKbLoading(true)
    try {
      const data = await knowledgeApi.listBases()
      setKbList(Array.isArray(data) ? data : (data as any).items ?? [])
    } catch {
      // ignore — user might not have any KBs yet
    } finally {
      setKbLoading(false)
    }
  }

  // ── Attachment upload ──────────────────────────────────────────────────────
  const [attachedFiles, setAttachedFiles] = useState<AttachedFile[]>([])
  const [uploading, setUploading] = useState(false)

  const handleAttachClick = () => {
    if (!sessionId) {
      ArcMessage.warning('请先开始一个对话再上传附件')
      return
    }
    fileInputRef.current?.click()
  }

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(e.target.files ?? [])
    if (!files.length || !sessionId) return
    // Reset input so same file can be re-selected
    e.target.value = ''

    setUploading(true)
    for (const file of files) {
      try {
        const att = await uploadAttachment(sessionId, file)
        setAttachedFiles(prev => [...prev, { id: (att as any).id, name: file.name, size: file.size }])
      } catch {
        ArcMessage.error(`上传失败: ${file.name}`)
      }
    }
    setUploading(false)
  }

  const removeAttachment = (id: string) => {
    setAttachedFiles(prev => prev.filter(f => f.id !== id))
  }

  // ── Send ──────────────────────────────────────────────────────────────────
  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  const handleSend = () => {
    const trimmed = value.trim()
    if (!trimmed || isLoading || disabled) return
    onSend(trimmed, {
      kbIds: selectedKbIds.length > 0 ? selectedKbIds : undefined,
      attachmentIds: attachedFiles.map(f => f.id),
    })
    // Clear attachments after send
    setAttachedFiles([])
  }

  const handleInput = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    onChange(e.target.value)
    const el = e.target
    el.style.height = 'auto'
    el.style.height = Math.min(el.scrollHeight, 200) + 'px'
  }

  // ── KB popover content ────────────────────────────────────────────────────
  const kbPopoverContent = (
    <div style={{ minWidth: 220, maxWidth: 300 }}>
      <div style={{ marginBottom: 8, fontSize: 12, color: '#6b7280', fontWeight: 500 }}>
        选择知识库（RAG 检索）
      </div>
      {kbLoading ? (
        <div style={{ color: '#9ca3af', fontSize: 12, padding: '8px 0' }}>加载中...</div>
      ) : kbList.length === 0 ? (
        <div style={{ color: '#9ca3af', fontSize: 12, padding: '8px 0' }}>暂无知识库</div>
      ) : (
        <Checkbox.Group
          value={selectedKbIds}
          onChange={(vals) => setSelectedKbIds(vals as string[])}
          direction="vertical"
          style={{ width: '100%' }}
        >
          {kbList.map(kb => (
            <Checkbox key={kb.id} value={kb.id} style={{ marginBottom: 6 }}>
              <span style={{ fontSize: 13 }}>{kb.name}</span>
            </Checkbox>
          ))}
        </Checkbox.Group>
      )}
      {selectedKbIds.length > 0 && (
        <div
          style={{
            marginTop: 8,
            paddingTop: 8,
            borderTop: '1px solid #f3f4f6',
            fontSize: 12,
            color: '#10B981',
            cursor: 'pointer',
          }}
          onClick={() => setSelectedKbIds([])}
        >
          清除所有选择
        </div>
      )}
    </div>
  )

  return (
    <div>
      {/* Attachment chips */}
      {attachedFiles.length > 0 && (
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginBottom: 8 }}>
          {attachedFiles.map(f => (
            <Tag
              key={f.id}
              closable
              onClose={() => removeAttachment(f.id)}
              color="arcoblue"
              icon={<IconAttachment />}
              style={{ fontSize: 12 }}
            >
              {f.name}
            </Tag>
          ))}
        </div>
      )}

      {/* Selected KB chips */}
      {selectedKbIds.length > 0 && (
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginBottom: 8 }}>
          {selectedKbIds.map(id => {
            const kb = kbList.find(k => k.id === id)
            return (
              <Tag
                key={id}
                closable
                onClose={() => setSelectedKbIds(prev => prev.filter(x => x !== id))}
                color="green"
                icon={<IconBook />}
                style={{ fontSize: 12 }}
              >
                {kb?.name ?? id.slice(0, 8)}
              </Tag>
            )
          })}
        </div>
      )}

      <div
        className="flex items-end gap-2 px-4 py-3 bg-white rounded-2xl shadow-md border border-gray-200"
        style={{ boxShadow: '0 2px 16px rgba(0,0,0,0.08)' }}
      >
        {/* Hidden file input */}
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept=".pdf,.txt,.md,.docx,.xlsx,.csv"
          style={{ display: 'none' }}
          onChange={handleFileChange}
        />

        {/* Attachment button */}
        <Tooltip content={sessionId ? '上传文件' : '请先开始对话'}>
          <Button
            type="text"
            icon={<IconAttachment />}
            onClick={handleAttachClick}
            loading={uploading}
            style={{
              color: attachedFiles.length > 0 ? '#10B981' : '#94a3b8',
              flexShrink: 0,
            }}
          />
        </Tooltip>

        {/* Knowledge base selector */}
        <Popover
          content={kbPopoverContent}
          trigger="click"
          position="top"
          popupVisible={kbPopoverVisible}
          onVisibleChange={(v) => {
            setKbPopoverVisible(v)
            if (v) loadKbList()
          }}
        >
          <Tooltip content="选择知识库">
            <Button
              type="text"
              icon={<IconBook />}
              style={{
                color: selectedKbIds.length > 0 ? '#10B981' : '#94a3b8',
                flexShrink: 0,
              }}
            />
          </Tooltip>
        </Popover>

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
    </div>
  )
}
