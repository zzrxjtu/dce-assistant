import { useState, useEffect } from 'react'
import {
  Button,
  Card,
  Input,
  Tag,
  Modal,
  Form,
  Message,
  Popconfirm,
  Empty,
  Grid,
  Spin,
} from '@arco-design/web-react'
import {
  IconPlus,
  IconSearch,
  IconDelete,
} from '@arco-design/web-react/icon'
import { memoryApi, Memory } from '@/api/memory'

const { Row, Col } = Grid
const FormItem = Form.Item

export default function MemoryPage() {
  const [memories, setMemories] = useState<Memory[]>([])
  const [filtered, setFiltered] = useState<Memory[]>([])
  const [loading, setLoading] = useState(false)
  const [searchQuery, setSearchQuery] = useState('')
  const [createOpen, setCreateOpen] = useState(false)
  const [form] = Form.useForm()
  const [creating, setCreating] = useState(false)

  useEffect(() => {
    loadMemories()
  }, [])

  useEffect(() => {
    if (!searchQuery) {
      setFiltered(memories)
    } else {
      const q = searchQuery.toLowerCase()
      setFiltered(
        memories.filter(
          (m) =>
            m.title.toLowerCase().includes(q) ||
            m.content.toLowerCase().includes(q)
        )
      )
    }
  }, [searchQuery, memories])

  async function loadMemories() {
    setLoading(true)
    try {
      const res = await memoryApi.list()
      setMemories(res.data)
      setFiltered(res.data)
    } catch {
      Message.error('加载失败')
    } finally {
      setLoading(false)
    }
  }

  async function handleCreate() {
    const values = await form.validate()
    setCreating(true)
    try {
      await memoryApi.create({
        title: values.title,
        content: values.content,
        tags: values.tags
          ? values.tags.split(',').map((t: string) => t.trim()).filter(Boolean)
          : [],
      })
      Message.success('记忆已创建')
      setCreateOpen(false)
      form.resetFields()
      loadMemories()
    } catch {
      Message.error('创建失败')
    } finally {
      setCreating(false)
    }
  }

  async function handleDelete(id: string) {
    try {
      await memoryApi.delete(id)
      setMemories((prev) => prev.filter((m) => m.id !== id))
      Message.success('已删除')
    } catch {
      Message.error('删除失败')
    }
  }

  return (
    <div style={{ padding: 24 }}>
      {/* Header */}
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          marginBottom: 20,
        }}
      >
        <h2 style={{ margin: 0, color: '#111827' }}>🧠 记忆库</h2>
        <div style={{ display: 'flex', gap: 12 }}>
          <Input
            prefix={<IconSearch />}
            placeholder="搜索记忆..."
            value={searchQuery}
            onChange={setSearchQuery}
            style={{ width: 240 }}
            allowClear
          />
          <Button
            type="primary"
            icon={<IconPlus />}
            onClick={() => setCreateOpen(true)}
          >
            新增记忆
          </Button>
        </div>
      </div>

      {/* Content */}
      {loading ? (
        <Spin style={{ display: 'block', margin: '60px auto' }} />
      ) : filtered.length === 0 ? (
        <Empty
          description={
            searchQuery ? '未找到匹配的记忆' : '暂无记忆，对话后可自动生成'
          }
          style={{ marginTop: 60 }}
        />
      ) : (
        <Row gutter={[16, 16]}>
          {filtered.map((memory) => (
            <Col key={memory.id} xs={24} sm={12} lg={8} xl={6}>
              <Card
                hoverable
                style={{ height: '100%', position: 'relative' }}
                extra={
                  <Popconfirm
                    title="确认删除?"
                    onOk={() => handleDelete(memory.id)}
                  >
                    <Button
                      type="text"
                      size="mini"
                      icon={<IconDelete />}
                      status="danger"
                    />
                  </Popconfirm>
                }
                title={
                  <span
                    style={{
                      fontSize: 14,
                      fontWeight: 600,
                      color: '#111827',
                      display: 'block',
                      overflow: 'hidden',
                      textOverflow: 'ellipsis',
                      whiteSpace: 'nowrap',
                    }}
                  >
                    {memory.title}
                  </span>
                }
              >
                <p
                  style={{
                    color: '#374151',
                    fontSize: 13,
                    lineHeight: 1.6,
                    margin: 0,
                  }}
                >
                  {memory.content.slice(0, 200)}
                  {memory.content.length > 200 && '...'}
                </p>
                {memory.tags.length > 0 && (
                  <div
                    style={{
                      marginTop: 12,
                      display: 'flex',
                      gap: 4,
                      flexWrap: 'wrap',
                    }}
                  >
                    {memory.tags.map((tag) => (
                      <Tag key={tag} color="green" size="small">
                        {tag}
                      </Tag>
                    ))}
                  </div>
                )}
                <div
                  style={{ marginTop: 8, color: '#9ca3af', fontSize: 12 }}
                >
                  {new Date(memory.created_at).toLocaleDateString('zh-CN')}
                </div>
              </Card>
            </Col>
          ))}
        </Row>
      )}

      {/* Create Modal */}
      <Modal
        title="新增记忆"
        visible={createOpen}
        onCancel={() => {
          setCreateOpen(false)
          form.resetFields()
        }}
        onOk={handleCreate}
        confirmLoading={creating}
        okText="创建"
      >
        <Form form={form} layout="vertical">
          <FormItem
            label="标题"
            field="title"
            rules={[{ required: true, message: '请输入标题' }]}
          >
            <Input placeholder="记忆标题" />
          </FormItem>
          <FormItem
            label="内容"
            field="content"
            rules={[{ required: true, message: '请输入内容' }]}
          >
            <Input.TextArea rows={4} placeholder="记忆内容..." />
          </FormItem>
          <FormItem label="标签（逗号分隔）" field="tags">
            <Input placeholder="PUE, 液冷, 优化" />
          </FormItem>
        </Form>
      </Modal>
    </div>
  )
}
