import { useEffect, useState } from 'react'
import { Drawer, List, Button, Popconfirm, Message, Empty, Spin, Tag } from '@arco-design/web-react'
import { IconDelete, IconMessage } from '@arco-design/web-react/icon'
import { useNavigate } from 'react-router-dom'
import { getSessions, deleteSession } from '@/api/session'

interface Session {
  id: string
  title: string
  session_type: string
  created_at: string
  updated_at: string
}

interface SessionDrawerProps {
  visible: boolean
  onClose: () => void
}

export default function SessionDrawer({ visible, onClose }: SessionDrawerProps) {
  const navigate = useNavigate()
  const [sessions, setSessions] = useState<Session[]>([])
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    if (visible) loadSessions()
  }, [visible])

  async function loadSessions() {
    setLoading(true)
    try {
      const data = await getSessions({ limit: 50 })
      // backend returns a flat array (axios interceptor already unwraps .data)
      setSessions(Array.isArray(data) ? data : [])
    } catch {
      Message.error('加载历史对话失败')
    } finally {
      setLoading(false)
    }
  }

  async function handleDelete(id: string, e: React.MouseEvent) {
    e.stopPropagation()
    try {
      await deleteSession(id)
      setSessions(prev => prev.filter(s => s.id !== id))
      Message.success('已删除')
    } catch {
      Message.error('删除失败')
    }
  }

  function handleOpen(session: Session) {
    navigate(`/chat/${session.id}`)
    onClose()
  }

  function formatDate(dateStr: string) {
    const d = new Date(dateStr)
    const now = new Date()
    const diffMs = now.getTime() - d.getTime()
    const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24))
    if (diffDays === 0) return d.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
    if (diffDays === 1) return '昨天'
    if (diffDays < 7) return `${diffDays}天前`
    return d.toLocaleDateString('zh-CN', { month: 'short', day: 'numeric' })
  }

  return (
    <Drawer
      title="对话历史"
      visible={visible}
      onCancel={onClose}
      footer={null}
      width={360}
      placement="left"
    >
      {loading ? (
        <div style={{ display: 'flex', justifyContent: 'center', padding: 40 }}>
          <Spin />
        </div>
      ) : sessions.length === 0 ? (
        <Empty description="暂无历史对话" />
      ) : (
        <List
          dataSource={sessions}
          render={(session) => (
            <List.Item
              key={session.id}
              onClick={() => handleOpen(session)}
              style={{ cursor: 'pointer', padding: '10px 16px', borderRadius: 6 }}
              className="hover:bg-gray-50"
              actions={[
                <Popconfirm
                  key="del"
                  title="确认删除该对话？"
                  onOk={(e) => handleDelete(session.id, e as unknown as React.MouseEvent)}
                  position="right"
                >
                  <Button
                    type="text"
                    size="mini"
                    icon={<IconDelete />}
                    status="danger"
                    onClick={e => e.stopPropagation()}
                  />
                </Popconfirm>,
              ]}
            >
              <List.Item.Meta
                avatar={
                  <div style={{
                    width: 32, height: 32, borderRadius: 8,
                    background: session.session_type === 'deepsearch' ? '#EEF2FF' : '#F0FDF4',
                    display: 'flex', alignItems: 'center', justifyContent: 'center',
                  }}>
                    <IconMessage style={{
                      color: session.session_type === 'deepsearch' ? '#6366F1' : '#10B981',
                      fontSize: 16,
                    }} />
                  </div>
                }
                title={
                  <span style={{ fontSize: 13, color: '#111827', fontWeight: 500 }}>
                    {session.title || '未命名对话'}
                    {session.session_type === 'deepsearch' && (
                      <Tag color="arcoblue" size="small" style={{ marginLeft: 6 }}>研究</Tag>
                    )}
                  </span>
                }
                description={
                  <span style={{ fontSize: 12, color: '#9ca3af' }}>
                    {formatDate(session.updated_at || session.created_at)}
                  </span>
                }
              />
            </List.Item>
          )}
        />
      )}
    </Drawer>
  )
}
